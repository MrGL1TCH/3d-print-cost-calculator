"""Constantes globales: rutas, columnas, límites y catálogos."""

from __future__ import annotations

import sys
from pathlib import Path

APP_NOMBRE = "Costos de Impresión 3D"
APP_VERSION = "2.0.0"


def carpeta_base() -> Path:
    """Devuelve la carpeta del .exe (empaquetado) o del proyecto (desarrollo)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


DIR_BASE = carpeta_base()
DIR_DATOS = DIR_BASE / "datos_usuario"
DIR_COTIZACIONES = DIR_BASE / "cotizaciones"

NOMBRE_CONFIG = "config_costos_3d.json"
NOMBRE_HISTORIAL = "historial_impresiones_3d.csv"
NOMBRE_PERFILES = "perfiles.json"
NOMBRE_LOG = "app.log"

# ---------- Cálculo ----------
MULTIPLO_REDONDEO = 5.0

RESERVA_FILAMENTO = "filamento"
RESERVA_IMPRESION = "impresion"
RESERVA_TODO = "todo"
MODOS_RESERVA = {
    RESERVA_FILAMENTO: "Solo filamento",
    RESERVA_IMPRESION: "Filamento, electricidad y desgaste",
    RESERVA_TODO: "Todo, incluido el trabajo manual",
}

# ---------- Historial ----------
# Las primeras 24 columnas son las de la versión 1; las nuevas van al final.
COLUMNAS_HISTORIAL = [
    "fecha", "modelo", "tipo_filamento", "marca", "notas",
    "piezas",
    "peso_g", "costo_kg", "tiempo_h",
    "electricidad_hora", "desgaste_hora",
    "trabajo_hora", "horas_trabajo",
    "reserva_fallos_pct", "ganancia_pct", "costos_extras",
    "costo_filamento", "costo_electricidad", "costo_desgaste",
    "costo_trabajo", "costo_fallos",
    "costo_total", "precio_unitario", "precio_venta",
    "reserva_modo", "folio",
]
COLUMNAS_TEXTO = {
    "fecha", "modelo", "tipo_filamento", "marca", "notas", "reserva_modo", "folio",
}
MAX_RESPALDOS = 10

# ---------- Modos de la pantalla Cotizar ----------
MODO_BASICO, MODO_AVANZADO = "basico", "avanzado"
MODOS = {MODO_BASICO: "Básico", MODO_AVANZADO: "Avanzado"}
MODO_ULTIMO = "ultimo"
MODOS_INICIALES = {MODO_ULTIMO: "El último que usé", **MODOS}

# ---------- Catálogos ----------
TIPOS_FILAMENTO = ["", "PLA", "PLA+", "PETG", "ABS", "ASA",
                   "TPU", "Nylon", "Policarbonato", "HIPS", "Otro"]

# código -> símbolo. Cambiar de moneda no convierte importes.
MONEDAS = {
    "MXN": "$", "USD": "US$", "EUR": "€", "COP": "$",
    "ARS": "$", "CLP": "$", "PEN": "S/", "GTQ": "Q",
}
NOMBRES_MONEDA = {
    "MXN": "Peso mexicano (MXN)", "USD": "Dólar (USD)", "EUR": "Euro (EUR)",
    "COP": "Peso colombiano (COP)", "ARS": "Peso argentino (ARS)", "CLP": "Peso chileno (CLP)",
    "PEN": "Sol peruano (PEN)", "GTQ": "Quetzal (GTQ)",
}
# Unidades elegibles y su factor hacia la unidad base, que es la que se calcula y se guarda.
UNIDADES_PESO = {"g": 1.0, "kg": 1000.0}  # base: gramos
UNIDADES_TIEMPO = {"h": 1.0, "min": 1 / 60}  # base: horas
NOMBRES_UNIDAD = {"g": "gramos", "kg": "kilogramos", "h": "horas", "min": "minutos"}

TARIFAS_DEFECTO: dict[str, float | str] = {
    "electricidad_hora": 0.0,
    "desgaste_hora": 0.0,
    "trabajo_hora": 0.0,
    "horas_trabajo": 1.0,
    "reserva_fallos_pct": 0.0,
    "ganancia_pct": 0.0,
    "reserva_modo": RESERVA_FILAMENTO,
}
