"""Marcos y etiquetas sin lienzo propio, para que la ventana se redibuje rápido.

Los equivalentes de customtkinter añaden un ``Canvas`` a cada marco y etiqueta aunque sean
transparentes, y lo vuelven a dibujar cada vez que cambian de tamaño. Estos usan un solo
widget de Tk, pero siguen el tema y la escala de pantalla igual que los demás.
"""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from tkinter import font as tkfont

import customtkinter as ctk
from customtkinter.windows.widgets.appearance_mode import CTkAppearanceModeBaseClass
from customtkinter.windows.widgets.core_widget_classes import CTkBaseClass
from customtkinter.windows.widgets.scaling import CTkScalingBaseClass

from ui import tema

ALTO_ETIQUETA = 28
_interlineados: dict[tuple, int] = {}


def sin_repintado_forzado(widget: ctk.CTkBaseClass) -> None:
    """Evita que un widget repinte toda la ventana cada vez que se dibuja.

    La barra de desplazamiento y los desplegables de customtkinter llaman a
    ``update_idletasks`` en cada dibujo. Eso obliga a procesar al momento todo lo pendiente,
    una vez por cada paso de la rueda, en lugar de una sola vez al quedar libre la ventana.
    """
    widget._canvas.update_idletasks = lambda: None


def barra_discreta(barra: ctk.CTkScrollbar, fondo: tema.Color) -> Callable[[str, str], None]:
    """Función para ``yscrollcommand`` que disimula la barra si todo cabe en pantalla.

    Se pinta del color del fondo en vez de quitarla: así el contenido no cambia de ancho.
    """
    visible = True

    def mover(inicio: str, fin: str) -> None:
        nonlocal visible
        hace_falta = float(inicio) > 0 or float(fin) < 1
        if hace_falta != visible:
            visible = hace_falta
            barra.configure(button_color=tema.BORDE_CAMPO if visible else fondo,
                            button_hover_color=tema.TENUE if visible else fondo)
        barra.set(inicio, fin)

    return mover


class _Ligero(CTkAppearanceModeBaseClass, CTkScalingBaseClass):
    """Tema, escala y colocación compartidos por los widgets ligeros."""

    _detect_color_of_master = CTkBaseClass._detect_color_of_master

    def _iniciar(self, color: tema.Color | None) -> None:
        CTkAppearanceModeBaseClass.__init__(self)
        CTkScalingBaseClass.__init__(self, scaling_type="widget")
        self._fondo = color or self._detect_color_of_master()
        self._colocacion: tuple | None = None

    def cget(self, clave: str):
        """Lee una opción; el fondo se devuelve con sus dos colores (claro, oscuro)."""
        if clave in ("bg", "background", "bg_color", "fg_color"):
            return self._fondo  # así los widgets que contiene también cambian con el tema
        return super().cget(clave)

    def _colocar(self, metodo, opciones: dict):
        self._colocacion = (metodo, opciones)
        return metodo(self, **self._apply_argument_scaling(opciones))

    def pack(self, **opciones):
        """Como ``pack`` de Tk, con márgenes escalados."""
        return self._colocar(tk.Pack.pack_configure, opciones)

    def grid(self, **opciones):
        """Como ``grid`` de Tk, con márgenes escalados."""
        return self._colocar(tk.Grid.grid_configure, opciones)

    def place(self, **opciones):
        """Como ``place`` de Tk, con posición escalada."""
        return self._colocar(tk.Place.place_configure, opciones)

    def _set_scaling(self, escala_widget, escala_ventana) -> None:
        super()._set_scaling(escala_widget, escala_ventana)
        self._aplicar_medidas()
        if self._colocacion and self.winfo_manager():
            metodo, opciones = self._colocacion
            metodo(self, **self._apply_argument_scaling(opciones))

    def _set_appearance_mode(self, modo: str) -> None:
        super()._set_appearance_mode(modo)
        self._aplicar_colores()

    def _aplicar_medidas(self) -> None:
        raise NotImplementedError

    def _aplicar_colores(self) -> None:
        raise NotImplementedError

    def _liberar(self) -> None:
        CTkAppearanceModeBaseClass.destroy(self)
        CTkScalingBaseClass.destroy(self)


class Marco(_Ligero, tk.Frame):
    """Contenedor del color de lo que tiene detrás."""

    def __init__(self, master, ancho: int = 0, alto: int = 0,
                 color: tema.Color | None = None) -> None:
        tk.Frame.__init__(self, master, bd=0, highlightthickness=0)
        self._ancho, self._alto = ancho, alto
        self._iniciar(color)
        self._aplicar_medidas()
        self._aplicar_colores()

    def _aplicar_medidas(self) -> None:
        tk.Frame.configure(self, width=self._apply_widget_scaling(self._ancho),
                           height=self._apply_widget_scaling(self._alto))

    def _aplicar_colores(self) -> None:
        tk.Frame.configure(self, bg=self._apply_appearance_mode(self._fondo))

    def colorear(self, color: tema.Color) -> None:
        """Cambia el fondo."""
        if color != self._fondo:
            self._fondo = color
            self._aplicar_colores()

    def destroy(self) -> None:
        """Elimina el marco y su contenido."""
        tk.Frame.destroy(self)
        self._liberar()


class Etiqueta(_Ligero, tk.Label):
    """Texto o icono sin fondo propio; acepta los mismos nombres de opciones que CTkLabel."""

    def __init__(self, master, text: str = "", font: tuple = tema.F_CUERPO,
                 text_color: tema.Color | str = tema.TEXTO, height: int | None = None,
                 width: int = 0, wraplength: int = 0, image: ctk.CTkImage | None = None,
                 lineas: int = 0, **opciones) -> None:
        # ``lineas`` reserva una altura fija para que el resto no salte al cambiar el texto.
        tk.Label.__init__(self, master, text=text, bd=0, highlightthickness=0, padx=0, pady=0,
                          height=lineas, **opciones)
        self._fuente, self._color, self._imagen = font, text_color, image
        self._ancho, self._ajuste, self._lineas = width, wraplength, lineas
        self._alto = height if height is not None else 0 if wraplength else ALTO_ETIQUETA
        self._iniciar(None)
        if image:
            image.add_configure_callback(self._aplicar_imagen)
        self._aplicar_medidas()
        self._aplicar_colores()

    def _interlineado(self, fuente: tuple) -> int:
        if fuente not in _interlineados:
            _interlineados[fuente] = tkfont.Font(self, font=fuente).metrics("linespace")
        return _interlineados[fuente]

    def _aplicar_medidas(self) -> None:
        fuente = self._apply_font_scaling(self._fuente)
        alto = self._apply_widget_scaling(self._alto)
        opciones = {"font": fuente, "wraplength": self._apply_widget_scaling(self._ajuste)}
        if self._imagen and not self["text"]:
            opciones |= {"width": self._apply_widget_scaling(self._ancho), "height": alto}
        elif not self._lineas:
            # En una etiqueta de texto Tk mide el alto en líneas: los píxeles van como margen.
            opciones["pady"] = max(0, (alto - self._interlineado(fuente)) // 2)
        tk.Label.configure(self, **opciones)
        self._aplicar_imagen()

    def _aplicar_imagen(self) -> None:
        if self._imagen:
            tk.Label.configure(self, image=self._imagen.create_scaled_photo_image(
                self._get_widget_scaling(), self._get_appearance_mode()))

    def _aplicar_colores(self) -> None:
        tk.Label.configure(self, bg=self._apply_appearance_mode(self._fondo),
                           fg=self._apply_appearance_mode(self._color))
        self._aplicar_imagen()

    def configure(self, **opciones) -> None:
        """Cambia texto, color, fuente o ajuste de línea."""
        if "text_color" in opciones:
            self._color = opciones.pop("text_color")
            tk.Label.configure(self, fg=self._apply_appearance_mode(self._color))
        if "wraplength" in opciones:
            self._ajuste = opciones.pop("wraplength")
            opciones["wraplength"] = self._apply_widget_scaling(self._ajuste)
        if "font" in opciones:
            self._fuente = opciones.pop("font")
            self._aplicar_medidas()
        if opciones:
            tk.Label.configure(self, **opciones)

    def destroy(self) -> None:
        """Elimina la etiqueta."""
        if self._imagen:
            self._imagen.remove_configure_callback(self._aplicar_imagen)
            self._imagen = None
        tk.Label.destroy(self)
        self._liberar()


class ZonaDesplazable(ctk.CTkScrollableFrame):
    """Zona con desplazamiento que agrupa los repintados."""

    def __init__(self, master, **opciones) -> None:
        super().__init__(master, fg_color="transparent", corner_radius=0,
                         scrollbar_button_color=tema.BORDE_CAMPO,
                         scrollbar_button_hover_color=tema.TENUE, **opciones)
        sin_repintado_forzado(self._scrollbar)
        self._parent_canvas.configure(yscrollcommand=barra_discreta(self._scrollbar, tema.FONDO))
