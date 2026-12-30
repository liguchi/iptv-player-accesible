"""
Ventana Principal de IPTV Player Accesible.
Integra navegación por teclado, listas virtuales, reproductor VLC integrado,
gestión de favoritos independientes y filtros por categorías.
"""
import wx
import os
import sys
import json
import threading
import unicodedata
from typing import List, Optional

def _normalize(s: str) -> str:
    """Elimina acentos y convierte a minúsculas para búsqueda tolerante."""
    if not s:
        return ""
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").lower()

from config import load_config, save_config, add_recent_playlist, DEFAULT_CONFIG, CACHE_PLAYLIST_FILE
from models import Channel, Playlist
from m3u_parser import load_m3u_from_file, load_m3u_from_url
from favorites_manager import FavoritesManager
from category_manager import CategoryManager
from player_engine import PlayerEngine
from accessibility import get_speaker

from ui.channel_list_ctrl import ChannelListCtrl
from ui.video_panel import VideoPanel
from ui.controls_panel import ControlsPanel
from ui.favorites_dialog import FavoritesDialog
from ui.channel_dialog import ChannelDialog
from ui.url_dialog import UrlDialog
from ui.shortcuts_dialog import ShortcutsDialog
from ui.settings_dialog import SettingsDialog

# Identificadores de menú
ID_OPEN_FILE = wx.NewIdRef()
ID_OPEN_URL = wx.NewIdRef()
ID_RELOAD_LIST = wx.NewIdRef()
ID_PLAY_PAUSE = wx.NewIdRef()
ID_STOP = wx.NewIdRef()
ID_PREV_CH = wx.NewIdRef()
ID_NEXT_CH = wx.NewIdRef()
ID_VOL_UP = wx.NewIdRef()
ID_VOL_DOWN = wx.NewIdRef()
ID_MUTE = wx.NewIdRef()
ID_FULLSCREEN = wx.NewIdRef()
ID_TOGGLE_FAV = wx.NewIdRef()
ID_MANAGE_FAVS = wx.NewIdRef()
ID_NEW_FAV_LIST = wx.NewIdRef()
ID_EXPORT_FAV = wx.NewIdRef()
ID_IMPORT_FAV = wx.NewIdRef()
ID_FOCUS_SEARCH = wx.NewIdRef()
ID_FOCUS_CAT = wx.NewIdRef()
ID_FOCUS_LIST = wx.NewIdRef()
ID_CHANNEL_PROPS = wx.NewIdRef()
ID_DEMO_CHANNELS = wx.NewIdRef()
ID_SHORTCUTS = wx.NewIdRef()
ID_SETTINGS = wx.NewIdRef()
ID_AUDIO_TRACK = wx.NewIdRef()
ID_CHANNEL_INFO = wx.NewIdRef()
ID_EXIT_FULLSCREEN = wx.NewIdRef()

# Categorías especiales en el selector
CAT_ALL = "--- Todas las categorías ---"
CAT_ALL_FAVS = "★ Todos los Favoritos"
CAT_PREFIX_FAV = "★ Favoritos: "


class MainFrame(wx.Frame):
    """Ventana principal del reproductor IPTV accesible."""

    def __init__(self):
        super().__init__(
            parent=None,
            id=wx.ID_ANY,
            title="IPTV Player Accesible",
            size=(1050, 680),
            style=wx.DEFAULT_FRAME_STYLE
        )

        self.config = load_config()
        self.fav_mgr = FavoritesManager()
        self.cat_mgr = CategoryManager()
        self.speaker = get_speaker(self)

        self.playlist: Optional[Playlist] = None
        self.all_channels: List[Channel] = []
        self.filtered_channels: List[Channel] = []

        self.active_category: str = CAT_ALL
        self.is_fullscreen: bool = False
        self.is_loading: bool = False
        self._reconnect_attempts: int = 0
        self._reconnect_timer: Optional[wx.Timer] = None

        self._setup_ui()
        self._setup_menu()
        self._setup_accelerators()
        self._init_player()

        self.Bind(wx.EVT_CLOSE, self._on_close)
        self.Center()

        if self.config.get("load_last_playlist_on_start", True):
            wx.CallAfter(self._load_cached_playlist)

    def _setup_ui(self) -> None:
        main_panel = wx.Panel(self)
        self.main_panel = main_panel
        main_sizer = wx.BoxSizer(wx.VERTICAL)

        # -------------------------------------------------------------
        # Barra superior: Selector de categoría y cuadro de búsqueda
        # -------------------------------------------------------------
        top_bar = wx.BoxSizer(wx.HORIZONTAL)

        lbl_cat = wx.StaticText(main_panel, label="&Categoría (Alt+C):")
        top_bar.Add(lbl_cat, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 6)

        self.choice_category = wx.Choice(main_panel, choices=[CAT_ALL])
        self.choice_category.SetName("Selector de categoría o lista de favoritos")
        self.choice_category.SetHelpText("Seleccione una categoría o lista de favoritos para filtrar los canales.")
        self.choice_category.SetSelection(0)
        self.choice_category.Bind(wx.EVT_CHOICE, self._on_category_changed)
        top_bar.Add(self.choice_category, 1, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 4)

        top_bar.AddSpacer(10)

        lbl_search = wx.StaticText(main_panel, label="&Buscar (Ctrl+F):")
        top_bar.Add(lbl_search, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 6)

        self.txt_search = wx.TextCtrl(main_panel, style=wx.TE_PROCESS_ENTER)
        self.txt_search.SetName("Buscar canal por nombre")
        self.txt_search.SetHelpText("Escriba para filtrar canales en tiempo real. Presione Enter para ir a la lista.")
        self.txt_search.Bind(wx.EVT_TEXT, self._on_search_text_changed)
        self.txt_search.Bind(wx.EVT_TEXT_ENTER, self._on_search_enter)
        top_bar.Add(self.txt_search, 1, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 4)

        btn_clear = wx.Button(main_panel, label="&Limpiar")
        btn_clear.SetName("Limpiar búsqueda")
        btn_clear.Bind(wx.EVT_BUTTON, lambda e: self.txt_search.Clear())
        top_bar.Add(btn_clear, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 4)

        main_sizer.Add(top_bar, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 4)

        # -------------------------------------------------------------
        # Splitter central: Lista de canales (izq) y Video (der)
        # -------------------------------------------------------------
        self.splitter = wx.SplitterWindow(main_panel, style=wx.SP_3D | wx.SP_LIVE_UPDATE)
        self.splitter.SetMinimumPaneSize(180)

        # Lista de canales
        self.channel_list = ChannelListCtrl(
            self.splitter,
            favorites_manager=self.fav_mgr,
            on_activate=self._play_channel,
            on_context_menu=self._show_channel_context_menu
        )

        # Lienzo de video
        self.video_panel = VideoPanel(
            self.splitter,
            on_fullscreen_toggle=self.toggle_fullscreen
        )

        self.splitter.SplitVertically(self.channel_list, self.video_panel, 460)
        main_sizer.Add(self.splitter, 1, wx.EXPAND | wx.ALL, 4)

        # -------------------------------------------------------------
        # Controles inferiores de reproducción
        # -------------------------------------------------------------
        self.controls_panel = ControlsPanel(
            main_panel,
            on_play_pause=self._on_play_pause,
            on_stop=self._on_stop,
            on_prev=self._on_prev_channel,
            on_next=self._on_next_channel,
            on_toggle_fav=self._on_toggle_favorite,
            on_volume_change=self._on_volume_slider_changed,
            on_toggle_mute=self._on_toggle_mute,
            on_toggle_fullscreen=self.toggle_fullscreen,
            initial_volume=self.config.get("volume", 80)
        )
        main_sizer.Add(self.controls_panel, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 4)

        main_panel.SetSizer(main_sizer)

        # -------------------------------------------------------------
        # Barra de estado
        # -------------------------------------------------------------
        self.status_bar = self.CreateStatusBar(3)
        self.status_bar.SetStatusWidths([-3, -2, -1])
        self.set_status("Listo. Abra un archivo o URL M3U para comenzar.")
        self.set_status_filter("0 canales")
        self.set_status_volume(f"Vol: {self.config.get('volume', 80)}%")

    def _setup_menu(self) -> None:
        menu_bar = wx.MenuBar()

        # Menú Archivo
        menu_file = wx.Menu()
        menu_file.Append(ID_OPEN_FILE, "&Abrir archivo M3U...\tCtrl+O", "Cargar una lista M3U local desde el disco")
        menu_file.Append(ID_OPEN_URL, "Abrir lista desde &URL...\tCtrl+U", "Descargar una lista M3U mediante dirección web")
        menu_file.Append(ID_RELOAD_LIST, "&Recargar lista actual\tF5", "Volver a leer o descargar la lista actual")
        menu_file.AppendSeparator()

        self.menu_recent = wx.Menu()
        self._update_recent_menu()
        menu_file.AppendSubMenu(self.menu_recent, "Listas &recientes")

        menu_file.AppendSeparator()
        menu_file.Append(ID_SETTINGS, "&Preferencias...\tCtrl+,", "Configurar opciones de red, reproductor y accesibilidad")
        menu_file.AppendSeparator()
        item_exit = menu_file.Append(wx.ID_EXIT, "&Salir\tAlt+F4", "Cerrar la aplicación")
        menu_bar.Append(menu_file, "&Archivo")

        # Menú Reproducción
        menu_play = wx.Menu()
        menu_play.Append(ID_PLAY_PAUSE, "&Reproducir / Pausar\tSpace", "Alternar entre reproducción y pausa")
        menu_play.Append(ID_STOP, "&Detener\tS", "Detener la transmisión actual")
        menu_play.Append(ID_PREV_CH, "Canal &anterior\tAlt+Left", "Sintonizar el canal anterior")
        menu_play.Append(ID_NEXT_CH, "Canal si&guiente\tAlt+Right", "Sintonizar el siguiente canal")
        menu_play.AppendSeparator()
        menu_play.Append(ID_VOL_UP, "Subir &volumen (+5%)\tCtrl+Up", "Aumentar el volumen")
        menu_play.Append(ID_VOL_DOWN, "Bajar vo&lumen (-5%)\tCtrl+Down", "Disminuir el volumen")
        menu_play.Append(ID_MUTE, "&Silenciar / Activar sonido\tM", "Alternar el silencio de audio")
        menu_play.AppendSeparator()
        menu_play.Append(ID_FULLSCREEN, "Pantalla &completa\tF11", "Alternar video en pantalla completa")
        menu_play.Append(ID_CHANNEL_INFO, "&Información del canal actual\tF2", "Anunciar datos del canal y reproducción")
        menu_play.Append(ID_AUDIO_TRACK, "Pista de &audio...\tCtrl+Shift+A", "Seleccionar idioma o pista de audio")

        # Submenú relación de aspecto
        menu_aspect = wx.Menu()
        item_asp_def = menu_aspect.Append(wx.ID_ANY, "Predeterminada")
        item_asp_169 = menu_aspect.Append(wx.ID_ANY, "16:9")
        item_asp_43 = menu_aspect.Append(wx.ID_ANY, "4:3")
        self.Bind(wx.EVT_MENU, lambda e: self.player.set_aspect_ratio("default"), item_asp_def)
        self.Bind(wx.EVT_MENU, lambda e: self.player.set_aspect_ratio("16:9"), item_asp_169)
        self.Bind(wx.EVT_MENU, lambda e: self.player.set_aspect_ratio("4:3"), item_asp_43)
        menu_play.AppendSubMenu(menu_aspect, "Relación de &aspecto")

        menu_bar.Append(menu_play, "&Reproducción")

        # Menú Favoritos
        menu_fav = wx.Menu()
        menu_fav.Append(ID_TOGGLE_FAV, "&Añadir o quitar de favoritos\tCtrl+D", "Alternar favorito del canal en la lista activa")
        menu_fav.Append(ID_MANAGE_FAVS, "&Administrador de listas de favoritos...\tCtrl+M", "Crear, renombrar y gestionar listas independientes")
        menu_fav.Append(ID_NEW_FAV_LIST, "&Nueva lista de favoritos...\tCtrl+N", "Crear una nueva lista de favoritos")
        menu_fav.AppendSeparator()
        menu_fav.Append(ID_EXPORT_FAV, "&Exportar lista activa a M3U...\tCtrl+E", "Exportar favoritos seleccionados a un archivo M3U")
        menu_fav.Append(ID_IMPORT_FAV, "&Importar archivo M3U a favoritos...\tCtrl+I", "Importar canales desde M3U a una lista de favoritos")
        menu_bar.Append(menu_fav, "&Favoritos")

        # Menú Categorías y Navegación
        menu_nav = wx.Menu()
        menu_nav.Append(ID_FOCUS_CAT, "Enfocar selector de &categorías\tCtrl+L", "Ir al desplegable de categorías")
        menu_nav.Append(ID_FOCUS_SEARCH, "Enfocar campo de &búsqueda\tCtrl+F", "Ir a la casilla de búsqueda")
        menu_nav.Append(ID_FOCUS_LIST, "Enfocar &lista de canales\tCtrl+K", "Ir directamente a la lista de canales")
        menu_nav.AppendSeparator()
        menu_nav.Append(ID_CHANNEL_PROPS, "&Propiedades del canal seleccionado...\tAlt+Enter", "Ver y editar categoría o listas del canal")
        menu_bar.Append(menu_nav, "&Categorías")

        # Menú Ayuda
        menu_help = wx.Menu()
        menu_help.Append(ID_SHORTCUTS, "&Atajos de teclado y Accesibilidad\tF1", "Ver guía completa para lectores de pantalla")
        menu_help.Append(ID_DEMO_CHANNELS, "&Cargar canales de prueba (Demo)...", "Cargar canales legales de demostración para probar")
        menu_help.AppendSeparator()
        menu_help.Append(wx.ID_ABOUT, "Acerca &de IPTV Player Accesible...", "Información de la versión")
        menu_bar.Append(menu_help, "Ay&uda")

        self.SetMenuBar(menu_bar)

        # Enlace de eventos de menú
        self.Bind(wx.EVT_MENU, self._on_menu_open_file, id=ID_OPEN_FILE)
        self.Bind(wx.EVT_MENU, self._on_menu_open_url, id=ID_OPEN_URL)
        self.Bind(wx.EVT_MENU, self._on_menu_reload, id=ID_RELOAD_LIST)
        self.Bind(wx.EVT_MENU, self._on_settings, id=ID_SETTINGS)
        self.Bind(wx.EVT_MENU, lambda e: self.Close(), id=wx.ID_EXIT)

        self.Bind(wx.EVT_MENU, lambda e: self._on_play_pause(), id=ID_PLAY_PAUSE)
        self.Bind(wx.EVT_MENU, lambda e: self._on_stop(), id=ID_STOP)
        self.Bind(wx.EVT_MENU, lambda e: self._on_prev_channel(), id=ID_PREV_CH)
        self.Bind(wx.EVT_MENU, lambda e: self._on_next_channel(), id=ID_NEXT_CH)
        self.Bind(wx.EVT_MENU, lambda e: self._change_volume(5), id=ID_VOL_UP)
        self.Bind(wx.EVT_MENU, lambda e: self._change_volume(-5), id=ID_VOL_DOWN)
        self.Bind(wx.EVT_MENU, lambda e: self._on_toggle_mute(), id=ID_MUTE)
        self.Bind(wx.EVT_MENU, lambda e: self.toggle_fullscreen(), id=ID_FULLSCREEN)
        self.Bind(wx.EVT_MENU, lambda e: self._exit_fullscreen(), id=ID_EXIT_FULLSCREEN)
        self.Bind(wx.EVT_MENU, self._on_channel_info, id=ID_CHANNEL_INFO)
        self.Bind(wx.EVT_MENU, self._on_select_audio_track, id=ID_AUDIO_TRACK)

        self.Bind(wx.EVT_MENU, lambda e: self._on_toggle_favorite(), id=ID_TOGGLE_FAV)
        self.Bind(wx.EVT_MENU, self._on_manage_favorites, id=ID_MANAGE_FAVS)
        self.Bind(wx.EVT_MENU, self._on_new_favorite_list, id=ID_NEW_FAV_LIST)
        self.Bind(wx.EVT_MENU, self._on_export_active_favs, id=ID_EXPORT_FAV)
        self.Bind(wx.EVT_MENU, self._on_import_to_favs, id=ID_IMPORT_FAV)

        self.Bind(wx.EVT_MENU, lambda e: self.choice_category.SetFocus(), id=ID_FOCUS_CAT)
        self.Bind(wx.EVT_MENU, lambda e: self.txt_search.SetFocus(), id=ID_FOCUS_SEARCH)
        self.Bind(wx.EVT_MENU, lambda e: self.channel_list.SetFocus(), id=ID_FOCUS_LIST)
        self.Bind(wx.EVT_MENU, self._on_channel_properties, id=ID_CHANNEL_PROPS)

        self.Bind(wx.EVT_MENU, self._on_show_shortcuts, id=ID_SHORTCUTS)
        self.Bind(wx.EVT_MENU, self._on_load_demo_channels, id=ID_DEMO_CHANNELS)
        self.Bind(wx.EVT_MENU, self._on_about, id=wx.ID_ABOUT)

    def _setup_accelerators(self) -> None:
        """Configura la tabla de aceleradores de teclado globales."""
        accels = [
            (wx.ACCEL_NORMAL, wx.WXK_F1, ID_SHORTCUTS),
            (wx.ACCEL_NORMAL, wx.WXK_F2, ID_CHANNEL_INFO),
            (wx.ACCEL_NORMAL, wx.WXK_F5, ID_RELOAD_LIST),
            (wx.ACCEL_NORMAL, wx.WXK_F11, ID_FULLSCREEN),
            (wx.ACCEL_NORMAL, wx.WXK_ESCAPE, ID_EXIT_FULLSCREEN),
            (wx.ACCEL_NORMAL, ord('S'), ID_STOP),
            (wx.ACCEL_NORMAL, ord('s'), ID_STOP),
            (wx.ACCEL_NORMAL, ord('M'), ID_MUTE),
            (wx.ACCEL_NORMAL, ord('m'), ID_MUTE),
            (wx.ACCEL_CTRL, ord('O'), ID_OPEN_FILE),
            (wx.ACCEL_CTRL, ord('U'), ID_OPEN_URL),
            (wx.ACCEL_CTRL, ord('F'), ID_FOCUS_SEARCH),
            (wx.ACCEL_CTRL, ord('L'), ID_FOCUS_CAT),
            (wx.ACCEL_CTRL, ord('K'), ID_FOCUS_LIST),
            (wx.ACCEL_CTRL, ord('D'), ID_TOGGLE_FAV),
            (wx.ACCEL_CTRL, ord('M'), ID_MANAGE_FAVS),
            (wx.ACCEL_CTRL, ord('N'), ID_NEW_FAV_LIST),
            (wx.ACCEL_CTRL, ord('E'), ID_EXPORT_FAV),
            (wx.ACCEL_CTRL, ord('I'), ID_IMPORT_FAV),
            (wx.ACCEL_CTRL, ord(','), ID_SETTINGS),
            (wx.ACCEL_CTRL | wx.ACCEL_SHIFT, ord('A'), ID_AUDIO_TRACK),
            (wx.ACCEL_CTRL, wx.WXK_UP, ID_VOL_UP),
            (wx.ACCEL_CTRL, wx.WXK_DOWN, ID_VOL_DOWN),
            (wx.ACCEL_ALT, wx.WXK_RETURN, ID_CHANNEL_PROPS),
            (wx.ACCEL_ALT, wx.WXK_LEFT, ID_PREV_CH),
            (wx.ACCEL_ALT, wx.WXK_RIGHT, ID_NEXT_CH),
        ]
        self.SetAcceleratorTable(wx.AcceleratorTable(accels))

    def _init_player(self) -> None:
        initial_vol = self.config.get("volume", 80)
        caching = self.config.get("network_caching_ms", 1500)
        ua = self.config.get("user_agent", "")

        self.player = PlayerEngine(
            hwnd=self.video_panel.GetHandle(),
            network_caching_ms=caching,
            default_ua=ua
        )
        self.player.set_volume(initial_vol)
        self.player.on_state_change = self._on_player_state_change
        self.player.on_error = self._on_player_error

    def _update_recent_menu(self) -> None:
        """Regenera los elementos del submenú de listas recientes."""
        for item in self.menu_recent.GetMenuItems():
            self.menu_recent.DestroyItem(item)

        recents = self.config.get("recent_playlists", [])
        if not recents:
            disabled_item = self.menu_recent.Append(wx.ID_ANY, "No hay listas recientes")
            disabled_item.Enable(False)
            return

        for path_or_url in recents:
            item_id = wx.NewIdRef()
            label = os.path.basename(path_or_url) if not path_or_url.startswith("http") else path_or_url
            item = self.menu_recent.Append(item_id, label)
            self.Bind(wx.EVT_MENU, lambda evt, target=path_or_url: self._load_playlist_source(target), id=item_id)

    # -----------------------------------------------------------------
    # Métodos de estado y anuncios accesibles
    # -----------------------------------------------------------------
    def set_status(self, text: str) -> None:
        if hasattr(self, "status_bar"):
            self.status_bar.SetStatusText(text, 0)

    def set_status_filter(self, text: str) -> None:
        if hasattr(self, "status_bar"):
            self.status_bar.SetStatusText(text, 1)

    def set_status_volume(self, text: str) -> None:
        if hasattr(self, "status_bar"):
            self.status_bar.SetStatusText(text, 2)

    # -----------------------------------------------------------------
    # Carga de listas M3U en segundo plano (No bloquea lectores de pantalla)
    # -----------------------------------------------------------------
    def _on_menu_open_file(self, event) -> None:
        wildcard = "Listas M3U (*.m3u;*.m3u8)|*.m3u;*.m3u8|Todos los archivos (*.*)|*.*"
        dlg = wx.FileDialog(self, "Seleccionar lista M3U", wildcard=wildcard, style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST)
        if dlg.ShowModal() == wx.ID_OK:
            path = dlg.GetPath()
            self._load_playlist_source(path)
        dlg.Destroy()

    def _on_menu_open_url(self, event) -> None:
        dlg = UrlDialog(self, default_ua=self.config.get("user_agent", ""))
        if dlg.ShowModal() == wx.ID_OK:
            url = dlg.get_url()
            ua = dlg.get_user_agent()
            if url:
                if ua:
                    self.config["user_agent"] = ua
                    save_config(self.config)
                    self.player.default_ua = ua
                self._load_playlist_source(url)
        dlg.Destroy()

    def _on_menu_reload(self, event) -> None:
        if self.playlist and self.playlist.source:
            self._load_playlist_source(self.playlist.source)
        else:
            self.speaker.announce("No hay ninguna lista cargada para recargar.", "error")

    def _load_playlist_source(self, source: str) -> None:
        if self.is_loading:
            return

        self.is_loading = True
        self.set_status(f"Cargando lista desde {source}...")
        self.speaker.announce("Iniciando carga de lista IPTV. Espere por favor...")

        def _worker():
            try:
                if source.startswith("http://") or source.startswith("https://"):
                    ua = self.config.get("user_agent")
                    playlist = load_m3u_from_url(source, user_agent=ua)
                else:
                    playlist = load_m3u_from_file(source)

                # Aplicar categorías personalizadas guardadas previamente
                self.cat_mgr.apply_overrides(playlist.channels)

                wx.CallAfter(self._on_playlist_loaded, playlist, source)
            except Exception as e:
                wx.CallAfter(self._on_playlist_error, str(e))

        thread = threading.Thread(target=_worker, daemon=True)
        thread.start()

    def _on_playlist_loaded(self, playlist: Playlist, source: str) -> None:
        self.is_loading = False
        self.playlist = playlist
        self.all_channels = playlist.channels

        add_recent_playlist(source)
        self.config = load_config()
        self._update_recent_menu()

        # Actualizar selector de categorías
        self._populate_category_choice()

        # Filtrar canales
        self._apply_filter()

        count = len(self.all_channels)
        msg = f"Lista cargada exitosamente: {count} canales disponibles."
        self.set_status(msg)
        self.speaker.announce(f"Se han cargado {count} canales de la lista {playlist.name}.", "success")
        self.SetTitle(f"IPTV Player Accesible - {playlist.name} ({count} canales)")

        # Enfocar la lista de canales para el lector de pantalla
        self.channel_list.SetFocus()

        # Guardar caché local de la lista cargada
        self._save_cached_playlist(playlist, source)

    def _save_cached_playlist(self, playlist: Playlist, source: str) -> None:
        """Guarda la lista actual en caché local para inicio rápido."""
        try:
            data = {
                "name": playlist.name,
                "source": source,
                "channels": [ch.to_dict() for ch in playlist.channels]
            }
            with open(CACHE_PLAYLIST_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
        except Exception as e:
            print(f"Aviso guardando caché de lista: {e}")

    def _load_cached_playlist(self) -> None:
        """Carga la última lista guardada en caché si no hay ninguna cargada."""
        if self.playlist is not None or self.is_loading:
            return
        if not os.path.exists(CACHE_PLAYLIST_FILE) or os.path.getsize(CACHE_PLAYLIST_FILE) == 0:
            return
        try:
            with open(CACHE_PLAYLIST_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            channels = [Channel.from_dict(d) for d in data.get("channels", [])]
            if not channels:
                return
            pl = Playlist(name=data.get("name", "Lista en caché"), source=data.get("source", ""))
            pl.set_channels(channels)
            self.cat_mgr.apply_overrides(pl.channels)
            self.playlist = pl
            self.all_channels = pl.channels
            self._populate_category_choice()
            self._apply_filter()
            count = len(self.all_channels)
            self.set_status(f"Lista restaurada desde caché: {count} canales.")
            self.SetTitle(f"IPTV Player Accesible - {pl.name} ({count} canales)")
        except Exception as e:
            print(f"Aviso cargando caché de lista: {e}")

    def _on_playlist_error(self, err_msg: str) -> None:
        self.is_loading = False
        self.set_status(f"Error al cargar lista: {err_msg}")
        self.speaker.announce(f"Error al cargar la lista: {err_msg}", "error")
        wx.MessageBox(f"No se pudo cargar la lista IPTV:\n\n{err_msg}", "Error al cargar lista", wx.OK | wx.ICON_ERROR, self)

    # -----------------------------------------------------------------
    # Gestión de Categorías y Filtros
    # -----------------------------------------------------------------
    def _populate_category_choice(self) -> None:
        """Llena el desplegable de categorías con conteos reales y listas de favoritos."""
        self.choice_category.Clear()

        total = len(self.all_channels)
        self.choice_category.Append(f"{CAT_ALL} ({total})", CAT_ALL)

        # Listas de favoritos
        all_favs_count = len(self.fav_mgr.get_all_favorite_channels())
        self.choice_category.Append(f"{CAT_ALL_FAVS} ({all_favs_count})", CAT_ALL_FAVS)

        for fav_list in self.fav_mgr.get_list_names():
            cnt = len(self.fav_mgr.get_channels_in_list(fav_list))
            client_key = f"{CAT_PREFIX_FAV}{fav_list}"
            self.choice_category.Append(f"{client_key} ({cnt})", client_key)

        # Categorías parsed del proveedor
        cat_summary = self.cat_mgr.build_category_summary(self.all_channels)
        for cat_name, cnt in cat_summary:
            self.choice_category.Append(f"{cat_name} ({cnt})", cat_name)

        # Restaurar selección
        self.choice_category.SetSelection(0)
        self.active_category = CAT_ALL

    def _on_category_changed(self, event) -> None:
        sel = self.choice_category.GetSelection()
        if sel != wx.NOT_FOUND:
            self.active_category = self.choice_category.GetClientData(sel)
            self._apply_filter()
            # Anuncio accesible
            displayed = len(self.filtered_channels)
            self.speaker.announce(f"Categoría {self.active_category} seleccionada. Mostrando {displayed} canales.")

    def _on_search_text_changed(self, event) -> None:
        self._apply_filter()

    def _on_search_enter(self, event) -> None:
        """Al presionar Enter en búsqueda, pasa el foco al canal en la lista."""
        self.channel_list.SetFocus()
        if self.filtered_channels:
            self.channel_list.select_channel_by_index(0)

    def _apply_filter(self) -> None:
        """Aplica la categoría seleccionada y la búsqueda por texto tolerante a acentos."""
        search_query = _normalize(self.txt_search.GetValue().strip())

        # 1. Filtrar por categoría / favorito
        if self.active_category == CAT_ALL:
            base_list = self.all_channels
        elif self.active_category == CAT_ALL_FAVS:
            base_list = self.fav_mgr.get_all_favorite_channels()
        elif self.active_category.startswith(CAT_PREFIX_FAV):
            fav_name = self.active_category[len(CAT_PREFIX_FAV):]
            base_list = self.fav_mgr.get_channels_in_list(fav_name)
        else:
            base_list = [ch for ch in self.all_channels if ch.category == self.active_category]

        # 2. Filtrar por texto de búsqueda si existe (insensible a mayúsculas y acentos)
        if search_query:
            filtered = [
                ch for ch in base_list
                if search_query in _normalize(ch.name) or search_query in _normalize(ch.category)
            ]
        else:
            filtered = base_list

        self.filtered_channels = filtered
        self.channel_list.set_channels(filtered)

        total_all = len(self.all_channels)
        self.set_status_filter(f"{len(filtered)} de {total_all} canales")

    # -----------------------------------------------------------------
    # Reproducción multimedia
    # -----------------------------------------------------------------
    def _play_channel(self, channel: Channel) -> None:
        self.channel_list.set_playing_channel_id(channel.id)
        self.set_status(f"Conectando con: {channel.name}...")
        self.controls_panel.set_status_text(f"Conectando: {channel.name} ({channel.category})")
        self.speaker.announce(f"Sintonizando: {channel.name}")

        success = self.player.play_channel(channel)
        if success:
            self.controls_panel.update_play_state(True)
            self.SetTitle(f"IPTV Player Accesible - ▶ {channel.name}")
        else:
            self.controls_panel.update_play_state(False)

    def _on_play_pause(self) -> None:
        if not self.player.is_playing():
            # Si no está reproduciendo, intentar reproducir el seleccionado
            ch = self.channel_list.get_selected_channel()
            if ch:
                self._play_channel(ch)
            else:
                self.player.pause()
                self.controls_panel.update_play_state(self.player.is_playing())
        else:
            self.player.pause()
            is_playing = self.player.is_playing()
            self.controls_panel.update_play_state(is_playing)
            state_text = "En pausa" if not is_playing else "Reproduciendo"
            self.speaker.announce(state_text)

    def _on_stop(self) -> None:
        self.player.stop()
        self.channel_list.set_playing_channel_id(None)
        self.controls_panel.update_play_state(False)
        self.controls_panel.set_status_text("Transmisión detenida.")
        self.set_status("Detenido.")
        self.speaker.announce("Reproducción detenida.")
        self.SetTitle("IPTV Player Accesible")

    def _on_prev_channel(self) -> None:
        idx = self.channel_list.get_selected_index()
        if idx > 0:
            self.channel_list.select_channel_by_index(idx - 1)
            ch = self.channel_list.get_selected_channel()
            if ch:
                self._play_channel(ch)

    def _on_next_channel(self) -> None:
        idx = self.channel_list.get_selected_index()
        if 0 <= idx < len(self.filtered_channels) - 1:
            self.channel_list.select_channel_by_index(idx + 1)
            ch = self.channel_list.get_selected_channel()
            if ch:
                self._play_channel(ch)

    def _on_player_state_change(self, state: str) -> None:
        wx.CallAfter(self._handle_state_change_gui, state)

    def _handle_state_change_gui(self, state: str) -> None:
        ch = self.player.current_channel
        ch_name = ch.name if ch else "Canal"
        if state == "playing":
            self._reconnect_attempts = 0
            self.controls_panel.update_play_state(True)
            self.controls_panel.set_status_text(f"En directo: {ch_name}")
            self.set_status(f"Reproduciendo: {ch_name}")
            self.speaker.announce(f"Reproduciendo {ch_name} en directo.")
        elif state.startswith("buffering"):
            pct = state.split("_")[-1]
            self.set_status(f"Cargando {pct}%: {ch_name}")
        elif state == "stopped":
            self.controls_panel.update_play_state(False)
            self.controls_panel.set_status_text("Detenido.")
        elif state == "ended":
            self.controls_panel.update_play_state(False)
            self.controls_panel.set_status_text("La transmisión ha finalizado.")
            self.speaker.announce(f"La transmisión de {ch_name} ha finalizado.")

    def _on_player_error(self, err_msg: str) -> None:
        wx.CallAfter(self._handle_error_gui, err_msg)

    def _handle_error_gui(self, err_msg: str) -> None:
        self.controls_panel.update_play_state(False)
        self.controls_panel.set_status_text(err_msg)
        self.set_status("Error de reproducción")

        max_attempts = int(self.config.get("max_reconnect_attempts", 3))
        if self.config.get("auto_reconnect", True) and self.player.current_channel and self._reconnect_attempts < max_attempts:
            self._reconnect_attempts += 1
            ch = self.player.current_channel
            self.speaker.announce(
                f"Corte en {ch.name}. Reintentando conexión ({self._reconnect_attempts} de {max_attempts})...",
                "error"
            )
            wx.CallLater(2500, self._retry_current_channel)
        else:
            self._reconnect_attempts = 0
            self.speaker.announce(err_msg, "error")

    def _retry_current_channel(self) -> None:
        if self.player and self.player.current_channel:
            self.player.play_channel(self.player.current_channel)

    # -----------------------------------------------------------------
    # Control de audio
    # -----------------------------------------------------------------
    def _change_volume(self, delta: int) -> None:
        new_vol = self.player.volume_up(delta) if delta > 0 else self.player.volume_down(-delta)
        self.controls_panel.set_volume_value(new_vol)
        self.set_status_volume(f"Vol: {new_vol}%")
        self.speaker.announce(f"Volumen al {new_vol} por ciento.")
        self.config["volume"] = new_vol
        save_config(self.config)

    def _on_volume_slider_changed(self, val: int) -> None:
        self.player.set_volume(val)
        self.set_status_volume(f"Vol: {val}%")
        self.config["volume"] = val
        save_config(self.config)

    def _on_toggle_mute(self) -> None:
        is_muted = self.player.toggle_mute()
        self.controls_panel.update_mute_state(is_muted)
        state_txt = "Silenciado" if is_muted else f"Audio restaurado al {self.player.get_volume()}%"
        self.set_status_volume("Silenciado" if is_muted else f"Vol: {self.player.get_volume()}%")
        self.speaker.announce(state_txt)

    # -----------------------------------------------------------------
    # Pantalla completa
    # -----------------------------------------------------------------
    def toggle_fullscreen(self) -> None:
        self.is_fullscreen = not self.is_fullscreen
        self.ShowFullScreen(self.is_fullscreen, wx.FULLSCREEN_ALL)
        if self.is_fullscreen:
            self.speaker.announce("Modo de pantalla completa activado. Presione F11 o Escape para salir.")
        else:
            self.speaker.announce("Modo de pantalla completa desactivado.")

    def _exit_fullscreen(self) -> None:
        if self.is_fullscreen:
            self.toggle_fullscreen()

    def _on_channel_info(self, event) -> None:
        summary = self.player.get_media_info_summary()
        self.speaker.announce(summary)

    def _on_select_audio_track(self, event) -> None:
        tracks = self.player.get_audio_tracks()
        if not tracks:
            self.speaker.announce("No hay pistas de audio disponibles en este momento.", "error")
            return
        labels = [name for _, name in tracks]
        curr_id = self.player.get_current_audio_track()
        dlg = wx.SingleChoiceDialog(
            self,
            "Seleccione la pista de audio:",
            "Pista de Audio",
            labels
        )
        for i, (tid, _) in enumerate(tracks):
            if tid == curr_id:
                dlg.SetSelection(i)
                break
        if dlg.ShowModal() == wx.ID_OK:
            sel = dlg.GetSelection()
            if 0 <= sel < len(tracks):
                tid, tname = tracks[sel]
                self.player.set_audio_track(tid)
                self.speaker.announce(f"Pista de audio cambiada a {tname}.", "success")
        dlg.Destroy()

    def _on_settings(self, event) -> None:
        dlg = SettingsDialog(self)
        if dlg.ShowModal() == wx.ID_OK:
            self.config = load_config()
            self.player.network_caching_ms = int(self.config.get("network_caching_ms", 1500))
            self.player.default_ua = self.config.get("user_agent", "")
            self.speaker.announce("Preferencias guardadas correctamente.", "success")
        dlg.Destroy()

    # -----------------------------------------------------------------
    # Favoritos y Menú Contextual
    # -----------------------------------------------------------------
    def _on_toggle_favorite(self) -> None:
        """Alterna el favorito del canal en la lista activa o general."""
        ch = self.channel_list.get_selected_channel()
        if not ch:
            self.speaker.announce("No hay ningún canal seleccionado.", "error")
            return

        # Determinar la lista objetivo
        target_list = "Favoritos Generales"
        if self.active_category.startswith(CAT_PREFIX_FAV):
            target_list = self.active_category[len(CAT_PREFIX_FAV):]

        added = self.fav_mgr.toggle_channel(target_list, ch)
        cue = "favorite_add" if added else "favorite_remove"
        action = f"añadido a '{target_list}'" if added else f"eliminado de '{target_list}'"
        self.speaker.announce(f"Canal '{ch.name}' {action}.", cue)

        # Actualizar vista y lista
        self.channel_list.Refresh()
        self._populate_category_choice()

    def _on_manage_favorites(self, event) -> None:
        dlg = FavoritesDialog(self, self.fav_mgr)
        dlg.ShowModal()
        dlg.Destroy()
        self._populate_category_choice()
        self.channel_list.Refresh()

    def _on_new_favorite_list(self, event) -> None:
        dlg = wx.TextEntryDialog(self, "Nombre de la nueva lista de favoritos:", "Nueva Lista de Favoritos")
        if dlg.ShowModal() == wx.ID_OK:
            name = dlg.GetValue().strip()
            if name:
                if self.fav_mgr.create_list(name):
                    self.speaker.announce(f"Lista '{name}' creada.", "success")
                    self._populate_category_choice()
                else:
                    wx.MessageBox("No se pudo crear la lista o ya existe una con ese nombre.", "Aviso", wx.OK | wx.ICON_WARNING, self)
        dlg.Destroy()

    def _on_export_active_favs(self, event) -> None:
        target_list = "Favoritos Generales"
        if self.active_category.startswith(CAT_PREFIX_FAV):
            target_list = self.active_category[len(CAT_PREFIX_FAV):]

        channels = self.fav_mgr.get_channels_in_list(target_list)
        if not channels:
            self.speaker.announce(f"La lista '{target_list}' no tiene canales para exportar.", "error")
            wx.MessageBox(f"La lista '{target_list}' no contiene canales para exportar.", "Aviso", wx.OK | wx.ICON_INFORMATION, self)
            return

        wildcard = "Listas M3U (*.m3u)|*.m3u"
        dlg = wx.FileDialog(self, f"Exportar {target_list} a M3U", wildcard=wildcard, defaultFile=f"{target_list}.m3u", style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT)
        if dlg.ShowModal() == wx.ID_OK:
            path = dlg.GetPath()
            try:
                self.fav_mgr.export_to_m3u(target_list, path)
                self.speaker.announce(f"Lista exportada con éxito a {os.path.basename(path)}.", "success")
            except Exception as e:
                wx.MessageBox(f"Error al exportar: {e}", "Error", wx.OK | wx.ICON_ERROR, self)
        dlg.Destroy()

    def _on_import_to_favs(self, event) -> None:
        target_list = "Favoritos Generales"
        if self.active_category.startswith(CAT_PREFIX_FAV):
            target_list = self.active_category[len(CAT_PREFIX_FAV):]

        wildcard = "Listas M3U (*.m3u;*.m3u8)|*.m3u;*.m3u8"
        dlg = wx.FileDialog(self, f"Importar M3U a la lista {target_list}", wildcard=wildcard, style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST)
        if dlg.ShowModal() == wx.ID_OK:
            path = dlg.GetPath()
            try:
                count = self.fav_mgr.import_from_m3u(path, target_list)
                self.speaker.announce(f"Se importaron {count} canales a la lista '{target_list}'.", "success")
                self._populate_category_choice()
                self._apply_filter()
            except Exception as e:
                wx.MessageBox(f"Error al importar lista: {e}", "Error", wx.OK | wx.ICON_ERROR, self)
        dlg.Destroy()

    def _on_channel_properties(self, event) -> None:
        ch = self.channel_list.get_selected_channel()
        if not ch:
            self.speaker.announce("Seleccione un canal primero.", "error")
            return
        dlg = ChannelDialog(self, ch, self.fav_mgr, self.cat_mgr)
        if dlg.ShowModal() == wx.ID_OK:
            self.channel_list.Refresh()
            self._populate_category_choice()
        dlg.Destroy()

    def _show_channel_context_menu(self, pos: wx.Point, channel: Channel) -> None:
        """Menú contextual accesible activable con clic derecho o tecla Aplicaciones / Shift+F10."""
        menu = wx.Menu()

        # Reproducir
        item_play = menu.Append(wx.ID_ANY, "&Reproducir canal\tEnter")
        self.Bind(wx.EVT_MENU, lambda e: self._play_channel(channel), item_play)

        menu.AppendSeparator()

        # Favorito en lista activa
        target_list = "Favoritos Generales"
        if self.active_category.startswith(CAT_PREFIX_FAV):
            target_list = self.active_category[len(CAT_PREFIX_FAV):]

        is_fav = self.fav_mgr.is_in_list(target_list, channel.id)
        fav_label = f"Quitar de '{target_list}'\tCtrl+D" if is_fav else f"Añadir a '{target_list}'\tCtrl+D"
        item_fav = menu.Append(wx.ID_ANY, fav_label)
        self.Bind(wx.EVT_MENU, lambda e: self._on_toggle_favorite(), item_fav)

        # Submenú añadir a listas existentes
        sub_favs = wx.Menu()
        for list_name in self.fav_mgr.get_list_names():
            in_this = self.fav_mgr.is_in_list(list_name, channel.id)
            prefix = "✔ " if in_this else ""
            item_sub = sub_favs.Append(wx.ID_ANY, f"{prefix}{list_name}")
            self.Bind(
                wx.EVT_MENU,
                lambda evt, l=list_name: self._toggle_channel_in_specific_list(channel, l),
                item_sub
            )
        menu.AppendSubMenu(sub_favs, "&Gestionar listas de favoritos...")

        menu.AppendSeparator()

        # Copiar URL
        item_copy = menu.Append(wx.ID_ANY, "&Copiar enlace de transmisión (URL)")
        self.Bind(wx.EVT_MENU, lambda e: self._copy_channel_url(channel), item_copy)

        # Propiedades del canal
        item_props = menu.Append(wx.ID_ANY, "&Propiedades y Categoría...\tAlt+Enter")
        self.Bind(wx.EVT_MENU, lambda e: self._on_channel_properties(e), item_props)

        self.PopupMenu(menu, self.ScreenToClient(pos))
        menu.Destroy()

    def _toggle_channel_in_specific_list(self, channel: Channel, list_name: str) -> None:
        added = self.fav_mgr.toggle_channel(list_name, channel)
        action = f"añadido a '{list_name}'" if added else f"removido de '{list_name}'"
        cue = "favorite_add" if added else "favorite_remove"
        self.speaker.announce(f"Canal '{channel.name}' {action}.", cue)
        self.channel_list.Refresh()
        self._populate_category_choice()

    def _copy_channel_url(self, channel: Channel) -> None:
        if wx.TheClipboard.Open():
            wx.TheClipboard.SetData(wx.TextDataObject(channel.url))
            wx.TheClipboard.Close()
            self.speaker.announce("Enlace de transmisión copiado al portapapeles.", "success")

    # -----------------------------------------------------------------
    # Ayuda, Demos y Acerca de
    # -----------------------------------------------------------------
    def _on_show_shortcuts(self, event) -> None:
        dlg = ShortcutsDialog(self)
        dlg.ShowModal()
        dlg.Destroy()

    def _on_load_demo_channels(self, event) -> None:
        """Carga una selección de canales de prueba legales y públicos."""
        demo_channels = [
            Channel(
                name="Big Buck Bunny HLS (Demostración 720p)",
                url="https://test-streams.mux.dev/x36xhzz/x36xhzz.m3u8",
                group_title="Demostración y Cine",
                tvg_id="bbb.demo"
            ),
            Channel(
                name="Tears of Steel HLS (Demostración 1080p)",
                url="https://demo.unified-streaming.com/k8s/features/stable/video/tears-of-steel/tears-of-steel.ism/.m3u8",
                group_title="Demostración y Cine",
                tvg_id="tos.demo"
            ),
            Channel(
                name="Sintel Short Film HLS",
                url="https://bitdash-a.akamaihd.net/content/sintel/hls/playlist.m3u8",
                group_title="Demostración y Animación",
                tvg_id="sintel.demo"
            ),
            Channel(
                name="Blender Foundation MP4 Stream",
                url="https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/BigBuckBunny.mp4",
                group_title="Demostración y Cine",
                tvg_id="blender.demo"
            ),
            Channel(
                name="RTVE Canal 24 Horas Noticias (España)",
                url="https://rtvelivestream.akamaized.net/rtvesec/24h/24h_main.m3u8",
                group_title="Noticias Internacionales",
                tvg_id="rtve24h.es"
            ),
            Channel(
                name="France 24 Español Noticias",
                url="https://f24hls-i.akamaihd.net/hls/live/221193-b/F24_ES_LO_HLS/master_500.m3u8",
                group_title="Noticias Internacionales",
                tvg_id="france24.es"
            )
        ]

        playlist = Playlist(name="Canales de Demostración", source="[Demo Interno]")
        playlist.set_channels(demo_channels)
        self.cat_mgr.apply_overrides(playlist.channels)
        self._on_playlist_loaded(playlist, "[Demo Interno]")

    def _on_about(self, event) -> None:
        msg = (
            "IPTV Player Accesible v1.0.0\n"
            "Desarrollado con wxPython y LibVLC.\n\n"
            "Diseñado especialmente para total accesibilidad con lectores de pantalla "
            "(NVDA, JAWS y Narrador de Windows).\n\n"
            "Características:\n"
            "• Soporte completo de listas M3U / M3U8 (locales y remotas).\n"
            "• Listas independientes de favoritos con importación/exportación M3U.\n"
            "• Categorización automática y personalizada.\n"
            "• Lista virtual de alto rendimiento (soporta más de 50.000 canales sin lag).\n"
            "• Atajos de teclado completos."
        )
        wx.MessageBox(msg, "Acerca de IPTV Player Accesible", wx.OK | wx.ICON_INFORMATION, self)

    def _on_close(self, event) -> None:
        # Guardar configuraciones finales
        self.config["volume"] = self.player.get_volume()
        save_config(self.config)

        # Liberar recursos VLC
        if hasattr(self, "player") and self.player:
            self.player.release()

        self.Destroy()
