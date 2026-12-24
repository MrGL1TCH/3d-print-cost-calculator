"""Avisos breves que no interrumpen el trabajo."""

from __future__ import annotations

from collections.abc import Callable

import customtkinter as ctk

from ui import tema
from ui.animaciones import Animador
from ui.iconos import icono
from ui.widgets.ligeros import Etiqueta

MARGEN = 16
RECORRIDO = 70


class GestorAvisos:
    """Muestra un aviso a la vez arriba al centro, donde no tapa los botones."""

    def __init__(self, raiz: ctk.CTk, animador: Animador) -> None:
        self._raiz = raiz
        self._anim = animador
        self._actual: ctk.CTkFrame | None = None
        self._cierre: str | None = None

    def mostrar(self, mensaje: str, tipo: str = "exito",
                accion: tuple[str, Callable[[], None]] | None = None) -> None:
        """Muestra un mensaje.

        Args:
            mensaje: texto para el usuario.
            tipo: 'exito', 'info' o 'error'.
            accion: texto y función de un botón opcional.
        """
        self.cerrar()
        color = {"exito": tema.EXITO, "error": tema.PELIGRO}.get(tipo, tema.ACENTO_TEXTO)
        marco = ctk.CTkFrame(self._raiz, fg_color=tema.TARJETA, border_width=1, border_color=color,
                             corner_radius=tema.RADIO)
        Etiqueta(marco, text="", image=icono(tipo, color), width=20).pack(
            side="left", padx=(16, 8), pady=12)
        Etiqueta(marco, text=mensaje, font=tema.F_CUERPO, text_color=tema.TEXTO,
                 wraplength=360, justify="left").pack(side="left", padx=(0, 12), pady=12)
        if accion:
            texto, funcion = accion
            ctk.CTkButton(marco, text=texto, command=funcion, width=60, height=30,
                          font=tema.F_CUERPO_B, fg_color="transparent",
                          text_color=tema.ACENTO_TEXTO,
                          hover_color=tema.NEUTRO).pack(side="left")
        ctk.CTkButton(marco, text="✕", command=self.cerrar, width=30, height=30,
                      font=tema.F_CUERPO, fg_color="transparent", text_color=tema.TENUE,
                      hover_color=tema.NEUTRO).pack(side="left", padx=(0, 8))
        self._actual = marco
        marco.place(relx=0.5, y=-RECORRIDO, anchor="n")
        marco.lift()
        self._anim.animar("aviso", lambda t: marco.place_configure(
            y=round(-RECORRIDO + (RECORRIDO + MARGEN) * t)), 280)
        duracion = 9000 if tipo == "error" or accion else 4000
        self._cierre = self._raiz.after(duracion, self.cerrar)

    def cerrar(self) -> None:
        """Retira el aviso visible."""
        if self._cierre:
            self._raiz.after_cancel(self._cierre)
            self._cierre = None
        self._anim.cancelar("aviso")
        if self._actual:
            self._actual.destroy()
            self._actual = None
