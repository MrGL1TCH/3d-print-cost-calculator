"""Estructuras de datos de una cotización."""

from __future__ import annotations

from dataclasses import dataclass

from config.constantes import RESERVA_FILAMENTO


@dataclass(frozen=True)
class DatosCotizacion:
    """Valores que captura el usuario.

    Peso, tiempo y horas de trabajo son por pieza; los costos extras son por pedido.
    """

    peso_g: float = 0.0
    costo_kg: float = 0.0
    tiempo_h: float = 0.0
    piezas: int = 1
    electricidad_hora: float = 0.0
    desgaste_hora: float = 0.0
    trabajo_hora: float = 0.0
    horas_trabajo: float = 0.0
    reserva_fallos_pct: float = 0.0
    ganancia_pct: float = 0.0
    costos_extras: float = 0.0
    reserva_modo: str = RESERVA_FILAMENTO


@dataclass(frozen=True)
class ResultadoCotizacion:
    """Costos y precios calculados para el pedido completo."""

    peso_total: float
    tiempo_total: float
    costo_filamento: float
    costo_electricidad: float
    costo_desgaste: float
    costo_trabajo: float
    costo_fallos: float
    costo_extras: float
    costo_total: float
    precio_venta: float
    precio_unitario: float
    ganancia_real: float

    @property
    def ganancia_sobre_precio(self) -> float:
        """Porcentaje del precio que es ganancia."""
        return self.ganancia_real / self.precio_venta * 100 if self.precio_venta > 0 else 0.0

    @property
    def ganancia_sobre_costo(self) -> float:
        """Porcentaje de ganancia respecto al costo."""
        return self.ganancia_real / self.costo_total * 100 if self.costo_total > 0 else 0.0


@dataclass(frozen=True)
class Cotizacion:
    """Cotización completa: identificación, datos y resultado."""

    modelo: str
    datos: DatosCotizacion
    resultado: ResultadoCotizacion
    tipo_filamento: str = ""
    marca: str = ""
    notas: str = ""
    folio: str = ""
    fecha: str = ""


@dataclass(frozen=True)
class AnalisisPrecio:
    """Qué ocurre si se cobra un precio elegido por el usuario."""

    precio: float
    ganancia: float
    sobre_costo: float
    sobre_precio: float
