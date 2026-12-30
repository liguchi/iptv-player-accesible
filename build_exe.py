"""
Script de compilación para generar un ejecutable único 100% autónomo y portable.
Empaqueta wxPython, dependencias y el motor multimedia LibVLC completo (DLLs y plugins)
para que funcione en cualquier PC con Windows sin necesidad de instalar VLC ni Python.
"""
import os
import sys
import subprocess
import shutil

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def get_vlc_dir() -> str:
    """Localiza el directorio de instalación de VLC de 64 bits en la máquina de compilación."""
    candidates = [
        r"C:\Program Files\VideoLAN\VLC",
        r"C:\Program Files (x86)\VideoLAN\VLC",
    ]
    # También verificar registro
    try:
        import winreg
        for root in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
            for subkey in (r"SOFTWARE\VideoLAN\VLC", r"SOFTWARE\WOW6432Node\VideoLAN\VLC"):
                try:
                    with winreg.OpenKey(root, subkey) as k:
                        val, _ = winreg.QueryValueEx(k, "InstallDir")
                        if val and val not in candidates:
                            candidates.insert(0, val)
                except Exception:
                    pass
    except Exception:
        pass

    for c in candidates:
        if os.path.isdir(c) and os.path.exists(os.path.join(c, "libvlc.dll")):
            return c
    return ""


def build():
    print("=" * 65)
    print(" Compilando IPTV Player Accesible - Versión 100% Portátil")
    print(" (Incluye LibVLC para funcionar en cualquier PC sin instalar nada)")
    print("=" * 65)

    app_py = os.path.join(BASE_DIR, "app.py")
    output_name = "IPTVPlayerAccesible"
    dist_dir = os.path.join(BASE_DIR, "dist")
    build_dir = os.path.join(BASE_DIR, "build")

    # Archivos adicionales del proyecto
    sample_m3u = os.path.join(BASE_DIR, "lista_ejemplo.m3u")
    nvda_dll = os.path.join(BASE_DIR, "nvdaControllerClient64.dll")

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",              # Genera un único archivo .exe
        "--windowed",             # Aplicación GUI nativa (sin ventana de consola negra)
        f"--name={output_name}",
        f"--distpath={dist_dir}",
        f"--workpath={build_dir}",
    ]

    # Datos propios de la aplicación
    if os.path.exists(sample_m3u):
        cmd.append(f"--add-data={sample_m3u};.")
    if os.path.exists(nvda_dll):
        cmd.append(f"--add-data={nvda_dll};.")

    # Detectar y empaquetar motor LibVLC completo
    vlc_dir = get_vlc_dir()
    if vlc_dir:
        print(f"[*] Directorio de VLC detectado: {vlc_dir}")
        libvlc_dll = os.path.join(vlc_dir, "libvlc.dll")
        libvlccore_dll = os.path.join(vlc_dir, "libvlccore.dll")
        plugins_dir = os.path.join(vlc_dir, "plugins")

        if os.path.exists(libvlc_dll):
            cmd.append(f"--add-data={libvlc_dll};vlc")
            print("  + libvlc.dll agregado al paquete")
        if os.path.exists(libvlccore_dll):
            cmd.append(f"--add-data={libvlccore_dll};vlc")
            print("  + libvlccore.dll agregado al paquete")
        if os.path.isdir(plugins_dir):
            cmd.append(f"--add-data={plugins_dir};vlc/plugins")
            print("  + Carpeta plugins/ de VLC agregada al paquete")
    else:
        print("[!] Advertencia: No se encontró VLC en el sistema de compilación.")

    # Hidden imports necesarios
    hidden_imports = [
        "wx",
        "vlc",
        "requests",
        "urllib3",
        "charset_normalizer",
        "idna",
        "certifi",
        "winsound",
        "winreg",
        "unicodedata",
        "ctypes",
        "json",
        "threading",
        "hashlib",
        "re"
    ]
    for imp in hidden_imports:
        cmd.append(f"--hidden-import={imp}")

    cmd.append(app_py)

    print("\nIniciando proceso de empaquetado PyInstaller...")
    ret = subprocess.call(cmd, cwd=BASE_DIR)

    if ret == 0:
        exe_path = os.path.join(dist_dir, f"{output_name}.exe")
        print("\n" + "=" * 65)
        print(" ¡COMPILACIÓN EXITOSA!")
        print(" El archivo resultante es 100% independiente y funciona en cualquier PC.")
        print(f" Ubicación:\n {exe_path}")
        if os.path.exists(exe_path):
            size_mb = os.path.getsize(exe_path) / (1024 * 1024)
            print(f" Tamaño del ejecutable único: {size_mb:.2f} MB")
        print("=" * 65)
        return True
    else:
        print(f"\n[!] Error en la compilación (código {ret})")
        return False


if __name__ == "__main__":
    success = build()
    sys.exit(0 if success else 1)
