"""
Diálogo para abrir una lista M3U remota mediante URL.
Permite ingresar la URL, especificar un User-Agent y pegar rápidamente desde el portapapeles.
"""
import wx


class UrlDialog(wx.Dialog):
    """Ventana para ingresar URL de listas remotas M3U."""

    def __init__(self, parent, default_ua: str = ""):
        super().__init__(
            parent,
            title="Abrir Lista IPTV desde URL",
            size=(480, 260),
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        self.default_ua = default_ua
        self._init_ui()
        self._check_clipboard()
        self.CenterOnParent()

    def _init_ui(self) -> None:
        main_sizer = wx.BoxSizer(wx.VERTICAL)

        # Campo URL
        lbl_url = wx.StaticText(self, label="&Dirección URL de la lista M3U:")
        main_sizer.Add(lbl_url, 0, wx.LEFT | wx.RIGHT | wx.TOP, 10)

        url_row = wx.BoxSizer(wx.HORIZONTAL)
        self.txt_url = wx.TextCtrl(self)
        self.txt_url.SetName("Dirección URL de la lista")
        self.txt_url.SetHelpText("Pegue o escriba la dirección web HTTP o HTTPS de su lista M3U de proveedor IPTV.")
        url_row.Add(self.txt_url, 1, wx.EXPAND | wx.RIGHT, 6)

        btn_paste = wx.Button(self, label="&Pegar")
        btn_paste.SetName("Pegar desde el portapapeles")
        btn_paste.Bind(wx.EVT_BUTTON, self._on_paste)
        url_row.Add(btn_paste, 0)
        main_sizer.Add(url_row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        # Campo User-Agent opcional
        lbl_ua = wx.StaticText(self, label="&User-Agent personalizado (opcional):")
        main_sizer.Add(lbl_ua, 0, wx.LEFT | wx.RIGHT | wx.TOP, 6)

        self.txt_ua = wx.TextCtrl(self, value=self.default_ua)
        self.txt_ua.SetName("User Agent personalizado")
        self.txt_ua.SetHelpText("Algunos proveedores exigen un User-Agent de VLC o GSE IPTV. Puede dejar el predeterminado.")
        main_sizer.Add(self.txt_ua, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)

        # Botones de diálogo
        btn_sizer = wx.StdDialogButtonSizer()
        self.btn_ok = wx.Button(self, wx.ID_OK, label="&Cargar lista")
        self.btn_cancel = wx.Button(self, wx.ID_CANCEL, label="&Cancelar")
        btn_sizer.AddButton(self.btn_ok)
        btn_sizer.AddButton(self.btn_cancel)
        btn_sizer.Realize()

        main_sizer.Add(btn_sizer, 0, wx.EXPAND | wx.ALL, 10)
        self.SetSizer(main_sizer)

    def _check_clipboard(self) -> None:
        """Si el portapapeles contiene una URL válida, la coloca automáticamente en el campo."""
        if wx.TheClipboard.Open():
            if wx.TheClipboard.IsSupported(wx.DataFormat(wx.DF_TEXT)):
                data = wx.TextDataObject()
                wx.TheClipboard.GetData(data)
                text = data.GetText().strip()
                if text.startswith("http://") or text.startswith("https://"):
                    self.txt_url.SetValue(text)
                    self.txt_url.SelectAll()
            wx.TheClipboard.Close()

    def _on_paste(self, event) -> None:
        if wx.TheClipboard.Open():
            if wx.TheClipboard.IsSupported(wx.DataFormat(wx.DF_TEXT)):
                data = wx.TextDataObject()
                wx.TheClipboard.GetData(data)
                self.txt_url.SetValue(data.GetText().strip())
            wx.TheClipboard.Close()

    def get_url(self) -> str:
        return self.txt_url.GetValue().strip()

    def get_user_agent(self) -> str:
        return self.txt_ua.GetValue().strip()
