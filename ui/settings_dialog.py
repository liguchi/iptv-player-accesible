"""
Diálogo accesible de Preferencias de la aplicación.
Permite configurar caché de red, User-Agent, anuncios para lectores de pantalla,
reconexión automática y carga de la última lista al iniciar.
"""
import wx
from config import load_config, save_config


class SettingsDialog(wx.Dialog):
    """Ventana de configuración accesible."""

    def __init__(self, parent):
        super().__init__(
            parent,
            title="Preferencias - IPTV Player Accesible",
            size=(500, 380),
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        self.config = load_config()
        self._init_ui()
        self.CenterOnParent()

    def _init_ui(self) -> None:
        main_sizer = wx.BoxSizer(wx.VERTICAL)

        # Caché de red
        lbl_cache = wx.StaticText(self, label="&Caché de red en milisegundos (500 - 10000):")
        main_sizer.Add(lbl_cache, 0, wx.LEFT | wx.RIGHT | wx.TOP, 10)
        self.spin_cache = wx.SpinCtrl(
            self,
            min=500,
            max=10000,
            initial=int(self.config.get("network_caching_ms", 1500))
        )
        self.spin_cache.SetName("Caché de red en milisegundos")
        self.spin_cache.SetHelpText("Un valor mayor reduce cortes en conexiones lentas, pero aumenta el tiempo de carga.")
        main_sizer.Add(self.spin_cache, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        # User-Agent por defecto
        lbl_ua = wx.StaticText(self, label="&User-Agent predeterminado:")
        main_sizer.Add(lbl_ua, 0, wx.LEFT | wx.RIGHT | wx.TOP, 6)
        self.txt_ua = wx.TextCtrl(self, value=self.config.get("user_agent", ""))
        self.txt_ua.SetName("User-Agent predeterminado")
        main_sizer.Add(self.txt_ua, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        # Casillas de verificación accesibles
        self.chk_sr = wx.CheckBox(self, label="Activar &anuncios hablados y sonoros para lectores de pantalla")
        self.chk_sr.SetValue(bool(self.config.get("screen_reader_announcements", True)))
        main_sizer.Add(self.chk_sr, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        self.chk_reconnect = wx.CheckBox(self, label="Activar &reconexión automática ante cortes de transmisión")
        self.chk_reconnect.SetValue(bool(self.config.get("auto_reconnect", True)))
        main_sizer.Add(self.chk_reconnect, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        self.chk_load_last = wx.CheckBox(self, label="&Cargar automáticamente la última lista desde caché al iniciar")
        self.chk_load_last.SetValue(bool(self.config.get("load_last_playlist_on_start", True)))
        main_sizer.Add(self.chk_load_last, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)

        # Botones Guardar / Cancelar
        btn_sizer = wx.StdDialogButtonSizer()
        self.btn_ok = wx.Button(self, wx.ID_OK, label="&Guardar")
        self.btn_cancel = wx.Button(self, wx.ID_CANCEL, label="&Cancelar")
        btn_sizer.AddButton(self.btn_ok)
        btn_sizer.AddButton(self.btn_cancel)
        btn_sizer.Realize()

        self.btn_ok.Bind(wx.EVT_BUTTON, self._on_save)
        main_sizer.Add(btn_sizer, 0, wx.EXPAND | wx.ALL, 10)
        self.SetSizer(main_sizer)

    def _on_save(self, event) -> None:
        self.config["network_caching_ms"] = self.spin_cache.GetValue()
        self.config["user_agent"] = self.txt_ua.GetValue().strip()
        self.config["screen_reader_announcements"] = self.chk_sr.GetValue()
        self.config["auto_reconnect"] = self.chk_reconnect.GetValue()
        self.config["load_last_playlist_on_start"] = self.chk_load_last.GetValue()
        save_config(self.config)
        self.EndModal(wx.ID_OK)
