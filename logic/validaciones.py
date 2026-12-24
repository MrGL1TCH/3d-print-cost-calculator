"""Conversión de texto a números con mensajes de error claros."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Any


class ErrorValidacion(ValueError):
    """El texto no representa un valor aceptable; el mensaje es apto para mostrarse."""


@dataclass(frozen=True)
class Regla:
    """Límites y formato de un campo numérico."""

    minimo: float = 0.0
    maximo: float = 1_000_000.0
    entero: bool = False
    tiempo: bool = False
    requerido: bool = False
    sufijos: tuple[str, ...] = ()
    vacio: float = 0.0


REGLAS: dict[str, Regla] = {
    "peso_g": Regla(maximo=1_000_000, requerido=True),
    "costo_kg": Regla(requerido=True),
    "tiempo_h": Regla(maximo=10_000, tiempo=True),
    "piezas": Regla(minimo=1, maximo=100_000, entero=True, vacio=1),
    "electricidad_hora": Regla(maximo=100_000),
    "desgaste_hora": Regla(maximo=100_000),
    "trabajo_hora": Regla(maximo=100_000),
    "horas_trabajo": Regla(maximo=10_000, tiempo=True),
    "reserva_fallos_pct": Regla(maximo=100, sufijos=("%",)),
    "ganancia_pct": Regla(maximo=10_000, sufijos=("%",)),
    "costos_extras": Regla(),
    "precio_deseado": Regla(maximo=1_000_000_000),
    "watts": Regla(maximo=100_000, sufijos=("w",)),
    "tarifa_kwh": Regla(maximo=100_000),
    "vigencia_dias": Regla(minimo=1, maximo=365, entero=True, vacio=15),
}

_MONEDA = re.compile(r"^(?:us\$|s/|[$€q])\s*", re.IGNORECASE)
_SIMPLE = re.compile(r"^-?(?:\d+[.,]?\d*|[.,]\d+)$")
_MILES_COMA = re.compile(r"^-?\d{1,3}(?:,\d{3})+(\.\d*)?$")
_MILES_PUNTO = re.compile(r"^-?\d{1,3}(?:\.\d{3})+(,\d*)?$")
_RELOJ = re.compile(r"^(\d+):([0-5]?\d)$")
_PARTES = re.compile(r"^(?:(\d+)\s*d)?\s*(?:(\d+(?:[.,]\d+)?)\s*h(?:rs?|oras?)?)?\s*"
                     r"(?:(\d+)\s*m(?:in(?:utos?)?)?)?$", re.IGNORECASE)


# Lo que se puede ir escribiendo en cada tipo de campo, aunque aún esté incompleto.
_ESCRIBIR_ENTERO = re.compile(r"^\d*$", re.ASCII)
_ESCRIBIR_DECIMAL = re.compile(r"^\d*(?:[.,]\d+)*[.,]?$", re.ASCII)
_ESCRIBIR_RELOJ = re.compile(r"^\d+:(?:[0-5]\d?)?$", re.ASCII)
_ESCRIBIR_PARTES = re.compile(
    r"^(?:\d+ ?d ?)?(?:\d+(?:[.,]\d*)? ?(?:h ?)?)?(?:\d+ ?(?:m(?:in?)?)?)?$",
    re.ASCII | re.IGNORECASE)


def se_puede_escribir(texto: str, regla: Regla) -> bool:
    """Indica si un texto, completo o a medias, corresponde al tipo de campo."""
    if regla.entero:
        return bool(_ESCRIBIR_ENTERO.match(texto))
    if _ESCRIBIR_DECIMAL.match(texto):
        return True
    return regla.tiempo and bool(_ESCRIBIR_RELOJ.match(texto) or _ESCRIBIR_PARTES.match(texto))


def limpiar_pegado(texto: str, regla: Regla) -> str:
    """Quita de un texto pegado los espacios, el símbolo de moneda y el sufijo del campo."""
    limpio = _MONEDA.sub("", texto.strip())
    for sufijo in regla.sufijos:
        if limpio.lower().endswith(sufijo):
            limpio = limpio[:-len(sufijo)].strip()
            break
    return limpio


def numero_seguro(valor: Any, defecto: float = 0.0) -> float:
    """Convierte un dato guardado a número finito; ante cualquier problema usa el defecto."""
    try:
        numero = float(valor)
    except (TypeError, ValueError, OverflowError):
        return defecto
    return numero if math.isfinite(numero) else defecto


def _parsear_tiempo(texto: str) -> float | None:
    reloj = _RELOJ.match(texto)
    if reloj:
        return int(reloj[1]) + int(reloj[2]) / 60
    partes = _PARTES.match(texto)
    if partes and any(partes.groups()):
        dias, horas, minutos = partes.groups()
        return (int(dias or 0) * 24 + float((horas or "0").replace(",", "."))
                + int(minutos or 0) / 60)
    return None


def parsear_numero(texto: str, sufijos: tuple[str, ...] = ()) -> float:
    """Interpreta un número escrito por una persona.

    Acepta coma o punto decimal, separadores de miles inequívocos y símbolo de moneda.

    Raises:
        ErrorValidacion: si el texto no es un número o admite dos lecturas.
    """
    limpio = _MONEDA.sub("", texto.strip())
    for sufijo in sufijos:
        if limpio.lower().endswith(sufijo):
            limpio = limpio[:-len(sufijo)].strip()
            break
    miles = _MILES_COMA.match(limpio)
    if miles:
        entero = limpio.replace(",", "")
        # "1,500" puede ser mil quinientos o uno y medio; "0,500" solo puede ser decimal.
        if miles[1] is None and limpio.count(",") == 1:
            if limpio.lstrip("-").startswith("0"):
                return float(limpio.replace(",", "."))
            raise ErrorValidacion(
                f"¿{entero} o {limpio.replace(',', '.')}? Escríbelo sin separador de miles.")
        return float(entero)
    punto = _MILES_PUNTO.match(limpio)
    if punto and (punto[1] is not None or limpio.count(".") > 1):
        return float(limpio.replace(".", "").replace(",", "."))
    if _SIMPLE.match(limpio):
        return float(limpio.replace(",", "."))
    raise ErrorValidacion("Escribe solo un número, por ejemplo 12.5.")


def _legible(numero: float) -> str:
    numero = round(numero, 4)
    return f"{numero:,.0f}" if numero == int(numero) else f"{numero:,}"


def validar(texto: str, regla: Regla, factor: float = 1.0) -> float:
    """Convierte el texto de un campo aplicando su regla.

    Un texto vacío devuelve ``regla.vacio``; que falte un campo requerido
    se comprueba aparte, al guardar o exportar.

    Args:
        texto: lo que escribió la persona.
        regla: límites del campo, en su unidad base (gramos u horas).
        factor: cuántas unidades base vale la unidad elegida; por ejemplo, 1/60 para minutos.
            No se aplica a tiempos con unidad propia, como «2h 30m».

    Raises:
        ErrorValidacion: con un mensaje listo para el usuario.
    """
    texto = texto.strip()
    if not texto:
        return regla.vacio
    valor = _parsear_tiempo(texto) if regla.tiempo else None
    if valor is None:
        try:
            valor = parsear_numero(texto, regla.sufijos) * factor
        except ErrorValidacion as error:
            if regla.tiempo and "¿" not in str(error):
                raise ErrorValidacion(
                    "Escribe horas (2.5) o un formato como 2:30 o 2h 30m." if factor == 1 else
                    "Escribe minutos (15) o un formato como 0:15 o 1h 30m.") from None
            raise
    if valor < 0 and regla.minimo >= 0:
        raise ErrorValidacion("No puede ser negativo.")
    if regla.entero and valor != int(valor):
        raise ErrorValidacion("Debe ser un número entero.")
    if valor < regla.minimo:
        raise ErrorValidacion(f"El mínimo es {_legible(regla.minimo / factor)}.")
    if valor > regla.maximo:
        raise ErrorValidacion(f"El máximo es {_legible(regla.maximo / factor)}.")
    return valor
