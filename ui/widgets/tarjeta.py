"""Panel agrupador con título e icono."""

from __future__ import annotations

import customtkinter as ctk

from ui import tema
from ui.animaciones import Animador
from ui.iconos import icono
from ui.widgets.ligeros import Etiqueta, Marco


class Tarjeta(ctk.CTkFrame):
    """Tarjeta con borde que se ilumina suavemente al pasar el cursor."""

    def __init__(self, master, titulo: str, nombre_icono: str, animador: Animador) -> None:
        super().__init__(master, fg_color=tema.TARJETA, corner_radius=tema.RADIO,
                         border_width=1, border_color=tema.BORDE)
        self._anim = animador
        self._encima = False
        self.grid_columnconfigure(0, weight=1)
        self.cabecera = Marco(self)
        self.cabecera.grid(row=0, column=0, sticky="ew", padx=tema.E2, pady=(12, 4))
        self.cabecera.grid_columnconfigure(0, weight=1)
        Etiqueta(self.cabecera, text=f"  {titulo}", font=tema.F_SUBTITULO, anchor="w",
                 text_color=tema.TEXTO, compound="left",
                 image=icono(nombre_icono, tema.ACENTO_TEXTO)).grid(row=0, column=0, sticky="w")
        self.cuerpo = Marco(self)
        self.cuerpo.grid(row=1, column=0, sticky="nsew", padx=tema.E2, pady=(0, tema.E2))
        self.bind("<Enter>", lambda _e: self._borde(True), add="+")
        self.bind("<Leave>", self._al_salir, add="+")

    def _al_salir(self, _evento) -> None:
        x, y = self.winfo_pointerxy()
        dentro = (0 <= x - self.winfo_rootx() < self.winfo_width()
                  and 0 <= y - self.winfo_rooty() < self.winfo_height())
        self._borde(dentro)

    def _borde(self, encima: bool) -> None:
        if encima == self._encima:
            return
        self._encima = encima
        origen, destino = ((tema.BORDE, tema.ACENTO_TEXTO) if encima
                           else (tema.ACENTO_TEXTO, tema.BORDE))
        self._anim.animar(
            ("borde", self),
            lambda t: self.configure(
                border_color=tema.mezclar(tema.actual(origen), tema.actual(destino), t)),
            200, lambda: self.configure(border_color=destino))
