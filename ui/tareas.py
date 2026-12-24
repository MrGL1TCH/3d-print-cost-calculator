"""Tareas en segundo plano que no congelan la ventana."""

from __future__ import annotations

import logging
import threading
import tkinter as tk
from collections.abc import Callable
from typing import Any

log = logging.getLogger(__name__)


def en_segundo_plano(raiz: tk.Misc, funcion: Callable[[], Any],
                     al_terminar: Callable[[Any], None],
                     al_fallar: Callable[[Exception], None]) -> None:
    """Ejecuta ``funcion`` en un hilo y entrega el resultado en el hilo de la interfaz."""
    salida: dict[str, Any] = {}

    def trabajar() -> None:
        try:
            salida["valor"] = funcion()
        except Exception as error:  # se informa al usuario desde al_fallar
            log.exception("Falló una tarea en segundo plano")
            salida["error"] = error

    hilo = threading.Thread(target=trabajar, daemon=True)
    hilo.start()

    def revisar() -> None:
        if hilo.is_alive():
            raiz.after(40, revisar)
        elif "error" in salida:
            al_fallar(salida["error"])
        else:
            al_terminar(salida["valor"])

    raiz.after(40, revisar)
