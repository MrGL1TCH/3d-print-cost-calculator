"""Escritura segura y respaldos de archivos."""

from __future__ import annotations

import os
import shutil
import tempfile
from datetime import datetime
from pathlib import Path


def escribir_atomico(ruta: Path, contenido: str, encoding: str = "utf-8") -> None:
    """Escribe en un temporal y lo intercambia, para no dejar nunca un archivo a medias."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporal = tempfile.mkstemp(dir=ruta.parent, prefix=f".{ruta.name}.", suffix=".tmp")
    try:
        with os.fdopen(descriptor, "w", encoding=encoding, newline="") as archivo:
            archivo.write(contenido)
            archivo.flush()
            os.fsync(archivo.fileno())
        os.replace(temporal, ruta)
    except BaseException:
        Path(temporal).unlink(missing_ok=True)
        raise


def respaldar(ruta: Path, carpeta: Path, motivo: str) -> Path:
    """Copia un archivo a la carpeta de respaldos con fecha y motivo."""
    carpeta.mkdir(parents=True, exist_ok=True)
    marca = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    return Path(shutil.copy2(ruta, carpeta / f"{ruta.stem}_{motivo}_{marca}{ruta.suffix}"))


def importar_datos_v1(origen: Path, destino: Path, nombres: list[str]) -> list[str]:
    """Copia los datos de la versión 1 si están junto al programa y aún no hay datos nuevos.

    Returns:
        Los nombres de los archivos copiados. Los originales no se modifican.
    """
    copiados = []
    for nombre in nombres:
        if (origen / nombre).is_file() and not (destino / nombre).exists():
            destino.mkdir(parents=True, exist_ok=True)
            shutil.copy2(origen / nombre, destino / nombre)
            copiados.append(nombre)
    return copiados
