"""Exportación a CSV."""

from __future__ import annotations

import csv
import io
from pathlib import Path

from data.archivos import escribir_atomico
from data.exportadores.contenido import Documento


def exportar_csv(documento: Documento, ruta: Path) -> None:
    """Escribe la cotización como una tabla de dos columnas."""
    salida = io.StringIO(newline="")
    escritor = csv.writer(salida)
    escritor.writerow(["Concepto", "Valor"])
    escritor.writerows([("Folio", documento.folio), ("Fecha", documento.fecha),
                        ("Modelo", documento.modelo), *documento.detalles])
    if documento.es_interna:
        escritor.writerows([*documento.partidas, ("Costo total", documento.costo_total)])
    escritor.writerow([documento.titulo_precio.capitalize(), documento.precio])
    if documento.nota_precio:
        escritor.writerow(["Detalle del precio", documento.nota_precio])
    if documento.notas:
        escritor.writerow(["Notas", documento.notas])
    escribir_atomico(ruta, salida.getvalue(), encoding="utf-8-sig")
