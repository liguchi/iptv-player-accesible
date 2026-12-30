"""
Parser de listas M3U y M3U8 para canales IPTV.
Soporta atributos tvg, group-title, opciones VLC, codificaciones múltiples y descarga remota.
"""
import re
import os
import requests
from typing import List, Generator, Tuple, Optional, Callable
from models import Channel, Playlist

# Expresión regular para extraer atributos clave="valor" o clave='valor' de #EXTINF
ATTR_RE = re.compile(r'([a-zA-Z0-9_\-]+)=(?:"([^"]*)"|\'([^\']*)\'|([^\s,]+))')


def parse_m3u_lines(lines: Generator[str, None, None] or List[str], progress_callback: Optional[Callable[[int], None]] = None) -> List[Channel]:
    """
    Parsea una secuencia de líneas M3U produciendo una lista de objetos Channel.
    """
    channels: List[Channel] = []
    current_name = ""
    current_group = "Sin Categoría"
    current_tvg_id = ""
    current_tvg_name = ""
    current_tvg_logo = ""
    current_ua = ""
    current_ref = ""
    current_attrs = {}

    in_extinf = False
    count = 0

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue

        if line.startswith("#EXTINF:"):
            in_extinf = True
            # Reiniciar variables de canal
            current_attrs = {}
            current_group = "Sin Categoría"
            current_tvg_id = ""
            current_tvg_name = ""
            current_tvg_logo = ""
            current_ua = ""
            current_ref = ""

            # Extraer atributos antes de la coma final
            # El formato típico es: #EXTINF:-1 tvg-id="id" group-title="Grupo",Nombre del Canal
            comma_idx = line.rfind(",")
            if comma_idx != -1:
                info_part = line[8:comma_idx]
                current_name = line[comma_idx + 1:].strip()
            else:
                info_part = line[8:]
                current_name = "Canal Desconocido"

            # Parsear atributos
            for match in ATTR_RE.finditer(info_part):
                key = match.group(1).lower()
                val = match.group(2) or match.group(3) or match.group(4) or ""
                current_attrs[key] = val

            current_group = current_attrs.get("group-title", "Sin Categoría")
            current_tvg_id = current_attrs.get("tvg-id", "")
            current_tvg_name = current_attrs.get("tvg-name", "")
            current_tvg_logo = current_attrs.get("tvg-logo", "")

        elif line.startswith("#EXTGRP:"):
            # Directiva alternativa de grupo
            grp = line[8:].strip()
            if grp:
                current_group = grp

        elif line.startswith("#EXTVLCOPT:"):
            opt = line[11:].strip()
            if opt.lower().startswith("http-user-agent="):
                current_ua = opt[16:].strip()
            elif opt.lower().startswith("http-referrer="):
                current_ref = opt[14:].strip()

        elif line.startswith("#"):
            # Otro comentario o directiva ignorada
            continue

        else:
            # Línea de URL de transmisión
            url = line
            if in_extinf or url.startswith("http://") or url.startswith("https://") or url.startswith("rtmp://") or url.startswith("rtsp://") or url.startswith("mms://"):
                name = current_name if current_name else os.path.basename(url)
                channel = Channel(
                    name=name,
                    url=url,
                    group_title=current_group,
                    tvg_id=current_tvg_id,
                    tvg_name=current_tvg_name,
                    tvg_logo=current_tvg_logo,
                    http_user_agent=current_ua,
                    http_referrer=current_ref,
                    raw_attributes=current_attrs
                )
                channels.append(channel)
                count += 1
                if progress_callback and count % 500 == 0:
                    progress_callback(count)

                # Resetear estado
                in_extinf = False
                current_name = ""

    if progress_callback:
        progress_callback(count)

    return channels


def load_m3u_from_file(file_path: str, progress_callback: Optional[Callable[[int], None]] = None) -> Playlist:
    """
    Carga y parsea una lista M3U local con detección de codificación segura.
    """
    encodings_to_try = ["utf-8-sig", "utf-8", "cp1252", "latin-1"]
    lines = None

    for enc in encodings_to_try:
        try:
            with open(file_path, "r", encoding=enc) as f:
                lines = f.readlines()
            break
        except UnicodeDecodeError:
            continue
        except Exception as e:
            raise RuntimeError(f"Error al abrir archivo {file_path}: {e}")

    if lines is None:
        raise ValueError(f"No fue posible leer el archivo {file_path} con las codificaciones soportadas.")

    channels = parse_m3u_lines(lines, progress_callback=progress_callback)
    playlist = Playlist(name=os.path.basename(file_path), source=file_path)
    playlist.set_channels(channels)
    return playlist


def load_m3u_from_url(
    url: str,
    user_agent: Optional[str] = None,
    timeout: int = 25,
    progress_callback: Optional[Callable[[int], None]] = None
) -> Playlist:
    """
    Descarga y parsea una lista M3U remota mediante HTTP/HTTPS.
    """
    headers = {
        "User-Agent": user_agent or "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 / VLC/3.0.20",
        "Accept": "*/*"
    }

    response = requests.get(url, headers=headers, timeout=timeout, stream=True)
    response.raise_for_status()

    # Usar el encoding detectado por requests o fallback a utf-8
    response.encoding = response.apparent_encoding or "utf-8"

    lines_gen = (line for line in response.iter_lines(decode_unicode=True))
    channels = parse_m3u_lines(lines_gen, progress_callback=progress_callback)

    name = url.split("?")[0].rstrip("/").split("/")[-1] or "Lista IPTV Remota"
    playlist = Playlist(name=name, source=url)
    playlist.set_channels(channels)
    return playlist
