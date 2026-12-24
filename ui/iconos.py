"""Iconos vectoriales tomados de la fuente de iconos de Windows."""

from __future__ import annotations

import os
import weakref
from functools import lru_cache
from pathlib import Path

import customtkinter as ctk
from PIL import Image, ImageDraw, ImageFont

from ui.tema import Color

GLIFOS = {
    "calcular": "\uE8EF", "historial": "\uE81C", "ajustes": "\uE713", "guardar": "\uE74E",
    "exportar": "\uEDE1", "copiar": "\uE8C8", "eliminar": "\uE74D", "nuevo": "\uE710",
    "editar": "\uE70F", "sol": "\uE706", "luna": "\uE708", "info": "\uE946",
    "error": "\uE7BA", "exito": "\uE73E", "carpeta": "\uE8B7", "etiqueta": "\uE8EC",
    "rayo": "\uE945", "reloj": "\uE823", "material": "\uE7B8", "impresora": "\uE749",
    "dinero": "\uE8C7", "buscar": "\uE721", "perfil": "\uE9E9", "abrir": "\uE8E5",
    "notas": "\uE70B", "grafico": "\uE9D9", "teclado": "\uE765", "plantilla": "\uE8C8",
    "cambiar": "\uE8AB", "paleta": "\uE790", "menu": "\uE700",
    "bajar": "\uE70D", "subir": "\uE70E",
}
_ESCALA = 4


@lru_cache(maxsize=1)
def _ruta_fuente() -> Path | None:
    carpeta = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    return next((carpeta / f for f in ("SegoeIcons.ttf", "segmdl2.ttf")
                 if (carpeta / f).exists()), None)


def _dibujar(glifo: str, tam: int, color: str) -> Image.Image:
    lado = tam * _ESCALA
    imagen = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    fuente = ImageFont.truetype(str(_ruta_fuente()), int(lado * 0.92))
    ImageDraw.Draw(imagen).text((lado / 2, lado / 2), glifo, font=fuente, fill=color, anchor="mm")
    return imagen


@lru_cache(maxsize=256)
def _imagen(nombre: str, tam: int, color: str) -> Image.Image:
    return _dibujar(GLIFOS[nombre], tam, color)


# Iconos en uso y con qué se crearon, para repintarlos si cambia el tema.
_en_uso: weakref.WeakKeyDictionary[ctk.CTkImage, tuple[str, int, Color, tuple[str, str]]] = (
    weakref.WeakKeyDictionary())


def icono(nombre: str, color: Color, tam: int = 18) -> ctk.CTkImage | None:
    """Crea un icono; devuelve None si el sistema no tiene la fuente (la app sigue con texto)."""
    if _ruta_fuente() is None:
        return None
    claro, oscuro = color[0], color[1]
    imagen = ctk.CTkImage(light_image=_imagen(nombre, tam, claro),
                          dark_image=_imagen(nombre, tam, oscuro), size=(tam, tam))
    _en_uso[imagen] = (nombre, tam, color, (claro, oscuro))
    return imagen


def actualizar_iconos() -> None:
    """Repinta los iconos cuyo color es distinto en el tema activo."""
    for imagen, (nombre, tam, color, anterior) in list(_en_uso.items()):
        claro, oscuro = color[0], color[1]
        if (claro, oscuro) != anterior:
            _en_uso[imagen] = (nombre, tam, color, (claro, oscuro))
            imagen.configure(light_image=_imagen(nombre, tam, claro),
                             dark_image=_imagen(nombre, tam, oscuro))
