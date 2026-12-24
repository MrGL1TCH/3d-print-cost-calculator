"""Selector de dos o más opciones siempre visibles."""

from __future__ import annotations

from collections.abc import Callable

import customtkinter as ctk

from ui import tema
from ui.animaciones import Animador
from ui.widgets.botones import Boton


class Conmutador(ctk.CTkFrame):
    """Grupo de botones con uno activo; se recorre con Tab y se activa con Enter o espacio."""

    def __init__(self, master, opciones: dict[str, str], al_elegir: Callable[[str], None],
                 animador: Animador, ancho: int = 92) -> None:
        super().__init__(master, fg_color=tema.NEUTRO, corner_radius=tema.RADIO_CAMPO)
        self._botones: dict[str, Boton] = {}
        for indice, (clave, texto) in enumerate(opciones.items()):
            boton = Boton(self, texto, lambda c=clave: al_elegir(c), animador, "segmento",
                          width=ancho, height=tema.ALTO_CONTROL - 6,
                          corner_radius=tema.RADIO_CAMPO - 2, bg_color=tema.NEUTRO)
            boton.grid(row=0, column=indice, padx=(3 if indice == 0 else 0, 3), pady=3)
            self._botones[clave] = boton

    def elegir(self, clave: str) -> None:
        """Marca la opción activa sin avisar."""
        for nombre, boton in self._botones.items():
            boton.cambiar_variante("segmento_activo" if nombre == clave else "segmento")
