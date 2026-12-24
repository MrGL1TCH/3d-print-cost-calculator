"""Animaciones no bloqueantes basadas en after(), con opción de reducir movimiento."""

from __future__ import annotations

import ctypes
import logging
import sys
import time
import tkinter as tk
from collections.abc import Callable, Hashable

log = logging.getLogger(__name__)
FOTOGRAMA_MS = 16


def suavizar(t: float) -> float:
    """Curva ease-out cúbica."""
    return 1 - (1 - t) ** 3


def lineal(t: float) -> float:
    """Avance constante."""
    return t


def windows_reduce_movimiento() -> bool:
    """Consulta si Windows tiene desactivados los efectos de animación."""
    if sys.platform != "win32":
        return False
    activas = ctypes.c_int(1)
    SPI_GETCLIENTAREAANIMATION = 0x1042
    ctypes.windll.user32.SystemParametersInfoW(
        SPI_GETCLIENTAREAANIMATION, 0, ctypes.byref(activas), 0)
    return not activas.value


class Animador:
    """Ejecuta animaciones por clave: una nueva con la misma clave cancela la anterior."""

    def __init__(self, raiz: tk.Misc) -> None:
        self._raiz = raiz
        self._pendientes: dict[Hashable, str] = {}
        self.reducido = False

    def configurar(self, preferencia: str) -> None:
        """Aplica la preferencia: 'sistema', 'activadas' o 'reducidas'."""
        self.reducido = (preferencia == "reducidas"
                         or (preferencia == "sistema" and windows_reduce_movimiento()))

    def cancelar(self, clave: Hashable) -> None:
        """Detiene la animación indicada, si existe."""
        identificador = self._pendientes.pop(clave, None)
        if identificador:
            self._raiz.after_cancel(identificador)

    def cancelar_todo(self) -> None:
        """Detiene todas las animaciones (al cerrar la ventana)."""
        for clave in list(self._pendientes):
            self.cancelar(clave)

    def animar(self, clave: Hashable, paso: Callable[[float], None], duracion_ms: int = 250,
               al_terminar: Callable[[], None] | None = None,
               curva: Callable[[float], float] = suavizar) -> None:
        """Llama a ``paso`` con valores de 0 a 1 durante la duración indicada.

        Con movimiento reducido se aplica directamente el estado final.
        """
        self.cancelar(clave)
        inicio = time.perf_counter()

        def fotograma() -> None:
            self._pendientes.pop(clave, None)
            avance = 1.0 if self.reducido else min(
                1.0, (time.perf_counter() - inicio) * 1000 / duracion_ms)
            try:
                paso(1.0 if avance >= 1 else curva(avance))
                if avance >= 1:
                    if al_terminar:
                        al_terminar()
                elif clave not in self._pendientes:
                    self._pendientes[clave] = self._raiz.after(FOTOGRAMA_MS, fotograma)
            except tk.TclError:
                log.debug("Animación %s cancelada: el widget ya no existe", clave)

        fotograma()
