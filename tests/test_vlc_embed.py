import os
import sys
import tempfile
import shutil

vlc_orig = r"C:\Program Files\VideoLAN\VLC"
tmp_dir = os.path.join(tempfile.gettempdir(), "vlc_isolated_test")
os.makedirs(tmp_dir, exist_ok=True)

try:
    shutil.copy2(os.path.join(vlc_orig, "libvlc.dll"), tmp_dir)
    shutil.copy2(os.path.join(vlc_orig, "libvlccore.dll"), tmp_dir)
    plugins_target = os.path.join(tmp_dir, "plugins")
    if not os.path.exists(plugins_target):
        try:
            os.symlink(os.path.join(vlc_orig, "plugins"), plugins_target, target_is_directory=True)
        except Exception:
            pass

    os.environ["VLC_PLUGIN_PATH"] = plugins_target
    os.environ["PYTHON_VLC_LIB_PATH"] = os.path.join(tmp_dir, "libvlc.dll")
    if hasattr(os, "add_dll_directory"):
        os.add_dll_directory(tmp_dir)

    import vlc
    inst = vlc.Instance("--no-xlib", "--quiet")
    p = inst.media_player_new()
    media = inst.media_new("https://test-streams.mux.dev/x36xhzz/x36xhzz.m3u8")
    p.set_media(media)
    print("SUCCESS: Isolated VLC initialized and loaded media successfully!")
finally:
    if os.path.exists(tmp_dir):
        shutil.rmtree(tmp_dir, ignore_errors=True)
