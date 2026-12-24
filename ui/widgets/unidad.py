"""Entrada dividida: valor a la izquierda (75 %) y unidad a la derecha (25 %)."""

from __future__ import annotations

import math
from collections.abc import Callable

import customtkinter as ctk

from ui import tema
from ui.animaciones import Animador
from ui.categorias import Categoria
from ui.iconos import icono
from ui.widgets.ligeros import Marco
from ui.widgets.tooltip import Tooltip

PARTE_VALOR = 0.75
MARGEN = 4
DURACION_MS = 260
ANCHO_FRANJA, MARGEN_FRANJA = 3, 5


class EntradaConUnidad(ctk.CTkEntry):
    """Entrada cuyo texto no invade la parte reservada para la unidad."""

    def __init__(self, master, con_unidad: bool, **kwargs) -> None:
        self._con_unidad = con_unidad
        super().__init__(master, **kwargs)

    def _create_grid(self) -> None:
        super()._create_grid()
        if not self._con_unidad:
            return
        margen = round(self._apply_widget_scaling(self._corner_radius))
        borde = math.ceil(2 * self._get_widget_scaling())  # el del foco, para que el texto no salte
        self._entry.grid_forget()
        self._entry.place(x=margen, y=borde, relwidth=PARTE_VALOR, width=-margen - borde,
                          relheight=1, height=-2 * borde)


class SelectorUnidad(ctk.CTkLabel):
    """Bloque con la unidad; si hay varias, se cambia con clic, Enter, espacio o flechas.

    Lleva el color de la categoría del precio a la que pertenece el dato.
    """

    def __init__(self, entrada: EntradaConUnidad, texto: str, animador: Animador,
                 al_pulsar: Callable[[], None] | None = None) -> None:
        self._anim = animador
        self._elegible = al_pulsar is not None
        self._fondo = self._al_pasar = tema.NEUTRO
        self._franjas: list[Marco] = []
        super().__init__(
            entrada, text=self._con_espacio(texto), font=tema.F_AYUDA_B, text_color=tema.TEXTO,
            fg_color=self._fondo, bg_color=tema.CAMPO, border_color=self._fondo, border_width=2,
            corner_radius=tema.RADIO_CAMPO - 2, height=tema.ALTO_CONTROL - 2 * MARGEN,
            image=icono("cambiar", tema.TEXTO, 12) if self._elegible else None, compound="right")
        # El margen derecho sale de la propia parte de la unidad: la división queda en el 75 %.
        self.place(relx=1, x=-MARGEN, y=MARGEN, anchor="ne", relwidth=1 - PARTE_VALOR - 0.01)
        self.ayuda = Tooltip(self, "")
        if al_pulsar is None:
            return
        self.configure(cursor="hand2")
        self._label.configure(takefocus=1)
        self.bind("<Button-1>", lambda _e: al_pulsar(), add="+")
        self.bind("<Enter>", lambda _e: self._pintar(self._al_pasar), add="+")
        self.bind("<Leave>", lambda _e: self._pintar(self._fondo), add="+")
        self._label.bind("<FocusIn>", lambda _e: self.configure(border_color=tema.TEXTO), add="+")
        self._label.bind("<FocusOut>", lambda _e: self._pintar(self._fondo), add="+")
        for tecla in ("<Return>", "<space>", "<Up>", "<Down>"):
            self._label.bind(tecla, lambda _e: (al_pulsar(), "break")[1])

    def _create_grid(self) -> None:
        super()._create_grid()
        self._label.grid_configure(padx=0)  # deja a la unidad todo el ancho disponible

    def _con_espacio(self, texto: str) -> str:
        return f"{texto} " if self._elegible else texto

    def _pintar(self, fondo: tema.Color) -> None:
        con_foco = self.focus_get() is self._label
        self.configure(fg_color=fondo, border_color=tema.TEXTO if con_foco else fondo)

    def marcar(self, categorias: tuple[Categoria, ...]) -> None:
        """Aplica el color de la categoría; con varias, cada una ocupa un tramo de la franja."""
        una = categorias[0] if len(categorias) == 1 else None
        self._fondo = una.suave if una else tema.NEUTRO
        self._al_pasar = una.intenso if una else tema.NEUTRO_HOVER
        self._pintar(self._fondo)
        for franja in self._franjas:
            franja.destroy()
        self._franjas = []
        alto = (tema.ALTO_CONTROL - 2 * (MARGEN + MARGEN_FRANJA)) / max(1, len(categorias))
        for indice, categoria in enumerate(categorias):
            franja = Marco(self.master, ANCHO_FRANJA, round(alto), categoria.color)
            franja.place(relx=PARTE_VALOR + 0.01, x=0, y=MARGEN + MARGEN_FRANJA + round(alto * indice))
            self._franjas.append(franja)

    def mostrar(self, texto: str, animar: bool = False) -> None:
        """Cambia la unidad; con animación, la anterior sale por arriba y entra la nueva."""
        nuevo = self._con_espacio(texto)
        if not animar or self._anim.reducido or not self.winfo_ismapped():
            self._anim.cancelar(("unidad", self))
            self._reposar(nuevo)
            return
        self._label.grid_forget()

        def paso(t: float) -> None:
            saliendo = t < 0.5
            if not saliendo and self._label.cget("text") != nuevo:
                self.configure(text=nuevo)
            centro = 0.5 - 2 * t if saliendo else 1.5 - 2 * (t - 0.5)
            self._label.place(relx=0.5, rely=centro, anchor="center")

        self._anim.animar(("unidad", self), paso, DURACION_MS, lambda: self._reposar(nuevo))

    def _reposar(self, texto: str) -> None:
        self._label.place_forget()
        self.configure(text=texto)
        self._create_grid()
