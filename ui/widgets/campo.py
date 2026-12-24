"""Campos de formulario con validación en tiempo real."""

from __future__ import annotations

import math
import tkinter as tk
from collections.abc import Callable

import customtkinter as ctk

from config.constantes import NOMBRES_UNIDAD
from logic.formato import formatear_numero
from logic.validaciones import (
    ErrorValidacion, Regla, limpiar_pegado, se_puede_escribir, validar,
)
from ui import tema
from ui.animaciones import Animador, lineal
from ui.categorias import Categoria, describir
from ui.iconos import icono
from ui.widgets.ligeros import Etiqueta, Marco, sin_repintado_forzado
from ui.widgets.tooltip import Tooltip
from ui.widgets.unidad import EntradaConUnidad, SelectorUnidad

ESPERA_ERROR_MS = 450
DESTELLO_MS = 220
AVISO_PEGADO_MS = 2500


class Campo(Marco):
    """Entrada de texto o número con etiqueta, unidad, ayuda y mensaje de error.

    Con ``unidades`` ({nombre: factor hacia la unidad base}) la unidad se puede cambiar.
    ``valor`` siempre está en la unidad base, así que cambiarla no altera los cálculos.
    """

    def __init__(self, master, etiqueta: str, animador: Animador, regla: Regla | None = None,
                 ayuda: str = "", unidad: str = "",
                 al_cambiar: Callable[[], None] | None = None,
                 unidades: dict[str, float] | None = None,
                 al_cambiar_unidad: Callable[[str], None] | None = None,
                 categorias: tuple[Categoria, ...] = ()) -> None:
        super().__init__(master)
        self.regla = regla
        self._categorias: tuple[Categoria, ...] = ()
        self._borde = tema.BORDE_CAMPO
        self.unidad = unidad
        self._unidades = unidades or {}
        self._al_cambiar_unidad = al_cambiar_unidad
        # (texto mostrado, valor sin redondear): 20 min se ven como 0.3333 h y siguen siendo 20.
        self._exacto: tuple[str, float] | None = None
        self.error = ""
        self._anim = animador
        self._al_cambiar = al_cambiar
        self._espera: str | None = None
        self.variable = tk.StringVar(self)
        self.grid_columnconfigure(0, weight=1)

        fila = Marco(self)
        fila.grid(row=0, column=0, sticky="ew")
        self._etiqueta = Etiqueta(fila, text=etiqueta, font=tema.F_ETIQUETA, height=24,
                                  text_color=tema.TEXTO, anchor="w")
        self._etiqueta.pack(side="left")
        if ayuda:
            imagen = icono("info", tema.TENUE, 14)
            marca = Etiqueta(fila, text="" if imagen else "(?)", image=imagen, width=20,
                             height=24, text_color=tema.TENUE)
            marca.pack(side="left", padx=(4, 0))
            Tooltip(marca, ayuda)

        # El soporte fijo permite sacudir la entrada sin mover el resto del formulario.
        soporte = Marco(self, alto=tema.ALTO_CONTROL)
        soporte.grid(row=1, column=0, sticky="ew")
        self.entrada = EntradaConUnidad(
            soporte, bool(unidad), textvariable=self.variable, font=tema.F_CUERPO, fg_color=tema.CAMPO,
            border_color=tema.BORDE_CAMPO, border_width=1, text_color=tema.TEXTO,
            corner_radius=tema.RADIO_CAMPO, height=tema.ALTO_CONTROL)
        self.entrada.place(x=0, y=0, relwidth=1)
        self.selector: SelectorUnidad | None = None
        if unidad:
            self.selector = SelectorUnidad(self.entrada, unidad, animador,
                                           self._siguiente_unidad if self._unidades else None)

        self._mensaje = Etiqueta(self, text="", font=tema.F_AYUDA, text_color=tema.PELIGRO,
                                 anchor="w", justify="left", height=18)
        self.bind("<Configure>", self._ajustar_mensaje, add="+")
        self.entrada.bind("<FocusIn>", lambda _e: self._pintar(), add="+")
        self.entrada.bind("<FocusOut>", lambda _e: self._revelar(sacudir=False), add="+")
        if regla:
            self.entrada._entry.bind("<KeyPress>", self._filtrar_tecla, add="+")
            self.entrada._entry.bind("<<Paste>>", self._pegar, add="+")
        self.variable.trace_add("write", self._cambio)
        self.marcar(categorias)

    def marcar(self, categorias: tuple[Categoria, ...]) -> None:
        """Da al recuadro y a la unidad el color de la parte del precio en la que cuentan."""
        self._categorias = categorias
        self._borde = categorias[0].borde if len(categorias) == 1 else tema.BORDE_CAMPO
        if self.selector:
            self.selector.marcar(categorias)
        self._describir_unidad()
        self._pintar()

    def _ajustar_mensaje(self, evento: tk.Event) -> None:
        ancho = evento.width / self._get_widget_scaling()
        self._mensaje.configure(wraplength=max(80, int(ancho) - 4))

    # ---------- Valor ----------
    @property
    def texto(self) -> str:
        """Texto sin espacios alrededor."""
        return self.variable.get().strip()

    @texto.setter
    def texto(self, valor: str) -> None:
        self._exacto = None
        self.variable.set(valor)

    @property
    def _factor(self) -> float:
        return self._unidades.get(self.unidad, 1.0)

    @property
    def valor(self) -> float:
        """Número validado, en la unidad base.

        Raises:
            ErrorValidacion: si el contenido no es válido.
        """
        leido = validar(self.texto, self.regla or Regla(), self._factor)
        return self._exacto[1] if self._exacto and self._exacto[0] == self.texto else leido

    @property
    def estado(self) -> str | float:
        """Contenido comparable: no cambia si solo se elige otra unidad."""
        if not self.regla or self.error or not self.texto:
            return self.texto
        return round(self.valor, 9)

    def poner(self, valor: float) -> None:
        """Escribe un valor dado en la unidad base."""
        mostrado = valor / self._factor
        tiempo = self.regla is not None and self.regla.tiempo
        texto = formatear_numero(round(mostrado, 4) if tiempo else mostrado)
        self._exacto = (texto, valor)
        self.variable.set(texto)

    def configurar(self, unidad: str) -> None:
        """Cambia el texto de una unidad fija, por ejemplo al elegir otra moneda."""
        self.unidad = unidad
        if self.selector:
            self.selector.mostrar(unidad)

    # ---------- Unidades ----------
    def cambiar_unidad(self, unidad: str, avisar: bool = True) -> None:
        """Muestra el mismo valor en otra unidad."""
        if unidad == self.unidad or unidad not in self._unidades:
            return
        valor = self.valor if self.texto and not self.error else None
        self.unidad = unidad
        if self.selector:
            self.selector.mostrar(unidad, animar=True)
        self._describir_unidad()
        if valor is not None:
            self.poner(valor)
        elif self.texto:
            self._cambio()  # el texto no válido se conserva, pero sus límites cambian
        if avisar and self._al_cambiar_unidad:
            self._al_cambiar_unidad(unidad)

    def _otra_unidad(self) -> str:
        nombres = list(self._unidades)
        return nombres[(nombres.index(self.unidad) + 1) % len(nombres)]

    def _siguiente_unidad(self) -> None:
        self.cambiar_unidad(self._otra_unidad())

    def _describir_unidad(self) -> None:
        if not self.selector:
            return
        partes = [describir(self._categorias)] if self._categorias else []
        if self._unidades:
            partes.insert(0, f"En {NOMBRES_UNIDAD[self.unidad]}. Haz clic para verlo en "
                             f"{NOMBRES_UNIDAD[self._otra_unidad()]}: el valor se convierte solo.")
        self.selector.ayuda.texto = "\n".join(partes)

    # ---------- Escritura ----------
    def _al_insertar(self, nuevo: str) -> str:
        """Texto que quedaría al insertar algo en el cursor o sobre la selección."""
        entrada = self.entrada._entry
        actual, inicio = entrada.get(), entrada.index("insert")
        fin = inicio
        if entrada.selection_present():
            inicio, fin = entrada.index("sel.first"), entrada.index("sel.last")
        return actual[:inicio] + nuevo + actual[fin:]

    def _filtrar_tecla(self, evento: tk.Event) -> str | None:
        """Descarta antes de escribir lo que no forme un número; las demás teclas siguen igual."""
        if not evento.char or not evento.char.isprintable():
            return None
        if se_puede_escribir(self._al_insertar(evento.char), self.regla):
            return None
        # Tras borrar a la mitad («2 30m») debe poder corregirse el texto que quedó.
        if evento.char.isdigit() and not se_puede_escribir(self.entrada._entry.get(), self.regla):
            return None
        self._destello()
        return "break"

    def _pegar(self, _evento: tk.Event) -> str:
        """Pega solo números; «$1,250.50» se limpia y un texto cualquiera se rechaza."""
        try:
            limpio = limpiar_pegado(self.clipboard_get(), self.regla)
        except tk.TclError:
            return "break"  # el portapapeles está vacío o no tiene texto
        if limpio and se_puede_escribir(self._al_insertar(limpio), self.regla):
            entrada = self.entrada._entry
            if entrada.selection_present():
                entrada.delete("sel.first", "sel.last")
            entrada.insert("insert", limpio)
        elif limpio:
            self._destello()
            aviso = "No se pegó: aquí solo van números."
            self._mostrar_mensaje(aviso)
            self.after(AVISO_PEGADO_MS, lambda: self._mostrar_mensaje(self.error)
                       if self._mensaje.cget("text") == aviso else None)
        return "break"

    def _destello(self) -> None:
        """Marca un instante el borde para avisar que la tecla no se aceptó."""
        self.entrada.configure(border_color=tema.PELIGRO)
        self.after(DESTELLO_MS, self._pintar)

    # ---------- Validación ----------
    def _cambio(self, *_args) -> None:
        self.error = ""
        if self.regla:
            try:
                validar(self.texto, self.regla, self._factor)
            except ErrorValidacion as error:
                self.error = str(error)
        if self._espera:
            self.after_cancel(self._espera)
            self._espera = None
        if self.error:
            # Se espera un momento para no marcar errores a mitad de un número.
            self._espera = self.after(ESPERA_ERROR_MS, self._revelar)
        else:
            self._mostrar_mensaje("")
        if self._al_cambiar:
            self._al_cambiar()

    def _revelar(self, sacudir: bool = True) -> None:
        self._espera = None
        nuevo = bool(self.error) and not self._mensaje.cget("text")
        self._mostrar_mensaje(self.error or self._mensaje.cget("text"))
        if nuevo and sacudir:
            self.sacudir()

    def _mostrar_mensaje(self, mensaje: str) -> None:
        self._mensaje.configure(text=mensaje)
        if mensaje:
            self._mensaje.grid(row=2, column=0, sticky="ew", pady=(2, 0))
        else:
            self._mensaje.grid_forget()
        self._pintar()

    def _pintar(self) -> None:
        foco = self.focus_get() is self.entrada._entry
        propio = self._categorias[0].color if len(self._categorias) == 1 else tema.ACENTO_TEXTO
        color = (tema.PELIGRO if self._mensaje.cget("text") else propio if foco else self._borde)
        self.entrada.configure(border_color=color, border_width=2 if foco else 1)

    def comprobar(self, requerido: bool = False) -> bool:
        """Valida de inmediato; si falla, muestra el motivo y sacude el campo."""
        mensaje = self.error
        if not mensaje and requerido:
            if not self.texto:
                mensaje = "Este dato es necesario."
            elif self.regla and self.regla.requerido and self.valor <= 0:
                mensaje = "Debe ser mayor que 0."
        self._mostrar_mensaje(mensaje)
        if mensaje:
            self.sacudir()
        return not mensaje

    def limpiar_error(self) -> None:
        """Oculta avisos de datos faltantes al empezar otra cotización."""
        self._mostrar_mensaje(self.error)

    def sacudir(self) -> None:
        """Animación de error."""
        if self._anim.reducido:
            return
        self._anim.animar(
            ("sacudir", self),
            lambda t: self.entrada.place_configure(x=round(8 * math.sin(t * 6 * math.pi) * (1 - t))),
            380, lambda: self.entrada.place_configure(x=0), lineal)


class CampoOpciones(Marco):
    """Etiqueta con lista desplegable; opcionalmente admite texto libre."""

    def __init__(self, master, etiqueta: str, valores: list[str],
                 al_cambiar: Callable[[], None] | None = None, editable: bool = False,
                 ayuda: str = "", categoria: Categoria | None = None) -> None:
        super().__init__(master)
        self.variable = tk.StringVar(self, value="" if editable else valores[0])
        self.grid_columnconfigure(0, weight=1)
        fila = Marco(self)
        fila.grid(row=0, column=0, sticky="ew")
        Etiqueta(fila, text=etiqueta, font=tema.F_ETIQUETA, height=24, anchor="w",
                 text_color=tema.TEXTO).pack(side="left")
        if ayuda:
            imagen = icono("info", tema.TENUE, 14)
            marca = Etiqueta(fila, text="" if imagen else "(?)", image=imagen, width=20,
                             height=24, text_color=tema.TENUE)
            marca.pack(side="left", padx=(4, 0))
            Tooltip(marca, ayuda)
        comunes = dict(values=valores, variable=self.variable, font=tema.F_CUERPO,
                       dropdown_font=tema.F_CUERPO, height=tema.ALTO_CONTROL,
                       corner_radius=tema.RADIO_CAMPO, text_color=tema.TEXTO,
                       dropdown_fg_color=tema.TARJETA, dropdown_text_color=tema.TEXTO,
                       dropdown_hover_color=tema.ACENTO_SUAVE, fg_color=tema.CAMPO)
        if editable:
            self.control = ctk.CTkComboBox(
                self, border_width=1, border_color=tema.BORDE_CAMPO, button_color=tema.BORDE_CAMPO,
                button_hover_color=tema.NEUTRO_HOVER, **comunes)
        else:
            comunes["fg_color"] = tema.NEUTRO
            self.control = ctk.CTkOptionMenu(
                self, button_color=categoria.suave if categoria else tema.NEUTRO,
                button_hover_color=categoria.intenso if categoria else tema.NEUTRO_HOVER,
                dynamic_resizing=False, **comunes)
            sin_repintado_forzado(self.control)
        self.control.grid(row=1, column=0, sticky="ew")
        if al_cambiar:
            self.variable.trace_add("write", lambda *_: al_cambiar())

    @property
    def texto(self) -> str:
        """Opción elegida."""
        return self.variable.get().strip()

    @texto.setter
    def texto(self, valor: str) -> None:
        self.variable.set(valor)
