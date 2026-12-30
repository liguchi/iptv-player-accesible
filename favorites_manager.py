"""
Gestor de Listas Independientes de Favoritos.
Permite crear múltiples listas con nombres personalizados (ej: Deportes, Noticias, Cine),
agregar/eliminar canales, exportar e importar a formato M3U, y persistencia en JSON.
"""
import os
import json
from typing import Dict, List, Optional, Set
from models import Channel
from config import FAVORITES_FILE


class FavoritesManager:
    """Gestiona múltiples listas de canales favoritos persistidas en disco."""

    def __init__(self, storage_path: str = FAVORITES_FILE):
        self.storage_path = storage_path
        # Estructura interna: { list_name: { channel_id: Channel.to_dict() } }
        self._lists: Dict[str, Dict[str, dict]] = {}
        self.load()

    def load(self) -> None:
        """Carga las listas de favoritos desde el archivo JSON."""
        if os.path.exists(self.storage_path) and os.path.getsize(self.storage_path) > 0:
            try:
                with open(self.storage_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, dict):
                        self._lists = data
            except Exception as e:
                print(f"Error cargando favoritos: {e}")
                self._lists = {}

        # Asegurar al menos una lista por defecto
        if not self._lists:
            self._lists["Favoritos Generales"] = {}
            self.save()

    def save(self) -> None:
        """Guarda las listas en el archivo JSON."""
        try:
            with open(self.storage_path, "w", encoding="utf-8") as f:
                json.dump(self._lists, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Error guardando favoritos: {e}")

    def get_list_names(self) -> List[str]:
        """Devuelve la lista ordenada de nombres de listas de favoritos."""
        return sorted(list(self._lists.keys()), key=lambda s: s.lower())

    def create_list(self, list_name: str) -> bool:
        """Crea una nueva lista independiente de favoritos."""
        name = list_name.strip()
        if not name:
            return False
        if name in self._lists:
            return False
        self._lists[name] = {}
        self.save()
        return True

    def rename_list(self, old_name: str, new_name: str) -> bool:
        """Renombra una lista de favoritos existente."""
        new_name = new_name.strip()
        if not new_name or old_name not in self._lists or new_name in self._lists:
            return False
        self._lists[new_name] = self._lists.pop(old_name)
        self.save()
        return True

    def delete_list(self, list_name: str) -> bool:
        """Elimina una lista de favoritos."""
        if list_name in self._lists:
            del self._lists[list_name]
            if not self._lists:
                self._lists["Favoritos Generales"] = {}
            self.save()
            return True
        return False

    def add_channel(self, list_name: str, channel: Channel) -> bool:
        """Agrega un canal a una lista específica."""
        if list_name not in self._lists:
            self._lists[list_name] = {}
        self._lists[list_name][channel.id] = channel.to_dict()
        self.save()
        return True

    def remove_channel(self, list_name: str, channel_id: str) -> bool:
        """Elimina un canal de una lista específica."""
        if list_name in self._lists and channel_id in self._lists[list_name]:
            del self._lists[list_name][channel_id]
            self.save()
            return True
        return False

    def toggle_channel(self, list_name: str, channel: Channel) -> bool:
        """Alterna el estado favorito de un canal en una lista. Devuelve True si quedó agregado."""
        if self.is_in_list(list_name, channel.id):
            self.remove_channel(list_name, channel.id)
            return False
        else:
            self.add_channel(list_name, channel)
            return True

    def is_in_list(self, list_name: str, channel_id: str) -> bool:
        """Comprueba si un canal está en una lista específica."""
        return list_name in self._lists and channel_id in self._lists[list_name]

    def is_favorite_anywhere(self, channel_id: str) -> bool:
        """Comprueba si un canal está en cualquiera de las listas de favoritos."""
        for channels_dict in self._lists.values():
            if channel_id in channels_dict:
                return True
        return False

    def get_lists_containing_channel(self, channel_id: str) -> List[str]:
        """Devuelve los nombres de las listas que contienen el canal."""
        names = []
        for name, channels_dict in self._lists.items():
            if channel_id in channels_dict:
                names.append(name)
        return sorted(names)

    def get_channels_in_list(self, list_name: str) -> List[Channel]:
        """Devuelve los objetos Channel de una lista específica."""
        channels_dict = self._lists.get(list_name, {})
        return [Channel.from_dict(d) for d in channels_dict.values()]

    def get_all_favorite_channels(self) -> List[Channel]:
        """Devuelve una lista consolidada sin duplicados de todos los favoritos."""
        seen = {}
        for channels_dict in self._lists.values():
            for ch_id, ch_dict in channels_dict.items():
                if ch_id not in seen:
                    seen[ch_id] = Channel.from_dict(ch_dict)
        return list(seen.values())

    def export_to_m3u(self, list_name: str, file_path: str) -> None:
        """Exporta una lista de favoritos a un archivo estándar M3U."""
        channels = self.get_channels_in_list(list_name)
        with open(file_path, "w", encoding="utf-8") as f:
            f.write("#EXTM3U\n")
            for ch in channels:
                tvg_id = f' tvg-id="{ch.tvg_id}"' if ch.tvg_id else ''
                tvg_name = f' tvg-name="{ch.tvg_name}"' if ch.tvg_name else ''
                tvg_logo = f' tvg-logo="{ch.tvg_logo}"' if ch.tvg_logo else ''
                group = f' group-title="{ch.category}"' if ch.category else ''
                f.write(f'#EXTINF:-1{tvg_id}{tvg_name}{tvg_logo}{group},{ch.name}\n')
                if ch.http_user_agent:
                    f.write(f'#EXTVLCOPT:http-user-agent={ch.http_user_agent}\n')
                if ch.http_referrer:
                    f.write(f'#EXTVLCOPT:http-referrer={ch.http_referrer}\n')
                f.write(f'{ch.url}\n')

    def import_from_m3u(self, file_path: str, list_name: str) -> int:
        """Importa canales desde un archivo M3U y los añade a la lista de favoritos indicada."""
        from m3u_parser import load_m3u_from_file
        playlist = load_m3u_from_file(file_path)
        if list_name not in self._lists:
            self.create_list(list_name)
        count = 0
        for ch in playlist.channels:
            self.add_channel(list_name, ch)
            count += 1
        return count
