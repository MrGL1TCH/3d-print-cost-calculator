"""Sistema de diseño: temas de color, tipografía y espaciado."""

from __future__ import annotations

import customtkinter as ctk

CLARO, OSCURO = 0, 1
# Temas inspirados en impresoras: cada uno parte del claro o del oscuro y cambia sus colores.
BASE_DE_TEMA = {"sparkx": "light", "ender": "dark"}
_activo: str | None = None


class Color(tuple):
    """Par (claro, oscuro) que además conoce su valor en los temas especiales.

    customtkinter lee ``color[0]`` o ``color[1]`` cada vez que dibuja. Al resolver aquí el tema
    activo, los widgets no necesitan saber cuántos temas hay.
    """

    def __new__(cls, claro: str, oscuro: str, **temas: str) -> Color:
        color = super().__new__(cls, (claro, oscuro))
        color._temas = temas
        return color

    def __getitem__(self, indice: int) -> str:
        return self._temas.get(_activo) or super().__getitem__(indice)


class Tono(Color):
    """Mezcla de un color con el fondo de los campos del tema activo."""

    def __new__(cls, color: Color, claro: float, oscuro: float) -> Tono:
        tono = super().__new__(cls, mezclar(CAMPO[CLARO], color[CLARO], claro),
                               mezclar(CAMPO[OSCURO], color[OSCURO], oscuro))
        tono._color, tono._partes = color, (claro, oscuro)
        return tono

    def __getitem__(self, indice: int) -> str:
        return mezclar(CAMPO[indice], self._color[indice], self._partes[indice])


def activar(preferencia: str) -> str:
    """Elige los colores de un tema y devuelve el modo de customtkinter que le corresponde."""
    global _activo
    _activo = preferencia if preferencia in BASE_DE_TEMA else None
    return BASE_DE_TEMA.get(preferencia, preferencia)


def tema_activo() -> str:
    """Clave del tema visible; con «Sistema» devuelve el claro o el oscuro."""
    return _activo or ("dark" if indice_tema() == OSCURO else "light")


# ---------- Superficies y texto ----------
FONDO = Color("#f4f4f8", "#121217", sparkx="#eceeee", ender="#161718")
TARJETA = Color("#ffffff", "#1d1d25", sparkx="#ffffff", ender="#212325")
CAMPO = Color("#f7f7fb", "#15151b", sparkx="#f6f7f7", ender="#191a1c")
BORDE = Color("#dcdce6", "#30303c", sparkx="#d5d9da", ender="#36393c")
BORDE_CAMPO = Color("#b4b4c6", "#4c4c5e", sparkx="#a9afb1", ender="#555a5e")
TEXTO = Color("#1b1b24", "#f1f1f5", sparkx="#15181a", ender="#eef0f1")
TENUE = Color("#5d5d6e", "#a8a8b8", sparkx="#555c60", ender="#a9aeb2")

# ---------- Acento y estados ----------
ACENTO = Color("#5a43d6", "#6d59e8", sparkx="#1b1e1f", ender="#45aef0")
ACENTO_HOVER = Color("#4a35bf", "#5c49cf", sparkx="#33383a", ender="#6bc0f5")
ACENTO_PULSO = Color("#8b79ec", "#9f91f7", sparkx="#4a5c1c", ender="#8fd0f8")
ACENTO_TEXTO = Color("#5238d0", "#b0a4fa", sparkx="#47650a", ender="#74c6f7")
ACENTO_SUAVE = Color("#e6e2fb", "#2a2547", sparkx="#e2f3b4", ender="#183447")
ACENTO_SELECCION = Color("#cdc4f8", "#4b3fa3", sparkx="#c5ea5c", ender="#1f5f88")
SOBRE_ACENTO = Color("#ffffff", "#ffffff", sparkx="#c8f24a", ender="#0b1820")
NEUTRO = Color("#e9e9f1", "#2a2a35", sparkx="#e5e8e9", ender="#2d3033")
NEUTRO_HOVER = Color("#dcdce8", "#373745", sparkx="#d6dbdc", ender="#3a3e41")
EXITO = Color("#0b7a3b", "#4fd08a")
PELIGRO = Color("#c0272f", "#f58087")
PELIGRO_SUAVE = Color("#fbe3e4", "#40222a")

# ---------- Menú lateral: en el tema SparkX i7 es negro sobre una app clara ----------
LATERAL = Color("#eaeaf1", "#17171d", sparkx="#17191a", ender="#101112")
NAV_TEXTO = Color("#5d5d6e", "#a8a8b8", sparkx="#b4babc", ender="#a9aeb2")
NAV_HOVER = Color("#dcdce8", "#373745", sparkx="#2f3436", ender="#2d3033")
NAV_ACTIVO = Color("#e6e2fb", "#2a2547", sparkx="#c8f24a", ender="#183447")
NAV_ACTIVO_TEXTO = Color("#5238d0", "#b0a4fa", sparkx="#15181a", ender="#74c6f7")
NAV_FOCO = Color("#1b1b24", "#f1f1f5", sparkx="#ffffff", ender="#eef0f1")

# ---------- Categorías del precio: un color por concepto en toda la app ----------
# El orden es el del desglose y las vecinas se distinguen también con daltonismo rojo-verde.
# Se documentan en DESIGN_SYSTEM.md y se comprueban en tests/test_colores.py.
COLOR_MATERIAL = Color("#2a6fd6", "#4a90d9")
COLOR_ELECTRICIDAD = Color("#a67c00", "#d9a514")
COLOR_DESGASTE = Color("#00857a", "#1fa898")
COLOR_TRABAJO = Color("#d9541e", "#ee7038")
COLOR_RESERVA = Color("#7048d8", "#a08cf5")
COLOR_EXTRAS = Color("#8a5a2b", "#b57d45")
COLOR_GANANCIA = Color("#b8359a", "#d060bf")
COLOR_AGRUPADO = Color("#77778a", "#8b8b9e")  # varias categorías juntas

# El precio final es neutro: suma todas las categorías y no pertenece a ninguna.
FONDO_PRECIO = Color("#e2e2ec", "#2d2d39", sparkx="#dde1e2", ender="#303336")

# ---------- Tipografía ----------
FAMILIA = "Segoe UI"
F_TITULO = (FAMILIA, 24, "bold")
F_SUBTITULO = (FAMILIA, 16, "bold")
F_CUERPO = (FAMILIA, 14)
F_CUERPO_B = (FAMILIA, 14, "bold")
F_ETIQUETA = (FAMILIA, 13)
F_AYUDA = (FAMILIA, 12)
F_AYUDA_B = (FAMILIA, 12, "bold")
F_PRECIO = (FAMILIA, 44, "bold")

# ---------- Espaciado (sistema de 8 px) ----------
E1, E2, E3, E4 = 8, 16, 24, 32
RADIO, RADIO_CAMPO = 12, 8
ALTO_CONTROL = 38


def indice_tema() -> int:
    """0 si el tema activo es claro, 1 si es oscuro."""
    return OSCURO if ctk.get_appearance_mode() == "Dark" else CLARO


def actual(color: Color) -> str:
    """Color concreto para el tema activo (para widgets de Tk puro)."""
    return color[indice_tema()]


def mezclar(origen: str, destino: str, proporcion: float) -> str:
    """Interpola dos colores hexadecimales; 0 es el origen y 1 el destino."""
    pares = ((int(origen[i:i + 2], 16), int(destino[i:i + 2], 16)) for i in (1, 3, 5))
    return "#" + "".join(f"{round(a + (b - a) * proporcion):02x}" for a, b in pares)
