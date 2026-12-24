"""Zona que se abre y se cierra con un deslizamiento."""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable

from ui.animaciones import Animador
from ui.widgets.botones import Boton
from ui.widgets.ligeros import Marco

DURACION_MS = 250
DESPLAZAMIENTO = 24
ESPERA_DIBUJO_MS = 10
ESPERA_PREPARAR_MS = 200


class Plegable(Marco):
    """Contenedor cuyo ``contenido`` se crea una sola vez y solo se muestra u oculta.

    Durante la animación el contenido se recorta con ``place``; al terminar vuelve a
    ``pack`` para que la altura siga a lo que haya dentro (por ejemplo, un mensaje de error).
    """

    def __init__(self, master, animador: Animador, abierto: bool = False) -> None:
        super().__init__(master, 1, 1)
        self._anim = animador
        self.abierto = abierto
        self._inicio: str | None = None
        self.contenido = Marco(self)
        self._reposar()

    def _altura(self, pixeles: int) -> None:
        # En píxeles reales: el configure de customtkinter aplicaría otra vez la escala.
        tk.Frame.configure(self, height=max(1, pixeles))

    def _reposar(self) -> None:
        tk.Place.place_forget(self.contenido)
        if self.abierto:
            self.pack_propagate(True)
            self.contenido.pack(fill="x")
        else:
            self.contenido.pack_forget()
            self.pack_propagate(False)
            self._altura(1)

    def preparar(self) -> None:
        """Dibuja el contenido sin mostrarlo, para que la primera apertura sea inmediata."""
        if self.abierto or self._anim.reducido:
            return
        tk.Place.place_configure(self.contenido, x=0, y=1, relwidth=1)
        self.after(ESPERA_PREPARAR_MS, lambda: None if self.abierto else self._reposar())

    def mostrar(self, abierto: bool, animar: bool = True,
                al_terminar: Callable[[], None] | None = None) -> None:
        """Abre o cierra la zona; los valores escritos dentro se conservan."""
        clave = ("plegable", self)
        self._anim.cancelar(clave)
        if self._inicio:
            self.after_cancel(self._inicio)
            self._inicio = None
        cambia = abierto != self.abierto
        self.abierto = abierto

        def terminar() -> None:
            self._reposar()
            if al_terminar:
                al_terminar()

        if not (animar and cambia and self.winfo_ismapped()) or self._anim.reducido:
            terminar()
            return
        self.contenido.update_idletasks()
        origen = self.winfo_height()
        total = self.contenido.winfo_reqheight()
        destino = total if abierto else 1
        self.pack_propagate(False)
        self.contenido.pack_forget()

        def paso(t: float) -> None:
            self._altura(round(origen + (destino - origen) * t))
            visible = t if abierto else 1 - t
            tk.Place.place_configure(self.contenido, x=0, relwidth=1, height=total,
                                     y=-round(DESPLAZAMIENTO * (1 - visible)))

        def empezar() -> None:
            self._inicio = None
            self._anim.animar(clave, paso, DURACION_MS, terminar)

        # Primero se dibuja el contenido y después corre el tiempo; si no, la animación se saltaría.
        paso(0.0)
        self._inicio = self.after(ESPERA_DIBUJO_MS, empezar)


class BotonPlegable(Boton):
    """Botón que abre y cierra una zona e indica su estado con texto y flecha."""

    def __init__(self, master, textos: tuple[str, str], zona: Plegable, animador: Animador,
                 variante: str = "discreto", **kwargs) -> None:
        self._textos, self._zona = textos, zona
        super().__init__(master, "", self.alternar, animador, variante, "bajar", **kwargs)
        self.reflejar()

    def alternar(self) -> None:
        """Cambia entre abierta y cerrada."""
        self._zona.mostrar(not self._zona.abierto)
        self.reflejar()

    def reflejar(self) -> None:
        """Actualiza el texto y la flecha según el estado de la zona."""
        self._icono = "subir" if self._zona.abierto else "bajar"
        self.configure(text=self._textos[self._zona.abierto])
        self.cambiar_variante(self._variante)
