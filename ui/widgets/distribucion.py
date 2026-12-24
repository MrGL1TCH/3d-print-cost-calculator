"""Desglose del precio: una fila por concepto con su barra proporcional animada."""

from __future__ import annotations

import tkinter as tk
from dataclasses import dataclass

import customtkinter as ctk

from logic.formato import formatear_dinero
from logic.modelos import ResultadoCotizacion
from ui import categorias as cat
from ui import tema
from ui.animaciones import Animador
from ui.categorias import Categoria
from ui.widgets.ligeros import Etiqueta, Marco, sin_repintado_forzado
from ui.widgets.tooltip import Tooltip

MODOS = ["Desglose de costos", "Costo y ganancia", "Desgaste y resto", "Filamento y resto"]
SIMPLE = "Resumen"  # vista única del modo básico
FILAS = 7
ALTO_BARRA = 6
ANCHO_PARTE = 56
DURACION_MS = 300
Segmento = tuple[Categoria, float]


def construir_segmentos(modo: str, r: ResultadoCotizacion) -> list[Segmento]:
    """Agrupa los costos según la vista elegida."""
    ganancia = (cat.GANANCIA, r.ganancia_real)
    if modo == SIMPLE:
        return [(cat.MATERIAL, r.costo_filamento), (cat.TRABAJO, r.costo_trabajo),
                (cat.IMPRESORA, r.costo_electricidad + r.costo_desgaste + r.costo_fallos),
                (cat.EXTRAS, r.costo_extras), ganancia]
    if modo == "Costo y ganancia":
        return [(cat.COSTO, r.costo_total), ganancia]
    if modo == "Desgaste y resto":
        return [(cat.DESGASTE, r.costo_desgaste),
                (cat.RESTO, r.costo_total - r.costo_desgaste), ganancia]
    if modo == "Filamento y resto":
        return [(cat.MATERIAL, r.costo_filamento),
                (cat.RESTO, r.costo_total - r.costo_filamento), ganancia]
    return [(cat.MATERIAL, r.costo_filamento), (cat.ELECTRICIDAD, r.costo_electricidad),
            (cat.DESGASTE, r.costo_desgaste), (cat.TRABAJO, r.costo_trabajo),
            (cat.RESERVA, r.costo_fallos), (cat.EXTRAS, r.costo_extras), ganancia]


@dataclass
class _Fila:
    """Widgets de un concepto; se crean una vez y solo cambian de contenido."""

    marco: Marco
    muestra: Marco
    nombre: Etiqueta
    valor: Etiqueta
    parte: Etiqueta
    barra: Marco
    ayuda: Tooltip

    def llenar(self, proporcion: float) -> None:
        """Ajusta el largo de la barra; 0 la oculta."""
        if proporcion > 0:
            tk.Place.place_configure(self.barra, x=0, y=0, relheight=1,
                                     relwidth=min(1.0, proporcion))
        else:
            tk.Place.place_forget(self.barra)


class Distribucion(Marco):
    """Muestra qué parte del precio corresponde a cada concepto."""

    def __init__(self, master, animador: Animador) -> None:
        super().__init__(master)
        self._anim = animador
        self._resultado: ResultadoCotizacion | None = None
        self._moneda = "MXN"
        self._partes: list[float] = []
        self._simple = False
        self.modo = tk.StringVar(self, value=MODOS[0])
        self.grid_columnconfigure(0, weight=1)
        self._selector = ctk.CTkOptionMenu(
            self, values=MODOS, variable=self.modo, command=lambda _v: self.repetir(),
            font=tema.F_ETIQUETA, dropdown_font=tema.F_ETIQUETA, height=32,
            corner_radius=tema.RADIO_CAMPO, fg_color=tema.NEUTRO, button_color=tema.NEUTRO,
            button_hover_color=tema.NEUTRO_HOVER, text_color=tema.TEXTO,
            dropdown_fg_color=tema.TARJETA, dropdown_text_color=tema.TEXTO,
            dropdown_hover_color=tema.ACENTO_SUAVE)
        sin_repintado_forzado(self._selector)
        self._selector.grid(row=0, column=0, sticky="ew", pady=(0, 4))
        self._filas = [self._crear_fila(i + 1) for i in range(FILAS)]
        Marco(self, alto=1, color=tema.BORDE).grid(row=FILAS + 1, column=0, sticky="ew",
                                                   pady=(14, 8))
        pie = Marco(self)
        pie.grid(row=FILAS + 2, column=0, sticky="ew")
        Etiqueta(pie, text="Costo total", font=tema.F_CUERPO_B).pack(side="left")
        self._total = Etiqueta(pie, font=tema.F_CUERPO_B)
        self._total.pack(side="right")

    def _crear_fila(self, posicion: int) -> _Fila:
        marco = Marco(self)
        marco.grid(row=posicion, column=0, sticky="ew", pady=(6, 0))
        marco.grid_columnconfigure(1, weight=1)
        marco.grid_columnconfigure(3, minsize=round(ANCHO_PARTE * self._get_widget_scaling()))
        muestra = Marco(marco, 10, 10)
        nombre = Etiqueta(marco, font=tema.F_ETIQUETA, height=22, anchor="w")
        valor = Etiqueta(marco, font=tema.F_ETIQUETA, height=22, anchor="e")
        parte = Etiqueta(marco, font=tema.F_ETIQUETA, height=22, anchor="e", text_color=tema.TENUE)
        riel = Marco(marco, alto=ALTO_BARRA, color=tema.NEUTRO)
        muestra.grid(row=0, column=0, padx=(0, 8))
        nombre.grid(row=0, column=1, sticky="w")
        valor.grid(row=0, column=2, sticky="e")
        parte.grid(row=0, column=3, sticky="e")
        riel.grid(row=1, column=0, columnspan=4, sticky="ew", pady=(2, 0))
        barra = Marco(riel)
        ayuda = Tooltip(marco, "", muestra, nombre, valor, parte, riel, barra)
        return _Fila(marco, muestra, nombre, valor, parte, barra, ayuda)

    def mostrar(self, resultado: ResultadoCotizacion | None, moneda: str) -> None:
        """Actualiza el desglose; None indica que hay datos por corregir."""
        self._resultado, self._moneda = resultado, moneda
        self._actualizar(desde_cero=False)

    def simplificar(self, simple: bool) -> None:
        """Alterna entre el resumen del modo básico y el desglose completo."""
        self._simple = simple
        (self._selector.grid_remove if simple else self._selector.grid)()
        self.repetir()

    def repetir(self) -> None:
        """Vuelve a llenar las barras desde cero."""
        self._actualizar(desde_cero=True)

    def _actualizar(self, desde_cero: bool) -> None:
        r = self._resultado
        hay_precio = r is not None and r.precio_venta > 0
        segmentos = construir_segmentos(SIMPLE if self._simple else self.modo.get(),
                                        r or ResultadoCotizacion(*([0.0] * 12)))
        destino = [max(0.0, valor) / r.precio_venta if hay_precio else 0.0
                   for _, valor in segmentos]
        for indice, fila in enumerate(self._filas):
            if indice >= len(segmentos):
                fila.marco.grid_remove()
                continue
            categoria, valor = segmentos[indice]
            fila.marco.grid()
            fila.muestra.colorear(categoria.color)
            fila.barra.colorear(categoria.color)
            fila.nombre.configure(text=categoria.nombre,
                                  text_color=tema.TEXTO if valor > 0 else tema.TENUE)
            fila.valor.configure(text=formatear_dinero(valor, self._moneda) if r else "—")
            fila.parte.configure(text=f"{valor / r.precio_venta * 100:.1f}%" if hay_precio else "—")
            fila.ayuda.texto = (f"{categoria.nombre}: {destino[indice]:.1%} del precio de venta.\n"
                                f"Depende de {categoria.depende}.")
        self._total.configure(text=formatear_dinero(r.costo_total, self._moneda) if r else "—")

        origen = self._partes
        if desde_cero or len(origen) != len(destino):
            origen = [0.0] * len(destino)

        def paso(t: float) -> None:
            self._partes = [a + (b - a) * t for a, b in zip(origen, destino)]
            for fila, parte in zip(self._filas, self._partes):
                fila.llenar(parte)

        self._anim.animar(("barra", self), paso, DURACION_MS)
