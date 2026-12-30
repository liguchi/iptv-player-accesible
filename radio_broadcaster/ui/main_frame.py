"""
Ventana principal accesible para Radio Broadcaster.
Control integral de transmisión, micrófono con señales sonoras,
reproducción de música local y volúmenes independientes.
"""

import os
import wx
from typing import List, Optional

from ..config import get_config
from ..accessibility import get_speaker, setup_accessible_control
from ..audio_engine import AudioEngine
from .server_dialog import ServerConfigDialog
from .devices_dialog import DevicesDialog
from .help_dialog import HelpDialog


# Identificadores de comandos y atajos de teclado
ID_TRANSMIT = 2001
ID_MIC = 2002
ID_DUCKING = 2003
ID_PLAY_PAUSE = 2004
ID_STOP = 2005
ID_NEXT = 2006
ID_PREV = 2007
ID_ADD_FILES = 2008
ID_REMOVE_FILE = 2009
ID_CLEAR_LIST = 2010
ID_CONFIG_SERVER = 2011
ID_CONFIG_DEVICES = 2012
ID_HELP_SHORTCUTS = 2013
ID_VOL_MUSIC_UP = 2014
ID_VOL_MUSIC_DOWN = 2015
ID_VOL_MIC_UP = 2016
ID_VOL_MIC_DOWN = 2017
ID_VOL_MON_UP = 2018
ID_VOL_MON_DOWN = 2019


class MainFrame(wx.Frame):
    """Ventana principal de la estación de radio accesible."""

    def __init__(self):
        super().__init__(None, title="Radio Broadcaster Accesible", size=(840, 720))
        self.config = get_config()
        self.speaker = get_speaker(self)
        self.engine = AudioEngine(self.config)

        # Estado previo de transmisión para detectar desconexiones remotas
        self._was_broadcasting: bool = False

        # Vincular callbacks del motor de audio
        self.engine.on_track_change = self.OnEngineTrackChanged
        self.engine.on_error = self.OnEngineError
        self.engine.on_disconnect = self.OnEngineDisconnect

        self.InitUI()
        self.SetupAccelerators()
        self.SetupTimer()

        # Iniciar motor de audio
        self.engine.start()

        # Cargar lista previa si existe
        saved_playlist = self.config.get("playlist", [])
        if saved_playlist:
            valid_tracks = [p for p in saved_playlist if os.path.exists(p)]
            if valid_tracks:
                self.playlist_paths = valid_tracks
                self.listbox_music.Set([os.path.basename(p) for p in valid_tracks])
                self.engine.player.set_playlist(valid_tracks)

        self.speaker.announce("Radio Broadcaster Accesible listo. Presiona F1 para consultar los atajos de teclado.")

    def InitUI(self):
        # 1. Menú principal accesible
        self.CreateMenuBar()

        # 2. Barra de estado accesible (3 secciones)
        self.statusbar = self.CreateStatusBar(3)
        self.statusbar.SetStatusWidths([240, 200, -1])
        self.statusbar.SetStatusText("Emisión: Detenida", 0)
        self.statusbar.SetStatusText("Micrófono: Silenciado", 1)
        self.statusbar.SetStatusText("Música: En espera", 2)

        panel = wx.Panel(self)
        main_sizer = wx.BoxSizer(wx.VERTICAL)

        # -------------------------------------------------------------
        # SECCIÓN 1: Control de Emisión y Micrófono
        # -------------------------------------------------------------
        box_stream = wx.StaticBox(panel, label="&Control de Emisión y Transmisión")
        sizer_stream = wx.StaticBoxSizer(box_stream, wx.VERTICAL)

        row_buttons = wx.BoxSizer(wx.HORIZONTAL)

        self.btn_broadcast = wx.Button(box_stream, ID_TRANSMIT, label="&Transmitir en Vivo (F5)", size=(-1, 40))
        font_btn = self.btn_broadcast.GetFont()
        font_btn.SetWeight(wx.FONTWEIGHT_BOLD)
        self.btn_broadcast.SetFont(font_btn)
        setup_accessible_control(self.btn_broadcast, "Transmitir en Vivo (F5)", "Inicia o detiene la transmisión hacia los oyentes.")

        self.btn_mic = wx.Button(box_stream, ID_MIC, label="&Abrir Micrófono (F6)", size=(-1, 40))
        self.btn_mic.SetFont(font_btn)
        setup_accessible_control(self.btn_mic, "Abrir Micrófono (F6)", "Abre o silencia el micrófono para salir al aire con señales sonoras.")

        row_buttons.Add(self.btn_broadcast, 1, wx.RIGHT | wx.EXPAND, 8)
        row_buttons.Add(self.btn_mic, 1, wx.EXPAND, 0)
        sizer_stream.Add(row_buttons, 0, wx.EXPAND | wx.ALL, 5)

        # Opciones de mezcla y monitoreo
        row_opts = wx.BoxSizer(wx.HORIZONTAL)
        self.chk_ducking = wx.CheckBox(box_stream, ID_DUCKING, label="&Atenuar música automáticamente al hablar (Ducking - Ctrl+D)")
        self.chk_ducking.SetValue(self.config.get("ducking_enabled", True))
        setup_accessible_control(self.chk_ducking, "Atenuación automática de música", "Baja automáticamente el volumen de la música mientras el micrófono está abierto.")

        self.chk_mon_mic = wx.CheckBox(box_stream, label="Escuchar &micrófono en mis auriculares")
        self.chk_mon_mic.SetValue(self.config.get("monitor_mic", False))
        setup_accessible_control(self.chk_mon_mic, "Escuchar micrófono en auriculares", "Desactivado por defecto para evitar retroalimentación en auriculares.")

        row_opts.Add(self.chk_ducking, 0, wx.RIGHT, 15)
        row_opts.Add(self.chk_mon_mic, 0)
        sizer_stream.Add(row_opts, 0, wx.ALL, 5)

        # Etiqueta de URL de transmisión
        self.lbl_stream_url = wx.StaticText(box_stream, label="URL para oyentes: (Emisión detenida)")
        setup_accessible_control(self.lbl_stream_url, "Dirección URL para oyentes")
        sizer_stream.Add(self.lbl_stream_url, 0, wx.ALL, 5)

        main_sizer.Add(sizer_stream, 0, wx.EXPAND | wx.ALL, 8)

        # -------------------------------------------------------------
        # SECCIÓN 2: Control de Volúmenes Independientes
        # -------------------------------------------------------------
        box_vol = wx.StaticBox(panel, label="&Volúmenes Independientes de Fuentes de Audio")
        sizer_vol = wx.StaticBoxSizer(box_vol, wx.VERTICAL)

        grid_vol = wx.FlexGridSizer(3, 3, 6, 10)
        grid_vol.AddGrowableCol(1, 1)

        # Fila 1: Volumen de Música
        lbl_v_music = wx.StaticText(box_vol, label="Volumen &Música (Ctrl+Arriba/Abajo):")
        init_v_mus = self.config.get("music_volume", 80)
        self.slider_music = wx.Slider(box_vol, value=init_v_mus, minValue=0, maxValue=100, style=wx.SL_HORIZONTAL)
        self.lbl_v_music_val = wx.StaticText(box_vol, label=f"{init_v_mus} %", size=(50, -1))
        setup_accessible_control(self.slider_music, f"Volumen de música: {init_v_mus}%", "Ajusta el volumen de las canciones de 0 a 100%. Usa Ctrl+Arriba o Ctrl+Abajo.")

        grid_vol.Add(lbl_v_music, 0, wx.ALIGN_CENTER_VERTICAL)
        grid_vol.Add(self.slider_music, 1, wx.EXPAND)
        grid_vol.Add(self.lbl_v_music_val, 0, wx.ALIGN_CENTER_VERTICAL)

        # Fila 2: Volumen de Micrófono
        lbl_v_mic = wx.StaticText(box_vol, label="Volumen Micró&fono (Alt+Arriba/Abajo):")
        init_v_mic = self.config.get("mic_volume", 100)
        self.slider_mic = wx.Slider(box_vol, value=init_v_mic, minValue=0, maxValue=150, style=wx.SL_HORIZONTAL)
        self.lbl_v_mic_val = wx.StaticText(box_vol, label=f"{init_v_mic} %", size=(50, -1))
        setup_accessible_control(self.slider_mic, f"Volumen de micrófono: {init_v_mic}%", "Ajusta el volumen y ganancia de tu voz de 0 a 150%. Usa Alt+Arriba o Alt+Abajo.")

        grid_vol.Add(lbl_v_mic, 0, wx.ALIGN_CENTER_VERTICAL)
        grid_vol.Add(self.slider_mic, 1, wx.EXPAND)
        grid_vol.Add(self.lbl_v_mic_val, 0, wx.ALIGN_CENTER_VERTICAL)

        # Fila 3: Volumen de Monitoreo Local
        lbl_v_mon = wx.StaticText(box_vol, label="Volumen &Monitoreo Auriculares (Shift+Arriba/Abajo):")
        init_v_mon = self.config.get("monitor_volume", 80)
        self.slider_mon = wx.Slider(box_vol, value=init_v_mon, minValue=0, maxValue=100, style=wx.SL_HORIZONTAL)
        self.lbl_v_mon_val = wx.StaticText(box_vol, label=f"{init_v_mon} %", size=(50, -1))
        setup_accessible_control(self.slider_mon, f"Volumen de monitoreo: {init_v_mon}%", "Ajusta el volumen de retorno en tus auriculares sin afectar la transmisión.")

        grid_vol.Add(lbl_v_mon, 0, wx.ALIGN_CENTER_VERTICAL)
        grid_vol.Add(self.slider_mon, 1, wx.EXPAND)
        grid_vol.Add(self.lbl_v_mon_val, 0, wx.ALIGN_CENTER_VERTICAL)

        sizer_vol.Add(grid_vol, 0, wx.EXPAND | wx.ALL, 5)
        main_sizer.Add(sizer_vol, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        # -------------------------------------------------------------
        # SECCIÓN 3: Reproductor y Lista de Pistas (Música Local)
        # -------------------------------------------------------------
        box_player = wx.StaticBox(panel, label="&Música Local y Lista de Reproducción")
        sizer_player = wx.StaticBoxSizer(box_player, wx.VERTICAL)

        # Botones de control del reproductor
        row_player_btns = wx.BoxSizer(wx.HORIZONTAL)
        self.btn_add = wx.Button(box_player, ID_ADD_FILES, label="&Añadir pistas... (Ctrl+O)")
        self.btn_play_pause = wx.Button(box_player, ID_PLAY_PAUSE, label="&Reproducir (F7)")
        self.btn_stop = wx.Button(box_player, ID_STOP, label="&Detener (F8)")
        self.btn_prev = wx.Button(box_player, ID_PREV, label="&Anterior (F10)")
        self.btn_next = wx.Button(box_player, ID_NEXT, label="&Siguiente (F9)")
        self.btn_remove = wx.Button(box_player, ID_REMOVE_FILE, label="&Quitar (Supr)")
        self.btn_clear = wx.Button(box_player, ID_CLEAR_LIST, label="&Limpiar")

        setup_accessible_control(self.btn_add, "Añadir archivos de música (Ctrl+O)")
        setup_accessible_control(self.btn_play_pause, "Reproducir o pausar música (F7)")
        setup_accessible_control(self.btn_stop, "Detener reproducción de música (F8)")
        setup_accessible_control(self.btn_prev, "Pista musical anterior (F10)")
        setup_accessible_control(self.btn_next, "Pista musical siguiente (F9)")
        setup_accessible_control(self.btn_remove, "Eliminar pista seleccionada de la lista (Supr)")
        setup_accessible_control(self.btn_clear, "Limpiar lista completa de reproducción")

        row_player_btns.Add(self.btn_add, 0, wx.RIGHT, 4)
        row_player_btns.Add(self.btn_play_pause, 0, wx.RIGHT, 4)
        row_player_btns.Add(self.btn_stop, 0, wx.RIGHT, 4)
        row_player_btns.Add(self.btn_prev, 0, wx.RIGHT, 4)
        row_player_btns.Add(self.btn_next, 0, wx.RIGHT, 4)
        row_player_btns.Add(self.btn_remove, 0, wx.RIGHT, 4)
        row_player_btns.Add(self.btn_clear, 0)
        sizer_player.Add(row_player_btns, 0, wx.ALL, 5)

        # Selector de modo de reproducción
        row_mode = wx.BoxSizer(wx.HORIZONTAL)
        lbl_mode = wx.StaticText(box_player, label="Modo de &reproducción:")
        self.cb_mode = wx.Choice(box_player, choices=[
            "Repetir toda la lista en bucle",
            "Repetir una pista continuamente",
            "Reproducción aleatoria (Shuffle)",
            "Detener al terminar cada pista"
        ])
        mode_keys = ["loop_all", "repeat_one", "shuffle", "stop_after"]
        saved_mode = self.config.get("playback_mode", "loop_all")
        mode_idx = mode_keys.index(saved_mode) if saved_mode in mode_keys else 0
        self.cb_mode.SetSelection(mode_idx)
        setup_accessible_control(self.cb_mode, "Modo de reproducción de música", "Elige cómo avanza la lista de música al finalizar cada pista.")

        row_mode.Add(lbl_mode, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)
        row_mode.Add(self.cb_mode, 0)
        sizer_player.Add(row_mode, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 5)

        # Lista de archivos de música
        self.playlist_paths: List[str] = []
        self.listbox_music = wx.ListBox(box_player, style=wx.LB_SINGLE | wx.LB_NEEDED_SB)
        setup_accessible_control(
            self.listbox_music,
            "Lista de canciones cargadas",
            "Usa flechas arriba y abajo para seleccionar una pista. Pulsa Enter para reproducirla o Supr para eliminarla."
        )
        sizer_player.Add(self.listbox_music, 1, wx.EXPAND | wx.ALL, 5)

        # Información de tiempo de la canción actual
        self.lbl_track_info = wx.StaticText(box_player, label="Pista: Ninguna cargada | 00:00 / 00:00")
        setup_accessible_control(self.lbl_track_info, "Información de tiempo y título de la canción actual")
        sizer_player.Add(self.lbl_track_info, 0, wx.ALL, 5)

        main_sizer.Add(sizer_player, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        panel.SetSizer(main_sizer)

        # -------------------------------------------------------------
        # Enlace de eventos de controles
        # -------------------------------------------------------------
        self.btn_broadcast.Bind(wx.EVT_BUTTON, self.OnToggleBroadcast)
        self.btn_mic.Bind(wx.EVT_BUTTON, self.OnToggleMic)
        self.chk_ducking.Bind(wx.EVT_CHECKBOX, self.OnToggleDucking)
        self.chk_mon_mic.Bind(wx.EVT_CHECKBOX, self.OnToggleMonMic)

        self.slider_music.Bind(wx.EVT_SLIDER, self.OnSliderMusic)
        self.slider_mic.Bind(wx.EVT_SLIDER, self.OnSliderMic)
        self.slider_mon.Bind(wx.EVT_SLIDER, self.OnSliderMon)

        self.btn_add.Bind(wx.EVT_BUTTON, self.OnAddFiles)
        self.btn_play_pause.Bind(wx.EVT_BUTTON, self.OnPlayPause)
        self.btn_stop.Bind(wx.EVT_BUTTON, self.OnStop)
        self.btn_prev.Bind(wx.EVT_BUTTON, self.OnPrev)
        self.btn_next.Bind(wx.EVT_BUTTON, self.OnNext)
        self.btn_remove.Bind(wx.EVT_BUTTON, self.OnRemoveFile)
        self.btn_clear.Bind(wx.EVT_BUTTON, self.OnClearList)
        self.cb_mode.Bind(wx.EVT_CHOICE, self.OnModeChoice)

        self.listbox_music.Bind(wx.EVT_LISTBOX_DCLICK, self.OnListboxActivate)
        self.listbox_music.Bind(wx.EVT_KEY_DOWN, self.OnListboxKeyDown)

        self.Bind(wx.EVT_CLOSE, self.OnClose)

    def CreateMenuBar(self):
        menubar = wx.MenuBar()

        # Menú Archivo
        menu_file = wx.Menu()
        menu_file.Append(ID_ADD_FILES, "&Añadir archivos de audio...\tCtrl+O", "Añade canciones a la lista de reproducción")
        menu_file.Append(ID_CLEAR_LIST, "&Limpiar lista de reproducción", "Elimina todas las canciones de la lista")
        menu_file.AppendSeparator()
        item_exit = menu_file.Append(wx.ID_EXIT, "&Salir del programa\tAlt+F4", "Cierra el transmisor de radio")
        menubar.Append(menu_file, "&Archivo")

        # Menú Emisión
        menu_stream = wx.Menu()
        menu_stream.Append(ID_TRANSMIT, "&Transmitir / Detener transmisión\tF5", "Alterna la transmisión en vivo")
        menu_stream.Append(ID_MIC, "&Abrir / Silenciar Micrófono\tF6", "Alterna el micrófono al aire")
        menu_stream.Append(ID_DUCKING, "A&tenuación automática de música (Ducking)\tCtrl+D", "Alterna la atenuación de música al hablar")
        menu_stream.AppendSeparator()
        menu_stream.Append(ID_CONFIG_SERVER, "&Configuración del Servidor de Transmisión...\tF2", "Configura Servidor Local o Icecast")
        menubar.Append(menu_stream, "&Emisión")

        # Menú Audio
        menu_audio = wx.Menu()
        menu_audio.Append(ID_CONFIG_DEVICES, "&Dispositivos de Entrada y Salida (Tarjetas de sonido)...\tF3", "Selecciona micrófono y auriculares")
        menu_audio.AppendSeparator()
        menu_audio.Append(ID_VOL_MUSIC_UP, "Subir volumen de música (+5%)\tCtrl+Up")
        menu_audio.Append(ID_VOL_MUSIC_DOWN, "Bajar volumen de música (-5%)\tCtrl+Down")
        menu_audio.Append(ID_VOL_MIC_UP, "Subir volumen de micrófono (+5%)\tAlt+Up")
        menu_audio.Append(ID_VOL_MIC_DOWN, "Bajar volumen de micrófono (-5%)\tAlt+Down")
        menu_audio.Append(ID_VOL_MON_UP, "Subir volumen de monitoreo (+5%)\tShift+Up")
        menu_audio.Append(ID_VOL_MON_DOWN, "Bajar volumen de monitoreo (-5%)\tShift+Down")
        menubar.Append(menu_audio, "A&udio")

        # Menú Ayuda
        menu_help = wx.Menu()
        menu_help.Append(ID_HELP_SHORTCUTS, "&Atajos de Teclado y Accesibilidad...\tF1", "Abre la guía de ayuda accesible")
        item_about = menu_help.Append(wx.ID_ABOUT, "Acerca &de Radio Broadcaster...", "Información de la aplicación")
        menubar.Append(menu_help, "A&yuda")

        self.SetMenuBar(menubar)

        # Enlace de eventos de menú
        self.Bind(wx.EVT_MENU, self.OnToggleBroadcast, id=ID_TRANSMIT)
        self.Bind(wx.EVT_MENU, self.OnToggleMic, id=ID_MIC)
        self.Bind(wx.EVT_MENU, self.OnToggleDucking, id=ID_DUCKING)
        self.Bind(wx.EVT_MENU, self.OnConfigServer, id=ID_CONFIG_SERVER)
        self.Bind(wx.EVT_MENU, self.OnConfigDevices, id=ID_CONFIG_DEVICES)
        self.Bind(wx.EVT_MENU, self.OnAddFiles, id=ID_ADD_FILES)
        self.Bind(wx.EVT_MENU, self.OnClearList, id=ID_CLEAR_LIST)
        self.Bind(wx.EVT_MENU, self.OnHelp, id=ID_HELP_SHORTCUTS)
        self.Bind(wx.EVT_MENU, lambda e: self.Close(), item_exit)
        self.Bind(wx.EVT_MENU, self.OnAbout, item_about)

        # Atajos de volumen en menú
        self.Bind(wx.EVT_MENU, lambda e: self.AdjustVolume("music", +5), id=ID_VOL_MUSIC_UP)
        self.Bind(wx.EVT_MENU, lambda e: self.AdjustVolume("music", -5), id=ID_VOL_MUSIC_DOWN)
        self.Bind(wx.EVT_MENU, lambda e: self.AdjustVolume("mic", +5), id=ID_VOL_MIC_UP)
        self.Bind(wx.EVT_MENU, lambda e: self.AdjustVolume("mic", -5), id=ID_VOL_MIC_DOWN)
        self.Bind(wx.EVT_MENU, lambda e: self.AdjustVolume("mon", +5), id=ID_VOL_MON_UP)
        self.Bind(wx.EVT_MENU, lambda e: self.AdjustVolume("mon", -5), id=ID_VOL_MON_DOWN)

    def SetupAccelerators(self):
        """Configura la tabla de aceleradores globales para acceso instantáneo con teclado."""
        entries = [
            wx.AcceleratorEntry(wx.ACCEL_NORMAL, wx.WXK_F1, ID_HELP_SHORTCUTS),
            wx.AcceleratorEntry(wx.ACCEL_NORMAL, wx.WXK_F2, ID_CONFIG_SERVER),
            wx.AcceleratorEntry(wx.ACCEL_NORMAL, wx.WXK_F3, ID_CONFIG_DEVICES),
            wx.AcceleratorEntry(wx.ACCEL_NORMAL, wx.WXK_F5, ID_TRANSMIT),
            wx.AcceleratorEntry(wx.ACCEL_NORMAL, wx.WXK_F6, ID_MIC),
            wx.AcceleratorEntry(wx.ACCEL_NORMAL, wx.WXK_F7, ID_PLAY_PAUSE),
            wx.AcceleratorEntry(wx.ACCEL_NORMAL, wx.WXK_F8, ID_STOP),
            wx.AcceleratorEntry(wx.ACCEL_NORMAL, wx.WXK_F9, ID_NEXT),
            wx.AcceleratorEntry(wx.ACCEL_NORMAL, wx.WXK_F10, ID_PREV),
            wx.AcceleratorEntry(wx.ACCEL_CTRL, ord('O'), ID_ADD_FILES),
            wx.AcceleratorEntry(wx.ACCEL_CTRL, ord('D'), ID_DUCKING),
            wx.AcceleratorEntry(wx.ACCEL_CTRL, wx.WXK_UP, ID_VOL_MUSIC_UP),
            wx.AcceleratorEntry(wx.ACCEL_CTRL, wx.WXK_DOWN, ID_VOL_MUSIC_DOWN),
            wx.AcceleratorEntry(wx.ACCEL_ALT, wx.WXK_UP, ID_VOL_MIC_UP),
            wx.AcceleratorEntry(wx.ACCEL_ALT, wx.WXK_DOWN, ID_VOL_MIC_DOWN),
            wx.AcceleratorEntry(wx.ACCEL_SHIFT, wx.WXK_UP, ID_VOL_MON_UP),
            wx.AcceleratorEntry(wx.ACCEL_SHIFT, wx.WXK_DOWN, ID_VOL_MON_DOWN),
        ]
        accel = wx.AcceleratorTable(entries)
        self.SetAcceleratorTable(accel)

    def SetupTimer(self):
        """Temporizador periódico (250 ms) para refrescar tiempo y oyentes."""
        self.timer = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, self.OnTimerTick, self.timer)
        self.timer.Start(250)

    # -------------------------------------------------------------
    # Gestión de Emisión y Micrófono
    # -------------------------------------------------------------

    def OnToggleBroadcast(self, event):
        """Inicia o detiene la transmisión de radio."""
        is_active, msg, urls = self.engine.toggle_broadcast()

        if is_active:
            self._was_broadcasting = True
            self.btn_broadcast.SetLabel("&Detener Emisión (F5)")
            setup_accessible_control(self.btn_broadcast, "Detener Emisión (F5)", "Detiene la transmisión en vivo.")
            self.SetTitle("Radio Broadcaster Accesible - [¡EN EL AIRE!]")
            url_str = " | ".join(urls) if urls else "Conectado a Icecast"
            self.lbl_stream_url.SetLabel(f"URL de escucha en vivo: {url_str}")
            self.statusbar.SetStatusText("Emisión: EN EL AIRE", 0)
            self.speaker.announce(f"Transmisión iniciada. {url_str}", sound_cue="stream_start")
        else:
            self._was_broadcasting = False
            self.btn_broadcast.SetLabel("&Transmitir en Vivo (F5)")
            setup_accessible_control(self.btn_broadcast, "Transmitir en Vivo (F5)", "Inicia la transmisión hacia los oyentes.")
            self.SetTitle("Radio Broadcaster Accesible - [Detenido]")
            self.lbl_stream_url.SetLabel("URL para oyentes: (Emisión detenida)")
            self.statusbar.SetStatusText("Emisión: Detenida", 0)
            self.speaker.announce("Transmisión detenida", sound_cue="stream_stop")

    def OnToggleMic(self, event):
        """Abre o silencia el micrófono con confirmación sonora."""
        is_open = self.engine.toggle_mic()
        if is_open:
            self.btn_mic.SetLabel("&Silenciar Micrófono (F6)")
            setup_accessible_control(self.btn_mic, "Silenciar Micrófono (F6)", "Cierra el micrófono.")
            self.statusbar.SetStatusText("Micrófono: ABIERTO (Al aire)", 1)
            self.speaker.announce("Micrófono abierto, estás al aire", sound_cue="mic_on", interrupt=True)
        else:
            self.btn_mic.SetLabel("&Abrir Micrófono (F6)")
            setup_accessible_control(self.btn_mic, "Abrir Micrófono (F6)", "Abre el micrófono para salir al aire.")
            self.statusbar.SetStatusText("Micrófono: Silenciado", 1)
            self.speaker.announce("Micrófono silenciado", sound_cue="mic_off", interrupt=True)

    def OnToggleDucking(self, event):
        """
        Alterna la atenuación automática de música.
        Maneja correctamente tanto el clic sobre el checkbox como el atajo de menú Ctrl+D.
        """
        if event and hasattr(event, "GetEventType") and event.GetEventType() == wx.wxEVT_MENU:
            new_val = not self.chk_ducking.GetValue()
            self.chk_ducking.SetValue(new_val)
        else:
            new_val = self.chk_ducking.GetValue()

        self.engine.set_ducking(new_val)
        cue = "ducking_on" if new_val else "ducking_off"
        state_str = "activada" if new_val else "desactivada"
        self.speaker.announce(f"Atenuación automática de música {state_str}", sound_cue=cue)

    def OnToggleMonMic(self, event):
        """Activa o desactiva la auto-escucha de micrófono en monitoreo."""
        val = self.chk_mon_mic.GetValue()
        self.engine.set_monitor_mic(val)
        state_str = "activada" if val else "desactivada"
        self.speaker.announce(f"Auto-escucha de micrófono en auriculares {state_str}")

    # -------------------------------------------------------------
    # Gestión de Volúmenes Independientes
    # -------------------------------------------------------------

    def OnSliderMusic(self, event):
        val = self.slider_music.GetValue()
        self.engine.set_music_volume(val)
        self.lbl_v_music_val.SetLabel(f"{val} %")
        setup_accessible_control(self.slider_music, f"Volumen de música: {val}%")

    def OnSliderMic(self, event):
        val = self.slider_mic.GetValue()
        self.engine.set_mic_volume(val)
        self.lbl_v_mic_val.SetLabel(f"{val} %")
        setup_accessible_control(self.slider_mic, f"Volumen de micrófono: {val}%")

    def OnSliderMon(self, event):
        val = self.slider_mon.GetValue()
        self.engine.set_monitor_volume(val)
        self.lbl_v_mon_val.SetLabel(f"{val} %")
        setup_accessible_control(self.slider_mon, f"Volumen de monitoreo: {val}%")

    def AdjustVolume(self, source: str, delta: int):
        """Ajusta el volumen en saltos de 5% mediante atajos de teclado y lo verbaliza."""
        if source == "music":
            cur = self.slider_music.GetValue()
            new_val = max(0, min(100, cur + delta))
            self.slider_music.SetValue(new_val)
            self.OnSliderMusic(None)
            self.speaker.announce(f"Música: {new_val}%", sound_cue="volume_change", interrupt=True)
        elif source == "mic":
            cur = self.slider_mic.GetValue()
            new_val = max(0, min(150, cur + delta))
            self.slider_mic.SetValue(new_val)
            self.OnSliderMic(None)
            self.speaker.announce(f"Micrófono: {new_val}%", sound_cue="volume_change", interrupt=True)
        elif source == "mon":
            cur = self.slider_mon.GetValue()
            new_val = max(0, min(100, cur + delta))
            self.slider_mon.SetValue(new_val)
            self.OnSliderMon(None)
            self.speaker.announce(f"Monitoreo: {new_val}%", sound_cue="volume_change", interrupt=True)

    # -------------------------------------------------------------
    # Reproductor y Lista de Pistas
    # -------------------------------------------------------------

    def OnAddFiles(self, event):
        """Abre un diálogo accesible para agregar archivos de música."""
        last_dir = self.config.get("last_folder", "")
        wildcard = (
            "Archivos de audio (*.mp3;*.wav;*.flac;*.ogg;*.aiff;*.m4a)|"
            "*.mp3;*.wav;*.flac;*.ogg;*.aiff;*.m4a|Todos los archivos (*.*)|*.*"
        )
        dlg = wx.FileDialog(
            self,
            message="Selecciona archivos de audio para añadir a la radio",
            defaultDir=last_dir,
            wildcard=wildcard,
            style=wx.FD_OPEN | wx.FD_MULTIPLE | wx.FD_FILE_MUST_EXIST
        )

        if dlg.ShowModal() == wx.ID_OK:
            paths = dlg.GetPaths()
            if paths:
                self.config.set("last_folder", os.path.dirname(paths[0]))
                self.playlist_paths.extend(paths)
                for p in paths:
                    self.listbox_music.Append(os.path.basename(p))

                self.engine.player.set_playlist(self.playlist_paths)
                self.config.set("playlist", self.playlist_paths)

                count = len(paths)
                self.speaker.announce(f"Se han añadido {count} archivos de audio a la lista", sound_cue="success")
        dlg.Destroy()

    def OnPlayPause(self, event):
        """Reproduce o pausa la música."""
        if not self.playlist_paths:
            self.speaker.announce("La lista de reproducción está vacía. Añade pistas con Control O.", sound_cue="error")
            return

        if self.engine.player.is_playing and not self.engine.player.is_paused:
            self.engine.player.pause()
            self.btn_play_pause.SetLabel("&Reanudar (F7)")
            self.speaker.announce("Música en pausa")
        elif self.engine.player.is_paused:
            self.engine.player.pause()
            self.btn_play_pause.SetLabel("&Pausar (F7)")
            self.speaker.announce("Música reanudada")
        else:
            sel = self.listbox_music.GetSelection()
            idx = sel if sel != wx.NOT_FOUND else 0
            if self.engine.player.play(idx):
                self.listbox_music.SetSelection(idx)
                self.btn_play_pause.SetLabel("&Pausar (F7)")
                name = os.path.basename(self.playlist_paths[idx])
                self.speaker.announce(f"Reproduciendo: {name}")

    def OnStop(self, event):
        """Detiene la música."""
        self.engine.player.stop()
        self.btn_play_pause.SetLabel("&Reproducir (F7)")
        self.lbl_track_info.SetLabel("Pista: Detenida | 00:00 / 00:00")
        self.statusbar.SetStatusText("Música: Detenida", 2)
        self.speaker.announce("Música detenida")

    def OnNext(self, event):
        """Pasa a la pista siguiente."""
        if self.engine.player.next_track():
            idx = self.engine.player.current_index
            if 0 <= idx < len(self.playlist_paths):
                self.listbox_music.SetSelection(idx)
                self.btn_play_pause.SetLabel("&Pausar (F7)")
                name = os.path.basename(self.playlist_paths[idx])
                self.speaker.announce(f"Siguiente: {name}", sound_cue="track_next")

    def OnPrev(self, event):
        """Vuelve a la pista anterior."""
        if self.engine.player.prev_track():
            idx = self.engine.player.current_index
            if 0 <= idx < len(self.playlist_paths):
                self.listbox_music.SetSelection(idx)
                self.btn_play_pause.SetLabel("&Pausar (F7)")
                name = os.path.basename(self.playlist_paths[idx])
                self.speaker.announce(f"Anterior: {name}", sound_cue="track_prev")

    def OnRemoveFile(self, event):
        """Elimina la pista seleccionada de la lista manteniendo la sincronía del reproductor."""
        sel = self.listbox_music.GetSelection()
        if sel != wx.NOT_FOUND and 0 <= sel < len(self.playlist_paths):
            name = os.path.basename(self.playlist_paths[sel])
            del self.playlist_paths[sel]
            self.listbox_music.Delete(sel)
            self.engine.player.remove_track(sel)
            self.config.set("playlist", self.playlist_paths)

            if self.playlist_paths:
                new_sel = min(sel, len(self.playlist_paths) - 1)
                self.listbox_music.SetSelection(new_sel)

            self.speaker.announce(f"Pista eliminada: {name}")
        else:
            self.speaker.announce("No hay ninguna pista seleccionada para eliminar.")

    def OnClearList(self, event):
        """Limpia la lista de música."""
        self.engine.player.stop()
        self.playlist_paths.clear()
        self.listbox_music.Clear()
        self.engine.player.set_playlist([])
        self.config.set("playlist", [])
        self.lbl_track_info.SetLabel("Pista: Ninguna cargada | 00:00 / 00:00")
        self.speaker.announce("Lista de reproducción vaciada")

    def OnModeChoice(self, event):
        """Modifica el modo de avance de lista."""
        mode_keys = ["loop_all", "repeat_one", "shuffle", "stop_after"]
        sel = self.cb_mode.GetSelection()
        chosen = mode_keys[sel] if 0 <= sel < len(mode_keys) else "loop_all"
        self.engine.player.playback_mode = chosen
        self.config.set("playback_mode", chosen)
        labels = [
            "Repetir toda la lista",
            "Repetir una pista continuamente",
            "Reproducción aleatoria",
            "Detener al terminar cada pista"
        ]
        self.speaker.announce(f"Modo de reproducción: {labels[sel]}")

    def OnListboxActivate(self, event):
        """Al pulsar Enter o doble clic sobre la lista."""
        sel = self.listbox_music.GetSelection()
        if sel != wx.NOT_FOUND:
            self.engine.player.play(sel)
            self.btn_play_pause.SetLabel("&Pausar (F7)")
            name = os.path.basename(self.playlist_paths[sel])
            self.speaker.announce(f"Reproduciendo: {name}")

    def OnListboxKeyDown(self, event):
        key = event.GetKeyCode()
        if key == wx.WXK_DELETE:
            self.OnRemoveFile(None)
        elif key == wx.WXK_RETURN or key == wx.WXK_NUMPAD_ENTER:
            self.OnListboxActivate(None)
        else:
            event.Skip()

    def OnEngineTrackChanged(self):
        """Callback invocado por el hilo de audio al finalizar una pista."""
        wx.CallAfter(self._update_track_ui_after_change)

    def _update_track_ui_after_change(self):
        idx = self.engine.player.current_index
        if 0 <= idx < len(self.playlist_paths):
            self.listbox_music.SetSelection(idx)
            name = os.path.basename(self.playlist_paths[idx])
            self.speaker.announce(f"Reproduciendo: {name}", sound_cue="track_next")

    def OnEngineError(self, message: str):
        """Callback invocado ante errores del reproductor."""
        wx.CallAfter(self.speaker.announce, f"Atención: {message}", "error")

    def OnEngineDisconnect(self, reason: str):
        """Callback invocado si la conexión con el servidor cae inesperadamente."""
        wx.CallAfter(self._handle_unexpected_stream_drop, reason)

    def _handle_unexpected_stream_drop(self, reason: str):
        self._was_broadcasting = False
        self.btn_broadcast.SetLabel("&Transmitir en Vivo (F5)")
        setup_accessible_control(self.btn_broadcast, "Transmitir en Vivo (F5)", "Inicia la transmisión hacia los oyentes.")
        self.SetTitle("Radio Broadcaster Accesible - [Detenido]")
        self.lbl_stream_url.SetLabel("URL para oyentes: (Emisión desconectada)")
        self.statusbar.SetStatusText("Emisión: Desconectada", 0)
        self.speaker.announce(f"Aviso importante: La transmisión se ha detenido. {reason}", sound_cue="error")

    # -------------------------------------------------------------
    # Temporizador y Actualizaciones Periódicas
    # -------------------------------------------------------------

    def OnTimerTick(self, event):
        # 1. Supervisar estado de emisión y detectar desconexiones silenciosas
        is_broadcasting_now = self.engine.broadcaster.is_broadcasting()

        if self._was_broadcasting and not is_broadcasting_now:
            # La emisión se cayó inesperadamente en segundo plano
            self._handle_unexpected_stream_drop("Conexión perdida.")
        elif is_broadcasting_now:
            self._was_broadcasting = True
            listeners = self.engine.broadcaster.get_listener_count()
            listener_text = f" ({listeners} oyentes)" if listeners > 0 else ""
            self.statusbar.SetStatusText(f"Emisión: EN EL AIRE{listener_text}", 0)

        # 2. Actualizar tiempo transcurrido de música
        if self.engine.player.is_playing:
            cur, tot, name = self.engine.player.get_progress()
            cur_str = f"{int(cur // 60):02d}:{int(cur % 60):02d}"
            tot_str = f"{int(tot // 60):02d}:{int(tot % 60):02d}"
            state = "Pausada" if self.engine.player.is_paused else "Reproduciendo"
            self.lbl_track_info.SetLabel(f"{state}: {name} [{cur_str} / {tot_str}]")
            self.statusbar.SetStatusText(f"Música: {name} ({cur_str})", 2)

    # -------------------------------------------------------------
    # Diálogos de Configuración y Ayuda
    # -------------------------------------------------------------

    def OnConfigServer(self, event):
        """Abre la ventana de configuración del servidor."""
        dlg = ServerConfigDialog(self, self.config)
        dlg.ShowModal()
        dlg.Destroy()

    def OnConfigDevices(self, event):
        """Abre la ventana de configuración de tarjetas de sonido."""
        dlg = DevicesDialog(self, self.config, self.engine)
        dlg.ShowModal()
        dlg.Destroy()

    def OnHelp(self, event):
        """Abre la guía accesible de atajos de teclado."""
        dlg = HelpDialog(self)
        dlg.ShowModal()
        dlg.Destroy()

    def OnAbout(self, event):
        """Muestra información sobre la aplicación."""
        info = wx.adv.AboutDialogInfo()
        info.SetName("Radio Broadcaster Accesible")
        info.SetVersion("1.0.0")
        info.SetDescription(
            "Emisora y mezclador de radio accesible con wxPython.\n"
            "Diseñado para transmisiones en vivo con lectores de pantalla.\n"
            "Permite transmitir música local y micrófono con volúmenes independientes,\n"
            "atenuación automática (Ducking) y compatibilidad con Icecast 2 y Servidor Local."
        )
        info.SetCopyright("(C) 2026 - Accesibilidad para Todos")
        wx.adv.AboutBox(info)

    def set_status(self, text: str):
        """Permite que el módulo de accesibilidad actualice la barra de estado de forma segura."""
        if hasattr(self, "statusbar") and self.statusbar:
            self.statusbar.SetStatusText(text, 0)

    def OnClose(self, event):
        """Cierre limpio de recursos de audio y guardado final."""
        if self.timer.IsRunning():
            self.timer.Stop()
        self.engine.stop()
        self.config.save()
        self.Destroy()
