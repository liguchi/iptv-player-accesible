"""
Diálogo de propiedades y categorización personalizada de un canal.
Permite ver la información del canal, asignar una categoría personalizada y
marcar a cuáles listas de favoritos debe pertenecer mediante casillas de verificación.
"""
import wx
from models import Channel
from favorites_manager import FavoritesManager
from category_manager import CategoryManager
from accessibility import get_speaker


class ChannelDialog(wx.Dialog):
    """Ventana para inspeccionar canal, cambiar categoría y asignar listas de favoritos."""

    def __init__(self, parent, channel: Channel, fav_mgr: FavoritesManager, cat_mgr: CategoryManager):
        super().__init__(
            parent,
            title=f"Propiedades del Canal - {channel.name}",
            size=(500, 520),
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        self.channel = channel
        self.fav_mgr = fav_mgr
        self.cat_mgr = cat_mgr
        self.speaker = get_speaker(parent)

        self._init_ui()
        self.CenterOnParent()

    def _init_ui(self) -> None:
        main_sizer = wx.BoxSizer(wx.VERTICAL)

        # Nombre del canal
        lbl_name = wx.StaticText(self, label="&Nombre del canal:")
        main_sizer.Add(lbl_name, 0, wx.LEFT | wx.RIGHT | wx.TOP, 10)
        self.txt_name = wx.TextCtrl(self, value=self.channel.name)
        self.txt_name.SetName("Nombre del canal")
        main_sizer.Add(self.txt_name, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        # Categoría original y categoría personalizada
        lbl_orig_cat = wx.StaticText(self, label=f"Categoría original de la lista: {self.channel.group_title}")
        lbl_orig_cat.SetName("Categoría original")
        main_sizer.Add(lbl_orig_cat, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        lbl_custom_cat = wx.StaticText(self, label="&Categoría personalizada (escriba o elija una):")
        main_sizer.Add(lbl_custom_cat, 0, wx.LEFT | wx.RIGHT | wx.TOP, 6)

        existing_cats = self.cat_mgr.get_custom_categories()
        current_val = self.channel.custom_group or ""
        self.cmb_cat = wx.ComboBox(self, value=current_val, choices=existing_cats, style=wx.CB_DROPDOWN)
        self.cmb_cat.SetName("Categoría personalizada")
        self.cmb_cat.SetHelpText("Escriba un nuevo nombre de categoría o seleccione uno existente de la lista.")
        main_sizer.Add(self.cmb_cat, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        # Listas de favoritos (CheckListBox para accesibilidad directa de casillas)
        lbl_favs = wx.StaticText(self, label="&Pertenece a las siguientes listas de favoritos:")
        main_sizer.Add(lbl_favs, 0, wx.LEFT | wx.RIGHT | wx.TOP, 6)

        all_lists = self.fav_mgr.get_list_names()
        self.chk_lists = wx.CheckListBox(self, choices=all_lists)
        self.chk_lists.SetName("Listas de favoritos del canal")
        self.chk_lists.SetHelpText("Marque o desmarque con la barra espaciadora las listas en las que desea incluir este canal.")

        # Marcar las listas donde ya está el canal
        for i, list_name in enumerate(all_lists):
            if self.fav_mgr.is_in_list(list_name, self.channel.id):
                self.chk_lists.Check(i, True)

        main_sizer.Add(self.chk_lists, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        # URL de transmisión
        lbl_url = wx.StaticText(self, label="&Enlace de transmisión (URL):")
        main_sizer.Add(lbl_url, 0, wx.LEFT | wx.RIGHT | wx.TOP, 6)
        self.txt_url = wx.TextCtrl(self, value=self.channel.url, style=wx.TE_READONLY)
        self.txt_url.SetName("Enlace de transmisión")
        main_sizer.Add(self.txt_url, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        # Botones inferiores (Aceptar / Cancelar)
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
        # 1. Guardar nombre si fue editado
        new_name = self.txt_name.GetValue().strip()
        if new_name:
            self.channel.name = new_name

        # 2. Guardar categoría personalizada
        new_cat = self.cmb_cat.GetValue().strip()
        if new_cat:
            self.cat_mgr.add_custom_category(new_cat)
            self.cat_mgr.assign_category_to_channel(self.channel, new_cat)
        else:
            self.cat_mgr.reset_channel_category(self.channel)

        # 3. Guardar pertenencia a listas de favoritos
        all_lists = self.fav_mgr.get_list_names()
        for i, list_name in enumerate(all_lists):
            is_checked = self.chk_lists.IsChecked(i)
            currently_in = self.fav_mgr.is_in_list(list_name, self.channel.id)

            if is_checked and not currently_in:
                self.fav_mgr.add_channel(list_name, self.channel)
            elif not is_checked and currently_in:
                self.fav_mgr.remove_channel(list_name, self.channel.id)

        self.speaker.announce(f"Propiedades del canal '{self.channel.name}' actualizadas.", "success")
        self.EndModal(wx.ID_OK)
