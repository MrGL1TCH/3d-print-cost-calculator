"""Exportación a PNG con Pillow."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from data.exportadores.contenido import Documento

ANCHO, ALTO_MINIMO = 900, 1200
MARGEN = 50
UTIL = ANCHO - 2 * MARGEN
FONDO, TARJETA, BORDE = "#131313", "#1c1c1c", "#333333"
CLARO, TENUE, DORADO, VERDE = "#f5f5f5", "#a3a3a3", "#fbbf24", "#4ade80"


@lru_cache(maxsize=32)
def _fuente(tam: int, negrita: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    nombres = (("segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf") if negrita
               else ("segoeui.ttf", "arial.ttf", "DejaVuSans.ttf"))
    for nombre in nombres:
        try:
            return ImageFont.truetype(nombre, tam)
        except OSError:
            continue
    return ImageFont.load_default(tam)


def _partir(texto: str, fuente, ancho: float) -> list[str]:
    """Divide el texto según su ancho real y respeta los saltos de línea."""
    lineas = []
    for parrafo in texto.split("\n"):
        actual = ""
        for palabra in parrafo.split():
            while fuente.getlength(palabra) > ancho:
                corte = next(i for i in range(len(palabra), 0, -1)
                             if i == 1 or fuente.getlength(palabra[:i]) <= ancho)
                if actual:
                    lineas.append(actual)
                    actual = ""
                lineas.append(palabra[:corte])
                palabra = palabra[corte:]
            prueba = f"{actual} {palabra}".strip()
            if fuente.getlength(prueba) > ancho:
                lineas.append(actual)
                actual = palabra
            else:
                actual = prueba
        lineas.append(actual)
    return lineas


class _Lamina:
    def __init__(self, documento: Documento) -> None:
        self.doc = documento
        self.lineas_modelo = _partir(documento.modelo, _fuente(34, True), UTIL)
        self.lineas_nota = (_partir(documento.nota_precio, _fuente(18), UTIL - 80)
                            if documento.nota_precio else [])
        self.lineas_texto = _partir(documento.notas, _fuente(17), UTIL) if documento.notas else []
        self.imagen = Image.new("RGB", (ANCHO, self._alto()), FONDO)
        self.d = ImageDraw.Draw(self.imagen)
        self.y = 0

    def _alto(self) -> int:
        alto = 195 + len(self.lineas_modelo) * 46 + 20
        alto += 40 + len(self.doc.detalles) * 42 + 30
        if self.doc.es_interna:
            alto += 40 + len(self.doc.partidas) * 42 + 60 + 30
        alto += 165 + len(self.lineas_nota) * 28 + 40
        alto += 40 + len(self.lineas_texto) * 26 if self.lineas_texto else 0
        return max(ALTO_MINIMO, alto + 130)

    def _derecha(self, x: float, y: float, texto: str, tam: int, color: str,
                 negrita: bool = False) -> None:
        fuente = _fuente(tam, negrita)
        self.d.text((x - fuente.getlength(texto), y), texto, fill=color, font=fuente)

    def encabezado(self) -> None:
        acento = VERDE if self.doc.es_interna else DORADO
        self.d.rectangle([0, 0, ANCHO, 150], fill=TARJETA)
        self.d.rectangle([0, 150, ANCHO, 155], fill=acento)
        self.d.text((MARGEN, 32), self.doc.titulo, fill=acento,
                    font=_fuente(36 if self.doc.es_interna else 46, True))
        self.d.text((MARGEN, 98), self.doc.subtitulo, fill=TENUE, font=_fuente(18))
        self._derecha(ANCHO - MARGEN, 54, self.doc.folio, 15, TENUE)
        self._derecha(ANCHO - MARGEN, 76, self.doc.fecha, 15, TENUE)
        self.y = 195
        for linea in self.lineas_modelo:
            self.d.text((MARGEN, self.y), linea, fill=CLARO, font=_fuente(34, True))
            self.y += 46
        self.y += 20

    def tabla(self, filas: list[tuple[str, str]], total: str = "") -> None:
        alto = 40 + len(filas) * 42 + (60 if total else 0)
        self.d.rounded_rectangle([MARGEN, self.y, ANCHO - MARGEN, self.y + alto],
                                 radius=14, fill=TARJETA, outline=BORDE)
        fondo = self.y + alto
        self.y += 26
        for etiqueta, valor in filas:
            self.d.text((MARGEN + 26, self.y), etiqueta, fill=TENUE, font=_fuente(18))
            self._derecha(ANCHO - MARGEN - 26, self.y, valor, 18, CLARO, True)
            self.y += 42
        if total:
            self.d.line([MARGEN + 26, self.y, ANCHO - MARGEN - 26, self.y], fill="#444444")
            self.d.text((MARGEN + 26, self.y + 14), "Costo total", fill=CLARO,
                        font=_fuente(21, True))
            self._derecha(ANCHO - MARGEN - 26, self.y + 14, total, 21, CLARO, True)
        self.y = fondo + 30

    def precio(self) -> None:
        alto = 165 + len(self.lineas_nota) * 28
        self.d.rounded_rectangle([MARGEN, self.y, ANCHO - MARGEN, self.y + alto],
                                 radius=18, fill="#fffbeb", outline=DORADO, width=3)
        x = MARGEN + 40
        self.d.text((x, self.y + 24), self.doc.titulo_precio, fill="#92400e",
                    font=_fuente(17, True))
        self.d.text((x, self.y + 44), self.doc.precio, fill="#b45309", font=_fuente(70, True))
        for indice, linea in enumerate(self.lineas_nota):
            self.d.text((x, self.y + 144 + indice * 28), linea, fill="#92400e", font=_fuente(18))
        self.y += alto + 40

    def notas(self) -> None:
        if self.lineas_texto:
            self.d.text((MARGEN, self.y), "Notas", fill=CLARO, font=_fuente(21, True))
            self.y += 40
            for linea in self.lineas_texto:
                self.d.text((MARGEN, self.y), linea, fill="#d4d4d4", font=_fuente(17))
                self.y += 26

    def pie(self) -> None:
        for indice, linea in enumerate(self.doc.pie):
            fuente = _fuente(16 - 2 * indice)
            self.d.text(((ANCHO - fuente.getlength(linea)) / 2,
                         self.imagen.height - 84 + 30 * indice), linea, fill=TENUE, font=fuente)


def exportar_png(documento: Documento, ruta: Path) -> None:
    """Genera la imagen; crece en altura para que las notas nunca se corten."""
    lamina = _Lamina(documento)
    lamina.encabezado()
    lamina.tabla(documento.detalles)
    if documento.es_interna:
        lamina.tabla(documento.partidas, documento.costo_total)
    lamina.precio()
    lamina.notas()
    lamina.pie()
    lamina.imagen.save(ruta)
