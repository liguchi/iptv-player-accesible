"""
Motor de reproducción basado en LibVLC para IPTV.
Maneja carga de librerías en Windows, integración con ventana wxPython,
control de volumen, estados de reproducción, pistas de audio y caché de red.
"""
import os
import sys
from typing import Callable, Optional, List, Tuple
from models import Channel

# Configuración de DLL de VLC en Windows antes de importar vlc
_VLC_INITIALIZED = False
_VLC_LOAD_ERROR = None

def _setup_vlc_dll_paths():
    global _VLC_INITIALIZED, _VLC_LOAD_ERROR
    if _VLC_INITIALIZED:
        return
    if sys.platform == "win32":
        candidate_paths = []

        # 1. Directorio empaquetado de PyInstaller (_MEIPASS)
        if hasattr(sys, "_MEIPASS"):
            candidate_paths.append(os.path.join(sys._MEIPASS, "vlc"))
            candidate_paths.append(sys._MEIPASS)

        # 2. Carpeta local junto al ejecutable .exe
        exe_dir = os.path.dirname(os.path.abspath(sys.executable))
        candidate_paths.append(os.path.join(exe_dir, "vlc"))
        candidate_paths.append(exe_dir)

        # 3. Consulta de ruta en el Registro de Windows (VideoLAN)
        try:
            import winreg
            for root in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
                for subkey in (r"SOFTWARE\VideoLAN\VLC", r"SOFTWARE\WOW6432Node\VideoLAN\VLC"):
                    try:
                        with winreg.OpenKey(root, subkey) as k:
                            val, _ = winreg.QueryValueEx(k, "InstallDir")
                            if val and val not in candidate_paths:
                                candidate_paths.append(val)
                    except Exception:
                        pass
        except Exception:
            pass

        # 4. Rutas estándar en Program Files
        candidate_paths.extend([
            r"C:\Program Files\VideoLAN\VLC",
            r"C:\Program Files (x86)\VideoLAN\VLC",
            os.environ.get("VLC_PLUGIN_PATH", "")
        ])

        found = False
        for path in candidate_paths:
            if path and os.path.isdir(path) and os.path.exists(os.path.join(path, "libvlc.dll")):
                try:
                    if hasattr(os, "add_dll_directory"):
                        os.add_dll_directory(path)
                    os.environ["PATH"] = path + os.pathsep + os.environ.get("PATH", "")
                    os.environ["PYTHON_VLC_LIB_PATH"] = os.path.join(path, "libvlc.dll")
                    plugins_dir = os.path.join(path, "plugins")
                    if os.path.isdir(plugins_dir):
                        os.environ["VLC_PLUGIN_PATH"] = plugins_dir
                        os.environ["PYTHON_VLC_MODULE_PATH"] = plugins_dir
                    found = True
                    break
                except Exception as ex:
                    print(f"Aviso al agregar ruta DLL de VLC: {ex}")

    _VLC_INITIALIZED = True

_setup_vlc_dll_paths()

try:
    import vlc
except Exception as e:
    vlc = None
    _VLC_LOAD_ERROR = str(e)


class PlayerEngine:
    """Encapsula el reproductor multimedia LibVLC."""

    def __init__(self, hwnd: Optional[int] = None, network_caching_ms: int = 1500, default_ua: str = ""):
        self.hwnd = hwnd
        self.network_caching_ms = network_caching_ms
        self.default_ua = default_ua or "Mozilla/5.0 (Windows NT 10.0; Win64; x64) / VLC/3.0.20"

        self.current_channel: Optional[Channel] = None
        self.instance = None
        self.player = None
        self.is_muted = False
        self._volume = 80

        # Callbacks
        self.on_state_change: Optional[Callable[[str], None]] = None
        self.on_error: Optional[Callable[[str], None]] = None
        self.on_track_info: Optional[Callable[[], None]] = None

        self._init_player()

    def _init_player(self) -> None:
        if vlc is None:
            print(f"Error: VLC no está disponible en este sistema: {_VLC_LOAD_ERROR}")
            return

        # Parámetros optimizados para streams IPTV
        vlc_args = [
            "--no-xlib",
            "--quiet",
            f"--network-caching={self.network_caching_ms}",
            f"--live-caching={self.network_caching_ms}",
            "--audio-resampler=soxr"
        ]

        try:
            self.instance = vlc.Instance(*vlc_args)
            self.player = self.instance.media_player_new()
            if self.hwnd:
                self.set_window_handle(self.hwnd)
            self.set_volume(self._volume)
            self._attach_events()
        except Exception as e:
            print(f"Error inicializando VLC Instance: {e}")
            if self.on_error:
                self.on_error(f"Error inicializando reproductor VLC: {e}")

    def set_window_handle(self, hwnd: int) -> None:
        """Asigna el identificador de ventana nativa de Windows (HWND) al reproductor."""
        self.hwnd = hwnd
        if self.player:
            if sys.platform == "win32":
                self.player.set_hwnd(hwnd)
            elif sys.platform.startswith("linux"):
                self.player.set_xwindow(hwnd)
            elif sys.platform == "darwin":
                self.player.set_nsobject(hwnd)

    def _attach_events(self) -> None:
        if not self.player:
            return
        events = self.player.event_manager()
        events.event_attach(vlc.EventType.MediaPlayerPlaying, self._on_vlc_playing)
        events.event_attach(vlc.EventType.MediaPlayerBuffering, self._on_vlc_buffering)
        events.event_attach(vlc.EventType.MediaPlayerEncounteredError, self._on_vlc_error)
        events.event_attach(vlc.EventType.MediaPlayerStopped, self._on_vlc_stopped)
        events.event_attach(vlc.EventType.MediaPlayerEndReached, self._on_vlc_ended)

    def _on_vlc_playing(self, event) -> None:
        if self.on_state_change:
            self.on_state_change("playing")

    def _on_vlc_buffering(self, event) -> None:
        try:
            pct = int(event.u.new_cache) if hasattr(event.u, "new_cache") else 0
        except Exception:
            pct = 0
        if self.on_state_change:
            self.on_state_change(f"buffering_{pct}")

    def _on_vlc_error(self, event) -> None:
        if self.on_error:
            name = self.current_channel.name if self.current_channel else "Canal desconocido"
            self.on_error(f"Error al reproducir '{name}'. Es posible que la transmisión esté inactiva o requiera credenciales.")
        if self.on_state_change:
            self.on_state_change("error")

    def _on_vlc_stopped(self, event) -> None:
        if self.on_state_change:
            self.on_state_change("stopped")

    def _on_vlc_ended(self, event) -> None:
        if self.on_state_change:
            self.on_state_change("ended")

    def play_channel(self, channel: Channel) -> bool:
        """Inicia la reproducción de un canal IPTV."""
        if not self.player or not self.instance:
            self._init_player()
            if not self.player:
                if self.on_error:
                    self.on_error("El motor VLC no está disponible. Verifique que VLC esté instalado.")
                return False

        self.current_channel = channel
        try:
            # Crear Media
            media = self.instance.media_new(channel.url)

            # Asignar User-Agent (el del canal o el configurado por defecto)
            ua = channel.http_user_agent or self.default_ua
            if ua:
                media.add_option(f":http-user-agent={ua}")

            # Asignar Referer si existe
            if channel.http_referrer:
                media.add_option(f":http-referrer={channel.http_referrer}")

            # Opciones de caché de red
            media.add_option(f":network-caching={self.network_caching_ms}")
            media.add_option(f":live-caching={self.network_caching_ms}")

            self.player.set_media(media)

            # Re-asignar HWND si es necesario
            if self.hwnd:
                self.set_window_handle(self.hwnd)

            res = self.player.play()
            return res == 0
        except Exception as e:
            if self.on_error:
                self.on_error(f"Error iniciando transmisión: {e}")
            return False

    def pause(self) -> None:
        """Pausa o reanuda la reproducción."""
        if self.player:
            self.player.pause()

    def stop(self) -> None:
        """Detiene completamente la reproducción."""
        if self.player:
            self.player.stop()

    def is_playing(self) -> bool:
        """Comprueba si el reproductor está emitiendo activamente."""
        if self.player:
            return bool(self.player.is_playing())
        return False

    def get_state_str(self) -> str:
        """Devuelve una descripción textual accesible del estado actual."""
        if not self.player:
            return "No disponible"
        state = self.player.get_state()
        if state == vlc.State.Playing:
            return "Reproduciendo"
        elif state == vlc.State.Paused:
            return "En pausa"
        elif state == vlc.State.Buffering:
            return "Cargando transmisión"
        elif state == vlc.State.Stopped:
            return "Detenido"
        elif state == vlc.State.Ended:
            return "Finalizado"
        elif state == vlc.State.Error:
            return "Error de transmisión"
        return "Inactivo"

    def set_volume(self, volume: int) -> None:
        """Establece el nivel de volumen entre 0 y 100."""
        self._volume = max(0, min(100, volume))
        if self.player:
            self.player.audio_set_volume(self._volume)

    def get_volume(self) -> int:
        """Obtiene el nivel de volumen actual."""
        if self.player:
            vol = self.player.audio_get_volume()
            if vol >= 0:
                self._volume = vol
        return self._volume

    def volume_up(self, step: int = 5) -> int:
        """Incrementa el volumen y devuelve el nuevo valor."""
        new_vol = min(100, self.get_volume() + step)
        self.set_volume(new_vol)
        return new_vol

    def volume_down(self, step: int = 5) -> int:
        """Disminuye el volumen y devuelve el nuevo valor."""
        new_vol = max(0, self.get_volume() - step)
        self.set_volume(new_vol)
        return new_vol

    def toggle_mute(self) -> bool:
        """Alterna el silencio de audio. Devuelve True si quedó en silencio."""
        if self.player:
            self.is_muted = not self.player.audio_get_mute()
            self.player.audio_set_mute(self.is_muted)
        else:
            self.is_muted = not self.is_muted
        return self.is_muted

    def get_audio_tracks(self) -> List[Tuple[int, str]]:
        """Obtiene las pistas de audio disponibles del stream actual."""
        if not self.player:
            return []
        try:
            tracks = self.player.audio_get_track_description()
            if tracks:
                # Cada item es (track_id, track_name_bytes)
                return [(t[0], t[1].decode("utf-8", errors="ignore") if isinstance(t[1], bytes) else str(t[1])) for t in tracks]
        except Exception:
            pass
        return []

    def set_audio_track(self, track_id: int) -> None:
        """Selecciona la pista de audio especificada."""
        if self.player:
            self.player.audio_set_track(track_id)

    def get_current_audio_track(self) -> int:
        """Devuelve el ID de la pista de audio actualmente seleccionada."""
        if self.player:
            try:
                return self.player.audio_get_track()
            except Exception:
                pass
        return -1

    def get_media_info_summary(self) -> str:
        """Devuelve un resumen accesible de la reproducción actual."""
        if not self.current_channel:
            return "No hay ningún canal cargado."
        state = self.get_state_str()
        vol = "Silenciado" if self.is_muted else f"{self.get_volume()}%"
        tracks = self.get_audio_tracks()
        curr_track_id = self.get_current_audio_track()
        track_name = "Predeterminada"
        for tid, tname in tracks:
            if tid == curr_track_id:
                track_name = tname
                break
        return (
            f"Canal: {self.current_channel.name}. "
            f"Categoría: {self.current_channel.category}. "
            f"Estado: {state}. "
            f"Volumen: {vol}. "
            f"Pista de audio: {track_name}."
        )

    def set_aspect_ratio(self, ratio_str: str) -> None:
        """Cambia la relación de aspecto (ej: '16:9', '4:3', None para predeterminado)."""
        if self.player:
            val = None if ratio_str in ("default", "", "Predeterminada") else ratio_str
            self.player.video_set_aspect_ratio(val)

    def release(self) -> None:
        """Libera todos los recursos de VLC al cerrar la aplicación."""
        if self.player:
            try:
                self.player.stop()
                self.player.release()
            except Exception:
                pass
            self.player = None
        if self.instance:
            try:
                self.instance.release()
            except Exception:
                pass
            self.instance = None
