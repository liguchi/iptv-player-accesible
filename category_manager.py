"""
Gestor de Categorías y Categorización Personalizada.
Permite organizar canales por sus categorías originales (group-title) o personalizadas por el usuario.
"""
import os
import json
from typing import Dict, List, Set, Optional, Tuple
from models import Channel
from config import CATEGORIES_FILE


class CategoryManager:
    """Gestiona la asignación y filtrado de categorías de canales."""

    def __init__(self, storage_path: str = CATEGORIES_FILE):
        self.storage_path = storage_path
        # Estructura:
        # {
        #    "custom_categories": ["Mis Favoritos", "Canales 4K", ...],
        #    "channel_overrides": { channel_id_or_url: "Nombre de Categoría" }
        # }
        self._data = {
            "custom_categories": [],
            "channel_overrides": {}
        }
        self.load()

    def load(self) -> None:
        """Carga las categorías personalizadas desde el archivo de configuración."""
        if os.path.exists(self.storage_path) and os.path.getsize(self.storage_path) > 0:
            try:
                with open(self.storage_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, dict):
                        self._data["custom_categories"] = data.get("custom_categories", [])
                        self._data["channel_overrides"] = data.get("channel_overrides", {})
            except Exception as e:
                print(f"Error cargando categorías personalizadas: {e}")

    def save(self) -> None:
        """Persiste las asignaciones de categorías personalizadas."""
        try:
            with open(self.storage_path, "w", encoding="utf-8") as f:
                json.dump(self._data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Error guardando categorías personalizadas: {e}")

    def get_custom_categories(self) -> List[str]:
        """Obtiene la lista de categorías creadas por el usuario."""
        return sorted(self._data.get("custom_categories", []), key=lambda s: s.lower())

    def add_custom_category(self, category_name: str) -> bool:
        """Agrega una nueva categoría personalizada."""
        name = category_name.strip()
        if not name:
            return False
        cats = self._data.setdefault("custom_categories", [])
        if name not in cats:
            cats.append(name)
            self.save()
            return True
        return False

    def remove_custom_category(self, category_name: str) -> bool:
        """Elimina una categoría personalizada y resetea los canales asignados a ella."""
        cats = self._data.setdefault("custom_categories", [])
        if category_name in cats:
            cats.remove(category_name)
            # Limpiar asignaciones que apuntaban a esta categoría
            overrides = self._data.setdefault("channel_overrides", {})
            for ch_id, assigned in list(overrides.items()):
                if assigned == category_name:
                    del overrides[ch_id]
            self.save()
            return True
        return False

    def assign_category_to_channel(self, channel: Channel, category_name: str) -> None:
        """Asigna una categoría personalizada a un canal específico."""
        channel.custom_group = category_name.strip()
        overrides = self._data.setdefault("channel_overrides", {})
        overrides[channel.id] = channel.custom_group
        self.save()

    def reset_channel_category(self, channel: Channel) -> None:
        """Restaura la categoría original del canal provista por la lista M3U."""
        channel.custom_group = None
        overrides = self._data.setdefault("channel_overrides", {})
        if channel.id in overrides:
            del overrides[channel.id]
            self.save()

    def apply_overrides(self, channels: List[Channel]) -> None:
        """Aplica las categorías personalizadas guardadas a una lista de canales recién cargada."""
        overrides = self._data.get("channel_overrides", {})
        for ch in channels:
            if ch.id in overrides:
                ch.custom_group = overrides[ch.id]

    def build_category_summary(self, channels: List[Channel]) -> List[Tuple[str, int]]:
        """
        Calcula la lista de categorías presentes en los canales y la cantidad de canales por categoría.
        Devuelve una lista de tuplas (nombre_categoria, conteo) ordenadas alfabéticamente.
        """
        counts: Dict[str, int] = {}
        for ch in channels:
            cat = ch.category
            counts[cat] = counts.get(cat, 0) + 1

        sorted_cats = sorted(counts.items(), key=lambda item: item[0].lower())
        return sorted_cats
