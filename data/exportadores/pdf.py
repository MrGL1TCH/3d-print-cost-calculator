"""Exportación a PDF con reportlab."""

from __future__ import annotations

import os
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFError, TTFont
from reportlab.pdfgen.canvas import Canvas

from data.exportadores.contenido import Documento

ANCHO, ALTO = A4
MARGEN = 20 * mm
UTIL = ANCHO - 2 * MARGEN
LIMITE_INFERIOR = 25 * mm


def _fuentes() -> tuple[str, str]:
    """Registra Segoe UI para admitir más caracteres; si no existe usa Helvetica."""
    carpeta = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    try:
        pdfmetrics.registerFont(TTFont("Cotizacion", str(carpeta / "segoeui.ttf")))
        pdfmetrics.registerFont(TTFont("Cotizacion-Bold", str(carpeta / "segoeuib.ttf")))
        return "Cotizacion", "Cotizacion-Bold"
    except (TTFError, OSError):
        return "Helvetica", "Helvetica-Bold"


class _Lienzo:
    """Dibuja el documento de arriba abajo y cambia de página cuando hace falta."""

    def __init__(self, documento: Documento, ruta: Path) -> None:
        self.doc = documento
        self.normal, self.negrita = _fuentes()
        self.c = Canvas(str(ruta), pagesize=A4)
        self.c.setTitle(f"{documento.titulo} - {documento.modelo}")
        self.y = ALTO

    def texto(self, x: float, contenido: str, tam: float, color: str = "#000000",
              negrita: bool = False, derecha: bool = False) -> None:
        self.c.setFont(self.negrita if negrita else self.normal, tam)
        self.c.setFillColor(color)
        (self.c.drawRightString if derecha else self.c.drawString)(x, self.y, contenido)

    def asegurar(self, alto: float) -> None:
        if self.y - alto < LIMITE_INFERIOR:
            self.pie()
            self.c.showPage()
            self.y = ALTO - MARGEN

    def encabezado(self) -> None:
        alto = 42 * mm
        acento = "#4ade80" if self.doc.es_interna else "#fbbf24"
        self.c.setFillColor("#1a1a1a")
        self.c.rect(0, ALTO - alto, ANCHO, alto, fill=1, stroke=0)
        self.y = ALTO - 21 * mm
        self.texto(MARGEN, self.doc.titulo, 22 if self.doc.es_interna else 26, acento, True)
        self.y -= 8 * mm
        self.texto(MARGEN, self.doc.subtitulo, 11, "#b5b5b5")
        self.y += 8 * mm
        self.texto(ANCHO - MARGEN, self.doc.folio, 10, "#b5b5b5", derecha=True)
        self.y -= 6 * mm
        self.texto(ANCHO - MARGEN, self.doc.fecha, 10, "#b5b5b5", derecha=True)
        self.y = ALTO - alto - 15 * mm

    def modelo(self) -> None:
        for linea in simpleSplit(self.doc.modelo, self.negrita, 18, UTIL):
            self.texto(MARGEN, linea, 18, negrita=True)
            self.y -= 8 * mm

    def tabla(self, filas: list[tuple[str, str]], total: str = "") -> None:
        paso, relleno = 8 * mm, 5 * mm
        alto = len(filas) * paso + relleno + (paso + 2 * mm if total else 0)
        self.asegurar(alto)
        self.c.setStrokeColor("#dddddd")
        self.c.setLineWidth(1)
        self.c.roundRect(MARGEN, self.y - alto, UTIL, alto, 3 * mm, fill=0, stroke=1)
        fondo = self.y - alto
        self.y -= relleno + 2.5 * mm
        for etiqueta, valor in filas:
            self.texto(MARGEN + 5 * mm, etiqueta, 10, "#666666")
            self.texto(ANCHO - MARGEN - 5 * mm, valor, 10, negrita=True, derecha=True)
            self.y -= paso
        if total:
            self.c.line(MARGEN + 5 * mm, self.y + 4 * mm, ANCHO - MARGEN - 5 * mm, self.y + 4 * mm)
            self.y -= 2 * mm
            self.texto(MARGEN + 5 * mm, "Costo total", 12, negrita=True)
            self.texto(ANCHO - MARGEN - 5 * mm, total, 12, negrita=True, derecha=True)
        self.y = fondo - 8 * mm

    def precio(self) -> None:
        notas = simpleSplit(self.doc.nota_precio, self.normal, 10, UTIL - 12 * mm)
        alto = 26 * mm + len(notas) * 5 * mm
        self.asegurar(alto)
        self.c.setFillColor("#fffbeb")
        self.c.setStrokeColor("#fbbf24")
        self.c.setLineWidth(2)
        self.c.roundRect(MARGEN, self.y - alto, UTIL, alto, 4 * mm, fill=1, stroke=1)
        fondo = self.y - alto
        self.y -= 8 * mm
        self.texto(MARGEN + 6 * mm, self.doc.titulo_precio, 9, "#92400e", True)
        self.y -= 12 * mm
        self.texto(MARGEN + 6 * mm, self.doc.precio, 30, "#b45309", True)
        self.y -= 7 * mm
        for linea in notas:
            self.texto(MARGEN + 6 * mm, linea, 10, "#92400e")
            self.y -= 5 * mm
        self.y = fondo - 12 * mm

    def notas(self) -> None:
        if not self.doc.notas:
            return
        self.asegurar(14 * mm)
        self.texto(MARGEN, "Notas", 12, negrita=True)
        self.y -= 7 * mm
        for parrafo in self.doc.notas.split("\n"):
            for linea in simpleSplit(parrafo, self.normal, 10, UTIL) or [""]:
                self.asegurar(5 * mm)
                self.texto(MARGEN, linea, 10, "#222222")
                self.y -= 5 * mm

    def pie(self) -> None:
        for indice, linea in enumerate(self.doc.pie):
            self.c.setFont(self.normal, 9 - indice)
            self.c.setFillColor("#777777")
            self.c.drawCentredString(ANCHO / 2, (15 - 5 * indice) * mm, linea)


def exportar_pdf(documento: Documento, ruta: Path) -> None:
    """Genera el PDF de la cotización."""
    lienzo = _Lienzo(documento, ruta)
    lienzo.encabezado()
    lienzo.modelo()
    lienzo.tabla(documento.detalles)
    if documento.es_interna:
        lienzo.tabla(documento.partidas, documento.costo_total)
    lienzo.precio()
    lienzo.notas()
    lienzo.pie()
    lienzo.c.save()
