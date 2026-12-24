"""Carga y guardado de las preferencias del usuario."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from config.constantes import (
    MODO_BASICO, MODO_ULTIMO, MODOS, MODOS_INICIALES, MODOS_RESERVA, MONEDAS, TARIFAS_DEFECTO,
    UNIDADES_PESO, UNIDADES_TIEMPO,
)
from data.archivos import escribir_atomico, respaldar
from logic.validaciones import REGLAS, Regla, numero_seguro

log = logging.getLogger(__name__)

TEMAS = {"system": "Igual que Windows", "light": "Claro", "dark": "Oscuro", "sparkx": "SparkX i7",
         "ender": "Ender-3 V3 SE"}
ANIMACIONES = {"sistema": "Igual que Windows", "activadas": "Activadas", "reducidas": "Reducidas"}


@dataclass
class Ajustes:
    """Preferencias del usuario y tarifas predeterminadas."""

    tarifas: dict[str, float | str] = field(default_factory=lambda: dict(TARIFAS_DEFECTO))
    guardar_historial: bool = False
    moneda: str = "MXN"
    unidad_peso: str = "g"
    unidad_impresion: str = "h"
    unidad_trabajo: str = "min"
    # None: aún no se han escrito y se conserva la electricidad por hora que ya había.
    consumo_w: float | None = None
    precio_kwh: float | None = None
    modo: str = MODO_BASICO
    modo_inicial: str = MODO_ULTIMO
    lateral_compacto: bool = False
    tema: str = "dark"
    animaciones: str = "sistema"
    nombre_negocio: str = ""
    vigencia_dias: int = 15
    geometria: str = ""

    def a_dict(self) -> dict[str, Any]:
        """Convierte a un diccionario plano, compatible con las claves de la versión 1."""
        datos: dict[str, Any] = dict(self.tarifas)
        for clave in ("guardar_historial", "moneda", "unidad_peso", "unidad_impresion",
                      "unidad_trabajo", "tema", "animaciones", "nombre_negocio", "vigencia_dias",
                      "geometria", "consumo_w", "precio_kwh", "modo", "modo_inicial",
                      "lateral_compacto"):
            datos[clave] = getattr(self, clave)
        return datos


def _opcion(valor: Any, validas: Any, defecto: str) -> str:
    return valor if isinstance(valor, str) and valor in validas else defecto


def _opcional(valor: Any, regla: Regla) -> float | None:
    numero = numero_seguro(valor, -1.0) if valor is not None else -1.0
    return numero if regla.minimo <= numero <= regla.maximo else None


def ajustes_desde_dict(datos: dict[str, Any]) -> Ajustes:
    """Construye ajustes válidos a partir de datos que pueden estar incompletos o dañados."""
    datos = dict(datos)
    # Migración de la versión 1: trabajo_mxn (fijo) -> trabajo_hora + horas_trabajo
    if "trabajo_mxn" in datos and "trabajo_hora" not in datos:
        datos["trabajo_hora"] = datos["trabajo_mxn"]

    tarifas: dict[str, float | str] = {}
    for clave, defecto in TARIFAS_DEFECTO.items():
        if clave == "reserva_modo":
            tarifas[clave] = _opcion(datos.get(clave), MODOS_RESERVA, str(defecto))
            continue
        valor = numero_seguro(datos.get(clave), float(defecto))
        regla = REGLAS[clave]
        tarifas[clave] = valor if regla.minimo <= valor <= regla.maximo else float(defecto)

    base = Ajustes()
    vigencia = numero_seguro(datos.get("vigencia_dias"), base.vigencia_dias)
    return Ajustes(
        tarifas=tarifas,
        guardar_historial=datos.get("guardar_historial") is True,
        moneda=_opcion(datos.get("moneda"), MONEDAS, base.moneda),
        unidad_peso=_opcion(datos.get("unidad_peso"), UNIDADES_PESO, base.unidad_peso),
        unidad_impresion=_opcion(
            datos.get("unidad_impresion"), UNIDADES_TIEMPO, base.unidad_impresion),
        unidad_trabajo=_opcion(datos.get("unidad_trabajo"), UNIDADES_TIEMPO, base.unidad_trabajo),
        tema=_opcion(datos.get("tema"), TEMAS, base.tema),
        animaciones=_opcion(datos.get("animaciones"), ANIMACIONES, base.animaciones),
        nombre_negocio=str(datos.get("nombre_negocio") or "")[:80],
        vigencia_dias=int(vigencia) if 1 <= vigencia <= 365 else base.vigencia_dias,
        geometria=str(datos.get("geometria") or ""),
        consumo_w=_opcional(datos.get("consumo_w"), REGLAS["watts"]),
        precio_kwh=_opcional(datos.get("precio_kwh"), REGLAS["tarifa_kwh"]),
        modo=_opcion(datos.get("modo"), MODOS, base.modo),
        modo_inicial=_opcion(datos.get("modo_inicial"), MODOS_INICIALES, base.modo_inicial),
        lateral_compacto=datos.get("lateral_compacto") is True,
    )


class RepositorioAjustes:
    """Lee y escribe el archivo de configuración."""

    def __init__(self, ruta: Path) -> None:
        self.ruta = ruta
        self.aviso: str | None = None

    def cargar(self) -> Ajustes:
        """Carga los ajustes; si el archivo está dañado lo respalda y usa valores iniciales."""
        if not self.ruta.exists():
            return Ajustes()
        try:
            datos = json.loads(self.ruta.read_text(encoding="utf-8-sig"))
            if not isinstance(datos, dict):
                raise ValueError("el contenido no es un objeto JSON")
            return ajustes_desde_dict(datos)
        except (OSError, ValueError) as error:
            log.warning("Configuración ilegible: %s", error)
            try:
                copia = respaldar(self.ruta, self.ruta.parent / "respaldos", "dañado")
                detalle = f" Guardé una copia en respaldos/{copia.name}."
            except OSError:
                detalle = ""
            self.aviso = "No pude leer tu configuración y usé los valores iniciales." + detalle
            return Ajustes()

    def guardar(self, ajustes: Ajustes) -> None:
        """Guarda los ajustes de forma atómica.

        Raises:
            OSError: si no se puede escribir en la carpeta de datos.
        """
        escribir_atomico(self.ruta, json.dumps(
            ajustes.a_dict(), indent=2, ensure_ascii=False, allow_nan=False))
