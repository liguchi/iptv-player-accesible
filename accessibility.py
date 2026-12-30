"""
Módulo de accesibilidad para lectores de pantalla (NVDA, JAWS, Narrador de Windows).
Proporciona anuncios de estado, señales sonoras y gestión de accesibilidad MSAA/UIA.
"""
import sys
import os
import winsound
import ctypes
from typing import Optional

# Definiciones de eventos de accesibilidad Win32 (MSAA)
EVENT_SYSTEM_ALERT = 0x0002
WINEVENT_OUTOFCONTEXT = 0x0000


class AccessibleSpeaker:
    """Emite anuncios y notificaciones para usuarios de lectores de pantalla."""

    def __init__(self, main_frame=None):
        self.main_frame = main_frame
        self._nvda_client = None
        self._init_nvda()

    def _init_nvda(self) -> None:
        """Intenta localizar la librería cliente de NVDA si está disponible."""
        exe_dir = os.path.dirname(os.path.abspath(sys.executable))
        meipass = getattr(sys, "_MEIPASS", "")
        possible_paths = [
            os.path.join(meipass, "nvdaControllerClient64.dll"),
            os.path.join(exe_dir, "nvdaControllerClient64.dll"),
            r"C:\Program Files\TAccess-portable\_internal\bin\nvdaControllerClient64.dll",
            r"C:\Program Files\VisorUniversal\lib\accessible_output2\lib\nvdaControllerClient64.dll",
            "nvdaControllerClient64.dll"
        ]
        for p in possible_paths:
            if os.path.exists(p):
                try:
                    client = ctypes.cdll.LoadLibrary(p)
                    client.nvdaController_testIfRunning.restype = ctypes.c_long
                    client.nvdaController_speakText.argtypes = [ctypes.c_wchar_p]
                    client.nvdaController_speakText.restype = ctypes.c_long
                    if client.nvdaController_testIfRunning() == 0:
                        self._nvda_client = client
                        break
                except Exception:
                    pass

    def announce(self, message: str, sound_cue: Optional[str] = None) -> None:
        """
        Emite un anuncio textual y/o sonoro accesible.
        Actualiza la barra de estado y notifica al lector de pantalla.
        """
        if not message:
            return

        # 1. Habla directa mediante NVDA si está disponible y conectado por RPC
        spoken = False
        if self._nvda_client:
            try:
                res = self._nvda_client.nvdaController_speakText(message)
                if res == 0:
                    spoken = True
            except Exception:
                pass

        # 2. Actualizar la barra de estado del marco principal de wx
        if self.main_frame and hasattr(self.main_frame, "set_status"):
            self.main_frame.set_status(message)

        # 3. Señal sonora accesible opcional (winsound)
        if sound_cue == "favorite_add":
            try:
                winsound.Beep(880, 75)
                winsound.Beep(1174, 100)
            except Exception:
                pass
        elif sound_cue == "favorite_remove":
            try:
                winsound.Beep(880, 75)
                winsound.Beep(659, 100)
            except Exception:
                pass
        elif sound_cue == "error":
            try:
                winsound.MessageBeep(winsound.MB_ICONHAND)
            except Exception:
                pass
        elif sound_cue == "success":
            try:
                winsound.MessageBeep(winsound.MB_OK)
            except Exception:
                pass


_GLOBAL_SPEAKER = None

def get_speaker(main_frame=None) -> AccessibleSpeaker:
    global _GLOBAL_SPEAKER
    if _GLOBAL_SPEAKER is None:
        _GLOBAL_SPEAKER = AccessibleSpeaker(main_frame)
    elif main_frame and _GLOBAL_SPEAKER.main_frame is None:
        _GLOBAL_SPEAKER.main_frame = main_frame
    return _GLOBAL_SPEAKER
