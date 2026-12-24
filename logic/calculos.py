"""Fórmulas de costo y precio de venta."""

from __future__ import annotations

import math

from config.constantes import MULTIPLO_REDONDEO, RESERVA_IMPRESION, RESERVA_TODO
from logic.modelos import AnalisisPrecio, DatosCotizacion, ResultadoCotizacion


def redondear_arriba(valor: float, multiplo: float = MULTIPLO_REDONDEO) -> float:
    """Redondea hacia arriba al siguiente múltiplo.

    Se descarta el ruido de coma flotante: 895.0000000000001 es 895, no 900.
    """
    if valor <= 0:
        return 0.0
    return math.ceil(round(valor / multiplo, 9)) * multiplo


def _base_reserva(modo: str, filamento: float, electricidad: float,
                  desgaste: float, trabajo: float) -> float:
    if modo == RESERVA_IMPRESION:
        return filamento + electricidad + desgaste
    if modo == RESERVA_TODO:
        return filamento + electricidad + desgaste + trabajo
    return filamento


def calcular(datos: DatosCotizacion) -> ResultadoCotizacion:
    """Calcula el desglose de costos y el precio de venta.

    Args:
        datos: valores de la cotización, ya validados.

    Returns:
        El desglose del pedido completo, con el precio redondeado.
    """
    peso_total = datos.peso_g * datos.piezas
    tiempo_total = datos.tiempo_h * datos.piezas

    filamento = (peso_total / 1000.0) * datos.costo_kg
    electricidad = datos.electricidad_hora * tiempo_total
    desgaste = datos.desgaste_hora * tiempo_total
    trabajo = datos.trabajo_hora * datos.horas_trabajo * datos.piezas
    base = _base_reserva(datos.reserva_modo, filamento, electricidad, desgaste, trabajo)
    fallos = base * (datos.reserva_fallos_pct / 100.0)

    costo_total = filamento + electricidad + desgaste + trabajo + fallos + datos.costos_extras
    precio = redondear_arriba(costo_total * (1 + datos.ganancia_pct / 100.0))
    return ResultadoCotizacion(
        peso_total=peso_total,
        tiempo_total=tiempo_total,
        costo_filamento=filamento,
        costo_electricidad=electricidad,
        costo_desgaste=desgaste,
        costo_trabajo=trabajo,
        costo_fallos=fallos,
        costo_extras=datos.costos_extras,
        costo_total=costo_total,
        precio_venta=precio,
        precio_unitario=precio / datos.piezas,
        ganancia_real=precio - costo_total,
    )


def analizar_precio(costo_total: float, precio: float) -> AnalisisPrecio:
    """Calcula la ganancia (o pérdida, si es negativa) al cobrar un precio dado."""
    ganancia = precio - costo_total
    return AnalisisPrecio(
        precio=precio,
        ganancia=ganancia,
        sobre_costo=ganancia / costo_total * 100 if costo_total > 0 else 0.0,
        sobre_precio=ganancia / precio * 100 if precio > 0 else 0.0,
    )


def margen_para_precio(costo_total: float, precio: float) -> float | None:
    """Obtiene el % de ganancia sobre costo que produce el precio deseado.

    Se trunca a 2 decimales para que el redondeo no suba al siguiente múltiplo.

    Returns:
        El porcentaje, o None si el precio no cubre el costo.
    """
    if costo_total <= 0 or precio < costo_total:
        return None
    return math.floor(round((precio / costo_total - 1) * 10000, 6)) / 100


def costo_electrico_hora(watts: float, tarifa_kwh: float) -> float:
    """Convierte consumo en watts y tarifa por kWh a costo por hora."""
    return watts / 1000.0 * tarifa_kwh


def unitario_exacto(precio: float, piezas: int) -> bool:
    """Indica si el precio unitario a 2 decimales suma exactamente el total."""
    return abs(round(precio / piezas, 2) * piezas - precio) < 0.005
