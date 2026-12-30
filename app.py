"""
Punto de entrada principal para IPTV Player Accesible.
"""
import sys
import os

# Asegurar que el directorio de la aplicación esté en el path (tanto en script como en congelado .exe)
if getattr(sys, "frozen", False):
    APP_DIR = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(sys.executable)))
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))

if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)

import wx
from ui.main_frame import MainFrame


class IPTVApp(wx.App):
    """Aplicación wxPython para el reproductor IPTV."""

    def OnInit(self) -> bool:
        self.SetAppName("IPTVPlayerAccesible")
        frame = MainFrame()
        self.SetTopWindow(frame)
        frame.Show(True)

        # Si se pasa un archivo o URL por argumentos de línea de comandos, cargarlo automáticamente
        if len(sys.argv) > 1:
            arg_source = sys.argv[1].strip()
            if arg_source:
                wx.CallAfter(frame._load_playlist_source, arg_source)

        return True


def main():
    app = IPTVApp(False)
    app.MainLoop()


if __name__ == "__main__":
    main()
