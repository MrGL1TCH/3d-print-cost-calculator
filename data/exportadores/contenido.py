"""Contenido de una cotización, independiente del formato de salida."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

from config.constantes import MODOS_RESERVA
from logic.calculos import unitario_exacto
from logic.formato import formatear_dinero
from logic.modelos import Cotizacion


@dataclass(frozen=True)
class Documento:
    """Textos ya formateados que dibujan los exportadores."""

    titulo: str
    subtitulo: str
    folio: str
    fecha: str
    modelo: str
    detalles: list[tuple[str, str]]
    titulo_precio: str
    precio: str
    nota_precio: str
    notas: str
    pie: list[str] = field(default_factory=list)
    partidas: list[tuple[str, str]] = field(default_factory=list)
    costo_total: str = ""

    @property
    def es_interna(self) -> bool:
        """Las cotizaciones internas incluyen el desglose de costos."""
        return bool(self.partidas)


def limpiar_texto(texto: str) -> str:
    """Quita emojis y caracteres de control que las fuentes no pueden dibujar."""
    return "".join(
        c for c in texto
        if c == "\n" or (ord(c) <= 0xFFFF and not 0xFE00 <= ord(c) <= 0xFE0F
                         and unicodedata.category(c) not in ("Cc", "Cf", "Cs"))
    ).strip()


def nombre_archivo(modelo: str, interna: bool, folio: str) -> str:
    """Nombre sugerido, sin extensión y válido en Windows."""
    seguro = re.sub(r"[^\w-]+", "_", modelo).strip("_")[:60] or "cotizacion"
    return f"Cotizacion_{'interna' if interna else 'cliente'}_{seguro}_{folio.removeprefix('COT-')}"


def _material(cotizacion: Cotizacion) -> str:
    if cotizacion.tipo_filamento and cotizacion.marca:
        return f"{cotizacion.tipo_filamento} ({cotizacion.marca})"
    return cotizacion.tipo_filamento or cotizacion.marca


def crear_documento(cotizacion: Cotizacion, interna: bool, moneda: str = "MXN",
                    negocio: str = "", vigencia_dias: int = 15) -> Documento:
    """Prepara el contenido de la cotización.

    Args:
        cotizacion: cotización ya calculada.
        interna: True incluye costos y ganancia; False es la versión para el cliente.
        moneda: código de moneda.
        negocio: nombre que aparece en el encabezado.
        vigencia_dias: días de validez que se muestran al cliente.
    """
    def dinero(valor: float) -> str:
        return formatear_dinero(valor, moneda)

    datos, res = cotizacion.datos, cotizacion.resultado
    piezas = datos.piezas
    detalles = [("Cantidad", f"{piezas} pieza{'s' if piezas != 1 else ''}")]
    if material := limpiar_texto(_material(cotizacion)):
        detalles.append(("Material", material))
    detalles.append(("Peso aproximado", f"{res.peso_total:,.1f} g"))
    if res.tiempo_total > 0:
        detalles.append(("Tiempo de producción", f"{res.tiempo_total:,.1f} h"))

    exacto = unitario_exacto(res.precio_venta, piezas)
    unitario = f"{'' if exacto else 'aprox. '}{dinero(res.precio_unitario)} por pieza"
    comunes = dict(
        folio=cotizacion.folio, fecha=cotizacion.fecha[:16],
        modelo=limpiar_texto(cotizacion.modelo) or "Cotización", detalles=detalles,
        notas=limpiar_texto(cotizacion.notas),
    )

    if interna:
        ganancia = (f"Ganancia: {dinero(res.ganancia_real)} "
                    f"({res.ganancia_sobre_costo:.1f}% sobre el costo, "
                    f"{res.ganancia_sobre_precio:.1f}% del precio)")
        return Documento(
            titulo="Costos de Impresión 3D",
            subtitulo="Cotización INTERNA (no compartir con el cliente)",
            titulo_precio="PRECIO DE VENTA TOTAL" if piezas > 1 else "PRECIO DE VENTA SUGERIDO",
            precio=dinero(res.precio_venta),
            nota_precio=f"{unitario}  ·  {ganancia}" if piezas > 1 else ganancia,
            partidas=[
                ("Filamento", dinero(res.costo_filamento)),
                ("Electricidad", dinero(res.costo_electricidad)),
                ("Desgaste de la impresora", dinero(res.costo_desgaste)),
                ("Trabajo manual", dinero(res.costo_trabajo)),
                (f"Impresiones fallidas ({MODOS_RESERVA[datos.reserva_modo].lower()})",
                 dinero(res.costo_fallos)),
                ("Costos extra", dinero(res.costo_extras)),
            ],
            costo_total=dinero(res.costo_total), **comunes)

    # Si el unitario no suma el total exacto, el total es la cifra principal.
    if piezas > 1 and exacto:
        titulo_precio, precio = "PRECIO POR PIEZA", dinero(res.precio_unitario)
        nota = f"Total: {dinero(res.precio_venta)} ({piezas} piezas)"
    elif piezas > 1:
        titulo_precio, precio = "PRECIO TOTAL", dinero(res.precio_venta)
        nota = f"{piezas} piezas, {unitario}"
    else:
        titulo_precio, precio, nota = "PRECIO", dinero(res.precio_venta), ""
    dias = f"{vigencia_dias} día{'s' if vigencia_dias != 1 else ''}"
    return Documento(
        titulo="COTIZACIÓN",
        subtitulo=limpiar_texto(negocio) or "Impresión 3D a la medida",
        titulo_precio=titulo_precio, precio=precio, nota_precio=nota,
        pie=["Gracias por su preferencia",
             f"Cotización válida por {dias} a partir de la fecha indicada."],
        **comunes)
