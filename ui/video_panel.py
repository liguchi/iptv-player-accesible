"""
Panel de visualización de video para VLC.
Proporciona el lienzo sobre el cual libvlc dibuja la transmisión activa.
"""
import wx
from typing import Optional, Callable


class VideoPanel(wx.Panel):
    """Lienzo para renderizar el video del reproductor VLC."""

    def __init__(self, parent, on_fullscreen_toggle: Optional[Callable[[], None]] = None):
        super().__init__(parent, id=wx.ID_ANY, style=wx.WANTS_CHARS | wx.BORDER_SUNKEN)
        self.SetName("Visor de video")
        self.SetHelpText("Área de visualización del canal. Doble clic o F11 para alternar pantalla completa.")
        self.SetBackgroundColour(wx.Colour(15, 15, 20))

        self.on_fullscreen_toggle = on_fullscreen_toggle

        self.Bind(wx.EVT_LEFT_DCLICK, self._on_double_click)
        self.Bind(wx.EVT_PAINT, self._on_paint)

    def _on_paint(self, event) -> None:
        dc = wx.PaintDC(self)
        # Solo dibujamos texto si el panel está visible y vacío
        size = self.GetClientSize()
        if size.width > 100 and size.height > 60:
            dc.SetTextForeground(wx.Colour(140, 140, 150))
            dc.SetFont(wx.SystemSettings.GetFont(wx.SYS_DEFAULT_GUI_FONT))
            msg = "Visor de video (Espacio para reproducir / F11 pantalla completa)"
            w, h = dc.GetTextExtent(msg)
            dc.DrawText(msg, max(10, (size.width - w) // 2), max(10, (size.height - h) // 2))

    def _on_double_click(self, event) -> None:
        if self.on_fullscreen_toggle:
            self.on_fullscreen_toggle()
        event.Skip()
