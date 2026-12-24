"""Formato de números e importes para mostrar al usuario."""

from __future__ import annotations

from config.constantes import MONEDAS


def formatear_numero(valor: float) -> str:
    """Escribe un número sin ceros sobrantes ni ruido decimal."""
    texto = f"{valor:.10f}".rstrip("0").rstrip(".")
    return texto if texto not in ("", "-0") else "0"


def formatear_dinero(valor: float, moneda: str = "MXN") -> str:
    """Escribe un importe con símbolo, separador de miles y dos decimales."""
    signo = "-" if round(valor, 2) < 0 else ""
    return f"{signo}{MONEDAS.get(moneda, '$')}{abs(valor):,.2f}"
