"""Fundido entre pantallas: tapa el contenido mientras se dibuja lo nuevo y se desvanece."""

from __future__ import annotations

import ctypes
import logging
import sys
import time
import tkinter as tk
from collections.abc import Callable

from ui.animaciones import Animador, lineal

log = logging.getLogger(__name__)
FUNDIDO_MS = 100
RONDAS_ACOMODO = 6
RONDAS_TRANQUILAS = 2  # rondas seguidas sin trabajo para dar el dibujo por terminado
RONDA_RAPIDA_S = 0.020  # el reloj de Windows avanza de 15 en 15 ms
RONDA_PESADA_S = 0.035
ESPERA_MAXIMA_S = 0.6

_WS_POPUP = 0x80000000
_EX_CAPAS, _EX_TRASPASA, _EX_HERRAMIENTA, _EX_SIN_FOCO = 0x80000, 0x20, 0x80, 0x8000000
_ULW_ALPHA, _SRCCOPY, _MOSTRAR_SIN_FOCO = 0x2, 0x00CC0020, 4
_PINTAR_YA, _CON_HIJOS = 0x100, 0x80
_MANEJADOR, _ENTERO, _SIN_SIGNO = ctypes.c_void_p, ctypes.c_int, ctypes.c_uint


class _Par(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class _Mezcla(ctypes.Structure):
    _fields_ = [("op", ctypes.c_ubyte), ("banderas", ctypes.c_ubyte),
                ("alfa", ctypes.c_ubyte), ("formato", ctypes.c_ubyte)]


class _Velo:
    """Ventana nativa con una imagen de la app; no recibe foco ni clics.

    Se usa la API de Windows y no un ``Toplevel`` porque aquí la imagen aparece junto con la
    ventana; en Tk se vería vacía un instante, que es justo lo que se quiere evitar.
    """

    def __init__(self, raiz: tk.Tk, zona: tk.Misc) -> None:
        self._u, self._g = _bibliotecas()
        self._ventana = self._memoria = self._mapa = None
        ancho, alto = zona.winfo_width(), zona.winfo_height()
        origen = raiz.winfo_id()
        dc = self._u.GetDC(origen)
        try:
            self._memoria = self._g.CreateCompatibleDC(dc)
            self._mapa = self._g.CreateCompatibleBitmap(dc, ancho, alto)
            self._anterior = self._g.SelectObject(self._memoria, self._mapa)
            copiado = self._g.BitBlt(
                self._memoria, 0, 0, ancho, alto, dc, zona.winfo_rootx() - raiz.winfo_rootx(),
                zona.winfo_rooty() - raiz.winfo_rooty(), _SRCCOPY)
        finally:
            self._u.ReleaseDC(origen, dc)
        self._tamano = _Par(ancho, alto)
        self._ventana = self._u.CreateWindowExW(
            _EX_CAPAS | _EX_TRASPASA | _EX_HERRAMIENTA | _EX_SIN_FOCO, "Static", None, _WS_POPUP,
            zona.winfo_rootx(), zona.winfo_rooty(), ancho, alto, int(raiz.wm_frame(), 16),
            None, None, None)
        if not (copiado and self._ventana and self.opacidad(1.0)):
            self.quitar()
            raise OSError("Windows no pudo crear el velo")
        self._u.ShowWindow(self._ventana, _MOSTRAR_SIN_FOCO)

    def opacidad(self, valor: float) -> bool:
        """Cambia la opacidad, de 0 a 1."""
        mezcla = _Mezcla(0, 0, max(0, min(255, round(valor * 255))), 0)
        return bool(self._u.UpdateLayeredWindow(
            self._ventana, None, None, ctypes.byref(self._tamano), self._memoria,
            ctypes.byref(_Par(0, 0)), 0, ctypes.byref(mezcla), _ULW_ALPHA))

    def pintar_pendiente(self, raiz: tk.Tk) -> None:
        """Hace que Windows entregue ya los repintados que tenía en espera."""
        self._u.RedrawWindow(raiz.winfo_id(), None, None, _PINTAR_YA | _CON_HIJOS)

    def quitar(self) -> None:
        """Libera la ventana y la imagen; se puede llamar más de una vez."""
        if self._ventana:
            self._u.DestroyWindow(self._ventana)
        if self._memoria:
            self._g.SelectObject(self._memoria, self._anterior)
            self._g.DeleteObject(self._mapa)
            self._g.DeleteDC(self._memoria)
        self._ventana = self._memoria = self._mapa = None


def _bibliotecas():
    """Carga las funciones de Windows con sus tipos, necesarios en 64 bits."""
    u, g = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
    firmas = (
        (u.GetDC, _MANEJADOR, [_MANEJADOR]),
        (u.ReleaseDC, _ENTERO, [_MANEJADOR] * 2),
        (u.CreateWindowExW, _MANEJADOR, [_SIN_SIGNO, ctypes.c_wchar_p, ctypes.c_wchar_p,
                                         _SIN_SIGNO, *[_ENTERO] * 4, *[_MANEJADOR] * 4]),
        (u.ShowWindow, _ENTERO, [_MANEJADOR, _ENTERO]),
        (u.DestroyWindow, _ENTERO, [_MANEJADOR]),
        (u.UpdateLayeredWindow, _ENTERO,
         [*[_MANEJADOR] * 6, _SIN_SIGNO, _MANEJADOR, _SIN_SIGNO]),
        (u.RedrawWindow, _ENTERO, [*[_MANEJADOR] * 3, _SIN_SIGNO]),
        (g.CreateCompatibleDC, _MANEJADOR, [_MANEJADOR]),
        (g.DeleteDC, _ENTERO, [_MANEJADOR]),
        (g.CreateCompatibleBitmap, _MANEJADOR, [_MANEJADOR, _ENTERO, _ENTERO]),
        (g.SelectObject, _MANEJADOR, [_MANEJADOR] * 2),
        (g.DeleteObject, _ENTERO, [_MANEJADOR]),
        (g.BitBlt, _ENTERO,
         [_MANEJADOR, *[_ENTERO] * 4, _MANEJADOR, *[_ENTERO] * 2, _SIN_SIGNO]),
    )
    for funcion, resultado, argumentos in firmas:
        funcion.restype, funcion.argtypes = resultado, argumentos
    return u, g


class Transicion:
    """Aplica cambios grandes de la interfaz con un fundido."""

    def __init__(self, raiz: tk.Tk, animador: Animador) -> None:
        self._raiz, self._anim = raiz, animador
        self._velo: _Velo | None = None
        self._espera: str | None = None
        self._limite = 0.0

    def terminar(self) -> None:
        """Quita el velo de inmediato."""
        if self._espera:
            self._raiz.after_cancel(self._espera)
            self._espera = None
        self._anim.cancelar("velo")
        if self._velo:
            self._velo.quitar()
            self._velo = None

    def ejecutar(self, zona: tk.Misc, cambio: Callable[[], None]) -> None:
        """Hace el cambio al momento y muestra el resultado con un fundido sobre ``zona``.

        Con movimiento reducido el velo se retira sin fundido. Si no se puede crear, el
        cambio se aplica igual, sin transición.
        """
        self.terminar()
        if sys.platform == "win32" and zona.winfo_viewable() and zona.winfo_width() > 1:
            try:
                self._velo = _Velo(self._raiz, zona)
            except (OSError, AttributeError, ValueError, tk.TclError):
                log.warning("Transición no disponible", exc_info=True)
        try:
            cambio()
        except BaseException:
            self.terminar()
            raise
        if self._velo:
            self._limite = time.perf_counter() + ESPERA_MAXIMA_S
            self._esperar_acomodo(RONDAS_ACOMODO)

    def _ronda(self, al_terminar: Callable[[float], None]) -> None:
        """Deja trabajar a Tk y comunica cuántos segundos estuvo ocupado."""
        inicio = time.perf_counter()

        def medir() -> None:
            self._espera = None
            if time.perf_counter() > self._limite:
                self._desvanecer()
            else:
                al_terminar(time.perf_counter() - inicio)

        def al_quedar_libre() -> None:
            self._espera = self._raiz.after(1, medir)

        # after() solo no basta: Tk atiende los temporizadores antes que los dibujos en espera.
        self._espera = self._raiz.after_idle(al_quedar_libre)

    def _esperar_acomodo(self, faltan: int, hubo_trabajo: bool = False) -> None:
        """Primera parte: Tk recoloca los controles a su ritmo, sin bloquear la app de un tirón.

        El cambio baja contenedor por contenedor, así que las primeras rondas pueden ser rápidas
        aunque falte lo pesado; por eso se espera a verlo pasar o a completar las rondas.
        """
        def siguiente(duracion: float) -> None:
            if not faltan or (hubo_trabajo and duracion < RONDA_RAPIDA_S):
                self._esperar_pintado(0)
            else:
                self._esperar_acomodo(faltan - 1, hubo_trabajo or duracion > RONDA_PESADA_S)

        self._ronda(siguiente)

    def _esperar_pintado(self, tranquilas: int) -> None:
        """Segunda parte: remata lo pendiente y quita el velo cuando ya no queda nada."""
        if tranquilas >= RONDAS_TRANQUILAS:
            self._desvanecer()
            return
        if self._velo and tranquilas % 2 == 0:
            self._velo.pintar_pendiente(self._raiz)
        else:
            self._raiz.update_idletasks()
        self._ronda(lambda duracion: self._esperar_pintado(
            tranquilas + 1 if duracion < RONDA_RAPIDA_S else 0))

    def _desvanecer(self) -> None:

        def paso(t: float) -> None:
            if self._velo:
                self._velo.opacidad(1 - t)

        self._anim.animar("velo", paso, FUNDIDO_MS, self.terminar, lineal)
