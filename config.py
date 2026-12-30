"""
Configuración global de la aplicación IPTV Player Accesible.
"""
import os
import sys
import json

APP_NAME = "IPTV Player Accesible"
APP_VERSION = "1.0.0"

# Directorio de datos de usuario (%APPDATA%/IPTVPlayerAccesible en Windows)
if sys.platform == "win32":
    APP_DATA_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "IPTVPlayerAccesible")
else:
    APP_DATA_DIR = os.path.join(os.path.expanduser("~"), ".iptv_player_accesible")

os.makedirs(APP_DATA_DIR, exist_ok=True)

CONFIG_FILE = os.path.join(APP_DATA_DIR, "config.json")
FAVORITES_FILE = os.path.join(APP_DATA_DIR, "favorites.json")
CATEGORIES_FILE = os.path.join(APP_DATA_DIR, "custom_categories.json")
CACHE_PLAYLIST_FILE = os.path.join(APP_DATA_DIR, "last_playlist_cache.json")

# Valores de configuración predeterminados
DEFAULT_CONFIG = {
    "volume": 80,
    "muted": False,
    "network_caching_ms": 1500,
    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 / VLC/3.0.20",
    "screen_reader_announcements": True,
    "auto_reconnect": True,
    "max_reconnect_attempts": 3,
    "load_last_playlist_on_start": True,
    "recent_playlists": [],
    "max_recent": 10,
    "last_category": "Todas las categorías",
    "last_favorite_list": "Favoritos Generales",
    "aspect_ratio": "default",
    "auto_play_on_select": False
}


def load_config() -> dict:
    """Carga la configuración desde el archivo JSON o crea los valores por defecto."""
    config = DEFAULT_CONFIG.copy()
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                config.update(loaded)
        except Exception as e:
            print(f"Error cargando configuración: {e}")
    return config


def save_config(config: dict) -> None:
    """Guarda la configuración actual en el archivo JSON."""
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=4, ensure_ascii=False)
    except Exception as e:
        print(f"Error guardando configuración: {e}")


def add_recent_playlist(source_path_or_url: str) -> None:
    """Agrega una lista reciente manteniendo el límite configurado."""
    cfg = load_config()
    recent = cfg.get("recent_playlists", [])
    if source_path_or_url in recent:
        recent.remove(source_path_or_url)
    recent.insert(0, source_path_or_url)
    cfg["recent_playlists"] = recent[:cfg.get("max_recent", 10)]
    save_config(cfg)
