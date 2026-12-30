"""
Modelos de datos para canales, listas y favoritos de IPTV.
"""
import hashlib
from typing import Dict, List, Optional, Any


class Channel:
    """Representa un canal individual de una lista IPTV."""

    def __init__(
        self,
        name: str,
        url: str,
        group_title: str = "Sin Categoría",
        custom_group: Optional[str] = None,
        tvg_id: str = "",
        tvg_name: str = "",
        tvg_logo: str = "",
        http_user_agent: str = "",
        http_referrer: str = "",
        raw_attributes: Optional[Dict[str, str]] = None,
        channel_id: Optional[str] = None
    ):
        self.name = (name or "Canal sin nombre").strip()
        self.url = (url or "").strip()
        self.group_title = (group_title or "Sin Categoría").strip()
        self.custom_group = custom_group.strip() if custom_group else None
        self.tvg_id = (tvg_id or "").strip()
        self.tvg_name = (tvg_name or "").strip()
        self.tvg_logo = (tvg_logo or "").strip()
        self.http_user_agent = (http_user_agent or "").strip()
        self.http_referrer = (http_referrer or "").strip()
        self.raw_attributes = raw_attributes or {}

        # Identificador único basado en URL y nombre
        if channel_id:
            self.id = channel_id
        else:
            seed = f"{self.url}|{self.name}"
            self.id = hashlib.sha1(seed.encode("utf-8", errors="ignore")).hexdigest()

    @property
    def category(self) -> str:
        """Devuelve la categoría efectiva: la personalizada si existe, o la de la lista."""
        if self.custom_group:
            return self.custom_group
        return self.group_title if self.group_title else "Sin Categoría"

    def to_dict(self) -> Dict[str, Any]:
        """Serializa el canal para guardarlo en favoritos o caché."""
        return {
            "id": self.id,
            "name": self.name,
            "url": self.url,
            "group_title": self.group_title,
            "custom_group": self.custom_group,
            "tvg_id": self.tvg_id,
            "tvg_name": self.tvg_name,
            "tvg_logo": self.tvg_logo,
            "http_user_agent": self.http_user_agent,
            "http_referrer": self.http_referrer,
            "raw_attributes": self.raw_attributes
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Channel":
        """Instancia un canal desde un diccionario serializado."""
        return cls(
            name=data.get("name", ""),
            url=data.get("url", ""),
            group_title=data.get("group_title", "Sin Categoría"),
            custom_group=data.get("custom_group"),
            tvg_id=data.get("tvg_id", ""),
            tvg_name=data.get("tvg_name", ""),
            tvg_logo=data.get("tvg_logo", ""),
            http_user_agent=data.get("http_user_agent", ""),
            http_referrer=data.get("http_referrer", ""),
            raw_attributes=data.get("raw_attributes", {}),
            channel_id=data.get("id")
        )

    def __repr__(self) -> str:
        return f"<Channel {self.name} [{self.category}]>"


class Playlist:
    """Representa una lista de reproducción IPTV cargada en memoria."""

    def __init__(self, name: str = "", source: str = ""):
        self.name = name
        self.source = source
        self.channels: List[Channel] = []
        self._categories: List[str] = []

    def set_channels(self, channels: List[Channel]) -> None:
        self.channels = channels
        self.rebuild_categories()

    def rebuild_categories(self) -> None:
        """Reconstruye el conjunto de categorías únicas disponibles."""
        cats = set()
        for ch in self.channels:
            cats.add(ch.category)
        self._categories = sorted(list(cats), key=lambda s: s.lower())

    @property
    def categories(self) -> List[str]:
        return self._categories
