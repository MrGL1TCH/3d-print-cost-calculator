"""Exportación de cotizaciones a PDF, PNG y CSV."""

from __future__ import annotations

from pathlib import Path

from data.exportadores.contenido import Documento


def exportar(documento: Documento, ruta: Path) -> Path:
    """Exporta según la extensión de la ruta (.pdf, .png o .csv).

    Las bibliotecas se importan aquí para que la app abra más rápido.
    """
    formato = ruta.suffix.lower()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    if formato == ".pdf":
        from data.exportadores.pdf import exportar_pdf as funcion
    elif formato == ".png":
        from data.exportadores.png import exportar_png as funcion
    elif formato == ".csv":
        from data.exportadores.hoja import exportar_csv as funcion
    else:
        raise ValueError(f"Formato no admitido: {formato or 'sin extensión'}")
    funcion(documento, ruta)
    return ruta
