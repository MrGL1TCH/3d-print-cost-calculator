"""Ajuste de repintado: evita trabajo repetido de Windows al cambiar el tamaño."""

from __future__ import annotations

import ctypes
import logging
import sys
import tkinter as tk

log = logging.getLogger(__name__)
GCL_STYLE = -26
CS_VREDRAW, CS_HREDRAW = 0x1, 0x2


def evitar_repintado_total(raiz: tk.Tk) -> None:
    """Pide a Windows que al cambiar el tamaño repinte solo lo que queda al descubierto.

    Tk registra sus ventanas con CS_HREDRAW y CS_VREDRAW: cada píxel que se mueve el borde
    invalida todos los controles, aunque no cambien. Tk ya redibuja por su cuenta los que sí
    cambian de tamaño, así que esos estilos sobran. Solo afecta a las ventanas de esta app.
    """
    if sys.platform != "win32":
        return
    try:
        usuario = ctypes.WinDLL("user32", use_last_error=True)
        leer = getattr(usuario, "GetClassLongPtrW", usuario.GetClassLongW)
        escribir = getattr(usuario, "SetClassLongPtrW", usuario.SetClassLongW)
        leer.argtypes, leer.restype = [ctypes.c_void_p, ctypes.c_int], ctypes.c_size_t
        escribir.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_size_t]
        escribir.restype = ctypes.c_size_t
        for ventana in (int(raiz.wm_frame(), 16), raiz.winfo_id()):  # el marco y su contenido
            estilo = leer(ventana, GCL_STYLE)
            escribir(ventana, GCL_STYLE, estilo & ~(CS_VREDRAW | CS_HREDRAW))
    except (OSError, AttributeError, ValueError, tk.TclError):
        log.warning("No se pudo optimizar el repintado; la app funciona igual.", exc_info=True)
