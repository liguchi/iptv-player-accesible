"""
Diálogo accesible de ayuda y atajos de teclado.
Optimizado para lectores de pantalla con navegación línea por línea.
"""
import wx

SHORTCUTS_GUIDE = """============================================================
GUÍA DE ATAJOS DE TECLADO Y ACCESIBILIDAD - IPTV PLAYER
============================================================

1. CONTROL DE REPRODUCCIÓN
------------------------------------------------------------
• Enter o Barra Espaciadora: Reproducir canal seleccionado o alternar Pausa / Reanudar.
• S: Detener reproducción de la transmisión.
• Alt + Flecha Izquierda: Ir al canal anterior en la lista.
• Alt + Flecha Derecha: Ir al canal siguiente en la lista.
• Ctrl + Flecha Arriba: Subir volumen (+5%).
• Ctrl + Flecha Abajo: Bajar volumen (-5%).
• M: Silenciar o restaurar el audio.
• F11: Alternar modo de pantalla completa de video (Escape para salir).
• F2: Anunciar información detallada del canal actual.
• Ctrl + Shift + A: Seleccionar pista de audio del canal actual.

2. NAVEGACIÓN Y FOCO RÁPIDO
------------------------------------------------------------
• Ctrl + F (o Alt + B): Enfocar directamente la casilla de Búsqueda rápida de canales.
• Ctrl + L (o Alt + C): Enfocar el selector de Categorías y Listas de Favoritos.
• Ctrl + K: Enfocar directamente la Lista de canales.
• Flechas Arriba / Abajo: Desplazarse por los canales en la lista.
• Inicio / Fin (Home / End): Ir al primer o último canal de la lista.
• RePág / AvPág (Page Up / Page Down): Desplazarse por bloques de canales.
• Tecla Aplicaciones (o Shift + F10): Abrir el menú contextual del canal seleccionado.

3. GESTIÓN DE FAVORITOS Y CATEGORÍAS
------------------------------------------------------------
• Ctrl + D: Alternar favorito (añade o quita el canal seleccionado de la lista activa).
• Ctrl + M: Abrir el Administrador de listas de favoritos independientes.
• Ctrl + N: Crear una nueva lista de favoritos independiente.
• Ctrl + E: Exportar la lista de favoritos seleccionada a un archivo M3U.
• Ctrl + I: Importar un archivo M3U a una lista de favoritos.
• Alt + Enter: Abrir ventana de propiedades del canal (categoría personalizada y listas).

4. ARCHIVO Y LISTAS M3U
------------------------------------------------------------
• Ctrl + O: Abrir archivo de lista M3U local desde el disco.
• Ctrl + U: Abrir lista M3U remota desde una dirección URL.
• F5: Recargar la lista actual.
• Ctrl + , (coma): Abrir Preferencias de la aplicación.
• Alt + F4: Salir de la aplicación.
• F1: Mostrar esta ventana de ayuda y atajos de teclado.

============================================================
NOTA DE ACCESIBILIDAD PARA NVDA / JAWS / NARRADOR:
La lista de canales utiliza un control nativo virtual, lo que garantiza
que incluso con listas de 50.000 canales no haya retrasos ni congelamientos.
La barra de estado informa constantemente sobre la reproducción activa,
número de canales filtrados y nivel de volumen.
============================================================
"""


class ShortcutsDialog(wx.Dialog):
    """Ventana accesible que detalla los atajos de teclado disponibles."""

    def __init__(self, parent):
        super().__init__(
            parent,
            title="Atajos de Teclado y Ayuda de Accesibilidad (F1)",
            size=(560, 480),
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        self._init_ui()
        self.CenterOnParent()

    def _init_ui(self) -> None:
        sizer = wx.BoxSizer(wx.VERTICAL)

        # Usar un TextCtrl de sólo lectura con scroll vertical para lectura cómoda en lectores de pantalla
        self.txt_guide = wx.TextCtrl(
            self,
            value=SHORTCUTS_GUIDE,
            style=wx.TE_MULTILINE | wx.TE_READONLY | wx.BORDER_SUNKEN
        )
        self.txt_guide.SetName("Guía de atajos de teclado")
        self.txt_guide.SetHelpText("Use las flechas arriba y abajo para leer la descripción de cada atajo de teclado.")
        sizer.Add(self.txt_guide, 1, wx.EXPAND | wx.ALL, 10)

        # Botón Cerrar
        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        btn_sizer.AddStretchSpacer()
        btn_close = wx.Button(self, wx.ID_CANCEL, label="&Cerrar")
        btn_close.SetName("Cerrar ventana de atajos")
        btn_sizer.Add(btn_close, 0, wx.ALL, 8)
        sizer.Add(btn_sizer, 0, wx.EXPAND)

        self.SetSizer(sizer)
        self.txt_guide.SetFocus()
