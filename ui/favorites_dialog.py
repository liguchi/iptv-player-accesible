"""
Diálogo accesible para la gestión de listas independientes de favoritos.
Permite crear, renombrar, eliminar, exportar e importar listas de favoritos.
"""
import wx
import os
from favorites_manager import FavoritesManager
from accessibility import get_speaker


class FavoritesDialog(wx.Dialog):
    """Ventana de administración de listas de favoritos."""

    def __init__(self, parent, fav_manager: FavoritesManager):
        super().__init__(
            parent,
            title="Administrador de Listas de Favoritos",
            size=(520, 420),
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        self.fav_mgr = fav_manager
        self.speaker = get_speaker(parent)

        self._init_ui()
        self._refresh_list_box()
        self.CenterOnParent()

    def _init_ui(self) -> None:
        main_sizer = wx.BoxSizer(wx.VERTICAL)

        lbl = wx.StaticText(self, label="&Listas de favoritos disponibles:")
        lbl.SetName("Listas de favoritos disponibles")
        main_sizer.Add(lbl, 0, wx.ALL, 8)

        content_sizer = wx.BoxSizer(wx.HORIZONTAL)

        # ListBox de listas de favoritos
        self.list_box = wx.ListBox(self, style=wx.LB_SINGLE | wx.LB_NEEDED_SB)
        self.list_box.SetName("Listas de favoritos")
        self.list_box.SetHelpText("Seleccione una lista con las flechas y use los botones adyacentes para gestionarla.")
        self.list_box.Bind(wx.EVT_LISTBOX, self._on_selection_changed)
        content_sizer.Add(self.list_box, 1, wx.EXPAND | wx.ALL, 6)

        # Botones de acción en columna derecha
        btn_sizer = wx.BoxSizer(wx.VERTICAL)

        self.btn_new = wx.Button(self, label="&Nueva lista...")
        self.btn_new.SetName("Crear nueva lista de favoritos")
        self.btn_new.Bind(wx.EVT_BUTTON, self._on_new_list)
        btn_sizer.Add(self.btn_new, 0, wx.EXPAND | wx.BOTTOM, 6)

        self.btn_rename = wx.Button(self, label="&Renombrar...")
        self.btn_rename.SetName("Renombrar lista seleccionada")
        self.btn_rename.Bind(wx.EVT_BUTTON, self._on_rename_list)
        btn_sizer.Add(self.btn_rename, 0, wx.EXPAND | wx.BOTTOM, 6)

        self.btn_delete = wx.Button(self, label="&Eliminar lista")
        self.btn_delete.SetName("Eliminar lista seleccionada")
        self.btn_delete.Bind(wx.EVT_BUTTON, self._on_delete_list)
        btn_sizer.Add(self.btn_delete, 0, wx.EXPAND | wx.BOTTOM, 14)

        self.btn_export = wx.Button(self, label="&Exportar a M3U...")
        self.btn_export.SetName("Exportar lista seleccionada a archivo M3U")
        self.btn_export.Bind(wx.EVT_BUTTON, self._on_export_m3u)
        btn_sizer.Add(self.btn_export, 0, wx.EXPAND | wx.BOTTOM, 6)

        self.btn_import = wx.Button(self, label="&Importar desde M3U...")
        self.btn_import.SetName("Importar canales desde archivo M3U a esta lista")
        self.btn_import.Bind(wx.EVT_BUTTON, self._on_import_m3u)
        btn_sizer.Add(self.btn_import, 0, wx.EXPAND | wx.BOTTOM, 6)

        content_sizer.Add(btn_sizer, 0, wx.EXPAND | wx.ALL, 6)
        main_sizer.Add(content_sizer, 1, wx.EXPAND | wx.ALL, 6)

        # Botón Cerrar inferior
        bottom_sizer = wx.BoxSizer(wx.HORIZONTAL)
        bottom_sizer.AddStretchSpacer()
        self.btn_close = wx.Button(self, wx.ID_CANCEL, label="&Cerrar")
        bottom_sizer.Add(self.btn_close, 0, wx.ALL, 8)
        main_sizer.Add(bottom_sizer, 0, wx.EXPAND)

        self.SetSizer(main_sizer)

    def _refresh_list_box(self, select_name: str = "") -> None:
        self.list_box.Clear()
        names = self.fav_mgr.get_list_names()
        selected_idx = 0
        for i, name in enumerate(names):
            channels_count = len(self.fav_mgr.get_channels_in_list(name))
            label = f"{name} ({channels_count} canales)"
            self.list_box.Append(label, name)
            if name == select_name:
                selected_idx = i

        if names:
            self.list_box.SetSelection(selected_idx)
        self._update_buttons()

    def _get_current_selected_name(self) -> str:
        idx = self.list_box.GetSelection()
        if idx != wx.NOT_FOUND:
            return self.list_box.GetClientData(idx)
        return ""

    def _on_selection_changed(self, event) -> None:
        self._update_buttons()

    def _update_buttons(self) -> None:
        has_sel = self.list_box.GetSelection() != wx.NOT_FOUND
        self.btn_rename.Enable(has_sel)
        self.btn_delete.Enable(has_sel)
        self.btn_export.Enable(has_sel)
        self.btn_import.Enable(has_sel)

    def _on_new_list(self, event) -> None:
        dlg = wx.TextEntryDialog(self, "Nombre de la nueva lista de favoritos:", "Crear Lista de Favoritos")
        dlg.SetName("Cuadro de diálogo crear lista de favoritos")
        if dlg.ShowModal() == wx.ID_OK:
            name = dlg.GetValue().strip()
            if name:
                if self.fav_mgr.create_list(name):
                    self.speaker.announce(f"Lista de favoritos '{name}' creada con éxito.", "success")
                    self._refresh_list_box(select_name=name)
                else:
                    wx.MessageBox("Ya existe una lista con ese nombre o el nombre no es válido.", "Aviso", wx.OK | wx.ICON_WARNING, self)
        dlg.Destroy()

    def _on_rename_list(self, event) -> None:
        current_name = self._get_current_selected_name()
        if not current_name:
            return
        dlg = wx.TextEntryDialog(self, f"Nuevo nombre para '{current_name}':", "Renombrar Lista", value=current_name)
        if dlg.ShowModal() == wx.ID_OK:
            new_name = dlg.GetValue().strip()
            if new_name and new_name != current_name:
                if self.fav_mgr.rename_list(current_name, new_name):
                    self.speaker.announce(f"Lista renombrada a '{new_name}'.", "success")
                    self._refresh_list_box(select_name=new_name)
                else:
                    wx.MessageBox("No se pudo renombrar la lista. Compruebe que el nombre no esté duplicado.", "Aviso", wx.OK | wx.ICON_WARNING, self)
        dlg.Destroy()

    def _on_delete_list(self, event) -> None:
        current_name = self._get_current_selected_name()
        if not current_name:
            return
        res = wx.MessageBox(
            f"¿Está seguro de que desea eliminar la lista de favoritos '{current_name}'?\nLos canales no se borrarán de la lista original de su proveedor.",
            "Confirmar eliminación",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
            self
        )
        if res == wx.YES:
            self.fav_mgr.delete_list(current_name)
            self.speaker.announce(f"Lista de favoritos '{current_name}' eliminada.", "favorite_remove")
            self._refresh_list_box()

    def _on_export_m3u(self, event) -> None:
        current_name = self._get_current_selected_name()
        if not current_name:
            return
        channels = self.fav_mgr.get_channels_in_list(current_name)
        if not channels:
            wx.MessageBox(f"La lista '{current_name}' no contiene canales para exportar.", "Aviso", wx.OK | wx.ICON_INFORMATION, self)
            return

        wildcard = "Listas M3U (*.m3u;*.m3u8)|*.m3u;*.m3u8|Todos los archivos (*.*)|*.*"
        default_filename = f"{current_name.replace(' ', '_')}.m3u"
        dlg = wx.FileDialog(self, "Exportar lista a M3U", wildcard=wildcard, defaultFile=default_filename, style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT)
        if dlg.ShowModal() == wx.ID_OK:
            path = dlg.GetPath()
            try:
                self.fav_mgr.export_to_m3u(current_name, path)
                self.speaker.announce(f"Lista '{current_name}' exportada correctamente a archivo M3U.", "success")
                wx.MessageBox(f"Lista exportada con éxito:\n{path}", "Exportación Completada", wx.OK | wx.ICON_INFORMATION, self)
            except Exception as e:
                wx.MessageBox(f"Error al exportar: {e}", "Error", wx.OK | wx.ICON_ERROR, self)
        dlg.Destroy()

    def _on_import_m3u(self, event) -> None:
        current_name = self._get_current_selected_name()
        if not current_name:
            return
        wildcard = "Listas M3U (*.m3u;*.m3u8)|*.m3u;*.m3u8|Todos los archivos (*.*)|*.*"
        dlg = wx.FileDialog(self, "Importar canales M3U a favoritos", wildcard=wildcard, style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST)
        if dlg.ShowModal() == wx.ID_OK:
            path = dlg.GetPath()
            try:
                count = self.fav_mgr.import_from_m3u(path, current_name)
                self.speaker.announce(f"Se importaron {count} canales a la lista '{current_name}'.", "success")
                wx.MessageBox(f"Se han importado {count} canales a la lista '{current_name}'.", "Importación Exitosa", wx.OK | wx.ICON_INFORMATION, self)
                self._refresh_list_box(select_name=current_name)
            except Exception as e:
                wx.MessageBox(f"Error al importar archivo M3U: {e}", "Error", wx.OK | wx.ICON_ERROR, self)
        dlg.Destroy()
