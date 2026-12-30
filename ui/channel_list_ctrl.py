"""
Control de lista virtual accesible para canales IPTV.
Implementa wx.LC_VIRTUAL para soportar decenas de miles de canales sin pérdida de rendimiento,
permitiendo a lectores de pantalla (NVDA/JAWS) interactuar sin demoras ni congelamientos.
"""
import wx
from typing import List, Optional, Callable
from models import Channel
from favorites_manager import FavoritesManager


class ChannelListCtrl(wx.ListCtrl):
    """Lista virtual optimizada para accesibilidad y alto rendimiento."""

    def __init__(
        self,
        parent,
        favorites_manager: FavoritesManager,
        on_activate: Optional[Callable[[Channel], None]] = None,
        on_context_menu: Optional[Callable[[wx.Point, Channel], None]] = None
    ):
        super().__init__(
            parent,
            id=wx.ID_ANY,
            style=wx.LC_REPORT | wx.LC_VIRTUAL | wx.LC_SINGLE_SEL | wx.BORDER_SUNKEN
        )
        self.SetName("Lista de canales")
        self.SetHelpText("Navegue con las flechas arriba y abajo. Presione Enter o Espacio para reproducir.")

        self.fav_mgr = favorites_manager
        self.on_activate = on_activate
        self.on_context_menu = on_context_menu

        self.channels: List[Channel] = []
        self.current_playing_id: Optional[str] = None

        # Atributos visuales para elementos destacados
        self.attr_playing = wx.ItemAttr()
        self.attr_playing.SetTextColour(wx.Colour(0, 100, 0))
        self.attr_playing.SetFont(wx.SystemSettings.GetFont(wx.SYS_DEFAULT_GUI_FONT).Bold())

        self.attr_fav = wx.ItemAttr()
        self.attr_fav.SetTextColour(wx.Colour(180, 100, 0))

        self.attr_normal = wx.ItemAttr()

        self._setup_columns()
        self._bind_events()

    def _setup_columns(self) -> None:
        """Crea las columnas con encabezados descriptivos para lectores de pantalla."""
        self.InsertColumn(0, "Canal", wx.LIST_FORMAT_LEFT, width=280)
        self.InsertColumn(1, "Categoría", wx.LIST_FORMAT_LEFT, width=180)
        self.InsertColumn(2, "Favorito", wx.LIST_FORMAT_LEFT, width=150)
        self.InsertColumn(3, "Enlace de Transmisión", wx.LIST_FORMAT_LEFT, width=320)

    def _bind_events(self) -> None:
        self.Bind(wx.EVT_LIST_ITEM_ACTIVATED, self._on_item_activated)
        self.Bind(wx.EVT_CONTEXT_MENU, self._on_context_menu_event)
        self.Bind(wx.EVT_KEY_DOWN, self._on_key_down)

    def set_channels(self, channels: List[Channel]) -> None:
        """Asigna la lista de canales y actualiza el contador virtual inmediatamente."""
        self.channels = channels
        self.SetItemCount(len(channels))
        if channels:
            # Seleccionar el primer elemento si ninguno está seleccionado
            if self.GetSelectedItemCount() == 0:
                self.select_channel_by_index(0)
        self.Refresh()

    def set_playing_channel_id(self, channel_id: Optional[str]) -> None:
        """Actualiza el canal actualmente en reproducción para destacarlo."""
        self.current_playing_id = channel_id
        self.Refresh()

    def get_selected_index(self) -> int:
        """Devuelve el índice del canal seleccionado o -1."""
        return self.GetFirstSelected()

    def get_selected_channel(self) -> Optional[Channel]:
        """Devuelve el objeto Channel seleccionado o None."""
        idx = self.get_selected_index()
        if 0 <= idx < len(self.channels):
            return self.channels[idx]
        return None

    def select_channel_by_index(self, index: int) -> None:
        """Selecciona y enfoca un canal por su índice."""
        if 0 <= index < len(self.channels):
            self.Select(index, True)
            self.Focus(index)
            self.EnsureVisible(index)

    def select_channel(self, channel: Channel) -> None:
        """Busca y selecciona un canal por su ID."""
        for i, ch in enumerate(self.channels):
            if ch.id == channel.id:
                self.select_channel_by_index(i)
                break

    # Métodos virtuales obligatorios para wx.LC_VIRTUAL
    def OnGetItemText(self, item: int, col: int) -> str:
        if item < 0 or item >= len(self.channels):
            return ""
        ch = self.channels[item]

        if col == 0:
            prefix = "▶ " if self.current_playing_id == ch.id else ""
            return f"{prefix}{ch.name}"
        elif col == 1:
            return ch.category
        elif col == 2:
            lists = self.fav_mgr.get_lists_containing_channel(ch.id)
            if lists:
                return f"Sí ({', '.join(lists)})"
            return "No"
        elif col == 3:
            return ch.url
        return ""

    def OnGetItemAttr(self, item: int) -> wx.ItemAttr:
        if 0 <= item < len(self.channels):
            ch = self.channels[item]
            if self.current_playing_id == ch.id:
                return self.attr_playing
            if self.fav_mgr.is_favorite_anywhere(ch.id):
                return self.attr_fav
        return self.attr_normal

    def _on_item_activated(self, event) -> None:
        channel = self.get_selected_channel()
        if channel and self.on_activate:
            self.on_activate(channel)

    def _on_key_down(self, event: wx.KeyEvent) -> None:
        key = event.GetKeyCode()
        # Espacio también puede activar la reproducción si está enfocado en la lista
        if key == wx.WXK_SPACE:
            channel = self.get_selected_channel()
            if channel and self.on_activate:
                self.on_activate(channel)
                return
        event.Skip()

    def _on_context_menu_event(self, event: wx.ContextMenuEvent) -> None:
        pos = event.GetPosition()
        if pos == wx.DefaultPosition:
            # Activado por teclado (tecla Aplicaciones o Shift+F10)
            idx = self.get_selected_index()
            if idx >= 0:
                rect = self.GetItemRect(idx)
                client_pt = wx.Point(rect.x + 20, rect.y + 10)
                pos = self.ClientToScreen(client_pt)
            else:
                pos = self.ClientToScreen(wx.Point(20, 20))

        channel = self.get_selected_channel()
        if self.on_context_menu and channel:
            self.on_context_menu(pos, channel)
        else:
            event.Skip()
