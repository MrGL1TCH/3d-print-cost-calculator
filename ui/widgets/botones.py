"""Botón con variantes, transición de color, pulso y foco por teclado."""

from __future__ import annotations

import math
from collections.abc import Callable

import customtkinter as ctk

from ui import tema
from ui.animaciones import Animador, lineal
from ui.iconos import icono
from ui.tema import Color

# variante -> (fondo, fondo al pasar el cursor, texto)
VARIANTES: dict[str, tuple[Color, Color, Color]] = {
    "primario": (tema.ACENTO, tema.ACENTO_HOVER, tema.SOBRE_ACENTO),
    "secundario": (tema.NEUTRO, tema.NEUTRO_HOVER, tema.TEXTO),
    "peligro": (tema.PELIGRO_SUAVE, tema.NEUTRO_HOVER, tema.PELIGRO),
    "nav": (tema.LATERAL, tema.NAV_HOVER, tema.NAV_TEXTO),
    "nav_activo": (tema.NAV_ACTIVO, tema.NAV_ACTIVO, tema.NAV_ACTIVO_TEXTO),
    "enlace": (tema.FONDO, tema.NEUTRO, tema.ACENTO_TEXTO),
    "segmento": (tema.NEUTRO, tema.NEUTRO_HOVER, tema.TENUE),
    "segmento_activo": (tema.ACENTO_SELECCION, tema.ACENTO_SELECCION, tema.TEXTO),
    "discreto": (tema.TARJETA, tema.NEUTRO, tema.ACENTO_TEXTO),
}


class Boton(ctk.CTkButton):
    """Botón de la aplicación."""

    def __init__(self, master, texto: str, comando: Callable[[], object], animador: Animador,
                 variante: str = "secundario", nombre_icono: str | None = None, **kwargs) -> None:
        self._anim = animador
        self._icono = nombre_icono
        self._encima = False
        fondo, _, color_texto = VARIANTES[variante]
        self._variante = variante
        opciones = dict(height=tema.ALTO_CONTROL, corner_radius=tema.RADIO_CAMPO,
                        font=tema.F_CUERPO_B, border_width=2)
        opciones.update(kwargs)
        super().__init__(
            master, text=texto, command=comando, hover=False, fg_color=fondo, border_color=fondo,
            text_color=color_texto, text_color_disabled=tema.TENUE,
            image=icono(nombre_icono, color_texto) if nombre_icono else None, **opciones)
        self.bind("<Enter>", lambda _e: self._transicion(True), add="+")
        self.bind("<Leave>", lambda _e: self._transicion(False), add="+")
        self._canvas.configure(takefocus=1)
        self._canvas.bind("<FocusIn>", lambda _e: self._pintar(self._destino()), add="+")
        self._canvas.bind("<FocusOut>", lambda _e: self._pintar(self._destino()), add="+")
        for tecla in ("<Return>", "<space>"):
            self._canvas.bind(tecla, self._activar_con_teclado, add="+")

    def _activar_con_teclado(self, _evento) -> str:
        self.invoke()
        return "break"  # evita que un diálogo interprete también la tecla Enter

    def _destino(self) -> Color:
        fondo, encima, _ = VARIANTES[self._variante]
        return encima if self._encima else fondo

    def _tiene_foco(self) -> bool:
        return self.focus_get() is self._canvas

    def _pintar(self, color: str | Color) -> None:
        foco = tema.NAV_FOCO if self._variante.startswith("nav") else tema.TEXTO
        borde = foco if self._tiene_foco() else color
        self.configure(fg_color=color, border_color=borde)

    def _transicion(self, encima: bool) -> None:
        if self.cget("state") == "disabled" or encima == self._encima:
            return
        origen = self.cget("fg_color")
        origen = origen if isinstance(origen, str) else tema.actual(origen)
        self._encima = encima
        destino = self._destino()
        self._anim.animar(
            ("color", self),
            lambda t: self._pintar(tema.mezclar(origen, tema.actual(destino), t)),
            160, lambda: self._pintar(destino))

    def cambiar_variante(self, variante: str) -> None:
        """Cambia el estilo, por ejemplo al activar una sección del menú."""
        self._anim.cancelar(("color", self))
        self._variante = variante
        color_texto = VARIANTES[variante][2]
        self.configure(text_color=color_texto)
        if self._icono:
            self.configure(image=icono(self._icono, color_texto))
        self._pintar(self._destino())

    def pulsar(self, veces: int = 3) -> None:
        """Late suavemente para señalar una acción pendiente."""
        if self._anim.reducido or self._encima:
            return
        base = VARIANTES[self._variante][0]

        def paso(t: float) -> None:
            onda = (1 - math.cos(t * veces * 2 * math.pi)) / 2
            self._pintar(tema.mezclar(tema.actual(base), tema.actual(tema.ACENTO_PULSO), onda))

        self._anim.animar(("color", self), paso, 700 * veces,
                          lambda: self._pintar(self._destino()), lineal)

    def detener_pulso(self) -> None:
        """Vuelve al color normal."""
        self._anim.cancelar(("color", self))
        self._pintar(self._destino())
