"""
Panel de controles de reproducción accesible.
Incluye botones con teclas de acceso rápido, control deslizante de volumen y etiqueta de estado.
"""
import wx
from typing import Callable, Optional


class ControlsPanel(wx.Panel):
    """Barra accesible de botones y controles multimedia."""

    def __init__(
        self,
        parent,
        on_play_pause: Callable[[], None],
        on_stop: Callable[[], None],
        on_prev: Callable[[], None],
        on_next: Callable[[], None],
        on_toggle_fav: Callable[[], None],
        on_volume_change: Callable[[int], None],
        on_toggle_mute: Callable[[], None],
        on_toggle_fullscreen: Callable[[], None],
        initial_volume: int = 80
    ):
        super().__init__(parent, id=wx.ID_ANY)
        self.SetName("Controles de reproducción")

        self.on_play_pause = on_play_pause
        self.on_stop = on_stop
        self.on_prev = on_prev
        self.on_next = on_next
        self.on_toggle_fav = on_toggle_fav
        self.on_volume_change = on_volume_change
        self.on_toggle_mute = on_toggle_mute
        self.on_toggle_fullscreen = on_toggle_fullscreen

        self._init_ui(initial_volume)

    def _init_ui(self, initial_vol: int) -> None:
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        row_sizer = wx.BoxSizer(wx.HORIZONTAL)

        # Botón Reproducir / Pausar
        self.btn_play_pause = wx.Button(self, label="&Reproducir")
        self.btn_play_pause.SetName("Reproducir o pausar canal")
        self.btn_play_pause.SetToolTip("Alternar reproducción y pausa (Tecla Espacio)")
        self.btn_play_pause.Bind(wx.EVT_BUTTON, lambda e: self.on_play_pause())
        row_sizer.Add(self.btn_play_pause, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 4)

        # Botón Detener
        self.btn_stop = wx.Button(self, label="&Detener")
        self.btn_stop.SetName("Detener transmisión")
        self.btn_stop.SetToolTip("Detener reproducción activa (Tecla S)")
        self.btn_stop.Bind(wx.EVT_BUTTON, lambda e: self.on_stop())
        row_sizer.Add(self.btn_stop, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 4)

        # Botón Anterior
        self.btn_prev = wx.Button(self, label="&Anterior")
        self.btn_prev.SetName("Canal anterior")
        self.btn_prev.SetToolTip("Ir al canal anterior en la lista (Alt + Izquierda)")
        self.btn_prev.Bind(wx.EVT_BUTTON, lambda e: self.on_prev())
        row_sizer.Add(self.btn_prev, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 4)

        # Botón Siguiente
        self.btn_next = wx.Button(self, label="Si&guiente")
        self.btn_next.SetName("Canal siguiente")
        self.btn_next.SetToolTip("Ir al siguiente canal en la lista (Alt + Derecha)")
        self.btn_next.Bind(wx.EVT_BUTTON, lambda e: self.on_next())
        row_sizer.Add(self.btn_next, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 4)

        # Botón Favorito
        self.btn_fav = wx.Button(self, label="&Favorito")
        self.btn_fav.SetName("Añadir o quitar de favoritos")
        self.btn_fav.SetToolTip("Alternar favorito del canal seleccionado (Ctrl + D)")
        self.btn_fav.Bind(wx.EVT_BUTTON, lambda e: self.on_toggle_fav())
        row_sizer.Add(self.btn_fav, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 4)

        # Separador visual
        row_sizer.AddSpacer(12)

        # Etiqueta y deslizador de volumen
        lbl_vol = wx.StaticText(self, label="&Volumen:")
        lbl_vol.SetName("Etiqueta de volumen")
        row_sizer.Add(lbl_vol, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 4)

        self.slider_vol = wx.Slider(self, value=initial_vol, minValue=0, maxValue=100, size=(120, -1))
        self.slider_vol.SetName("Deslizador de volumen")
        self.slider_vol.SetHelpText("Ajuste el volumen entre 0 y 100 con las flechas o teclas de página")
        self.slider_vol.Bind(wx.EVT_SLIDER, self._on_slider_change)
        row_sizer.Add(self.slider_vol, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 4)

        # Botón Silenciar
        self.btn_mute = wx.Button(self, label="&Silenciar")
        self.btn_mute.SetName("Silenciar o activar audio")
        self.btn_mute.SetToolTip("Alternar silencio (Tecla M)")
        self.btn_mute.Bind(wx.EVT_BUTTON, lambda e: self.on_toggle_mute())
        row_sizer.Add(self.btn_mute, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 4)

        # Botón Pantalla Completa
        self.btn_fullscreen = wx.Button(self, label="Pantalla &completa")
        self.btn_fullscreen.SetName("Alternar pantalla completa")
        self.btn_fullscreen.SetToolTip("Ver video en pantalla completa (Tecla F11)")
        self.btn_fullscreen.Bind(wx.EVT_BUTTON, lambda e: self.on_toggle_fullscreen())
        row_sizer.Add(self.btn_fullscreen, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 4)

        main_sizer.Add(row_sizer, 0, wx.EXPAND | wx.ALL, 4)

        # Fila de texto de estado actual
        self.lbl_status = wx.StaticText(self, label="Estado: Inactivo. Abra una lista M3U para comenzar.")
        self.lbl_status.SetName("Estado de reproducción")
        main_sizer.Add(self.lbl_status, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 6)

        self.SetSizer(main_sizer)

    def _on_slider_change(self, event) -> None:
        val = self.slider_vol.GetValue()
        self.on_volume_change(val)

    def update_play_state(self, is_playing: bool) -> None:
        """Actualiza la etiqueta del botón Reproducir/Pausar."""
        if is_playing:
            self.btn_play_pause.SetLabel("&Pausar")
            self.btn_play_pause.SetName("Pausar reproducción")
        else:
            self.btn_play_pause.SetLabel("&Reproducir")
            self.btn_play_pause.SetName("Reproducir canal")

    def update_mute_state(self, is_muted: bool) -> None:
        """Actualiza la etiqueta del botón de silencio."""
        if is_muted:
            self.btn_mute.SetLabel("Activar &audio")
            self.btn_mute.SetName("Activar audio")
        else:
            self.btn_mute.SetLabel("&Silenciar")
            self.btn_mute.SetName("Silenciar audio")

    def set_volume_value(self, val: int) -> None:
        self.slider_vol.SetValue(max(0, min(100, val)))

    def set_status_text(self, text: str) -> None:
        self.lbl_status.SetLabel(text)
