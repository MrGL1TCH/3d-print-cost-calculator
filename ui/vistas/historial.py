"""Sección de historial: buscar, abrir y eliminar cotizaciones."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import TYPE_CHECKING

import customtkinter as ctk

from data.historial import Fila, fila_a_cotizacion
from logic.formato import formatear_dinero, formatear_numero
from logic.validaciones import numero_seguro
from ui import tema
from ui.widgets import dialogos
from ui.widgets.botones import Boton
from ui.widgets.ligeros import Etiqueta, Marco, barra_discreta, sin_repintado_forzado
from ui.widgets.tooltip import Tooltip

if TYPE_CHECKING:
    from ui.ventana import Aplicacion

COLUMNAS = {  # clave: (título, ancho, alineación)
    "fecha": ("Fecha", 130, "w"), "modelo": ("Modelo", 140, "w"),
    "material": ("Filamento", 120, "w"), "piezas": ("Piezas", 60, "e"),
    "peso": ("Peso por pieza", 105, "e"), "costo": ("Costo total", 95, "e"),
    "precio": ("Precio total", 100, "e"),
}


class VistaHistorial(Marco):
    """Tabla con las cotizaciones guardadas, de la más reciente a la más antigua."""

    def __init__(self, master, app: Aplicacion) -> None:
        super().__init__(master)
        self.app = app
        self._visibles: dict[str, Fila] = {}
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        cabecera = Marco(self)
        cabecera.grid(row=0, column=0, sticky="ew", padx=tema.E3, pady=(tema.E3, 12))
        cabecera.grid_columnconfigure(0, weight=1)
        Etiqueta(cabecera, text="Historial", font=tema.F_TITULO, text_color=tema.TEXTO).grid(
            row=0, column=0, sticky="w")
        self._conteo = Etiqueta(cabecera, text="", font=tema.F_ETIQUETA, height=20,
                                text_color=tema.TENUE)
        self._conteo.grid(row=1, column=0, sticky="w")
        self.busqueda = tk.StringVar(self)
        self.busqueda.trace_add("write", lambda *_: self._filtrar())
        Etiqueta(cabecera, text="Buscar por modelo, filamento o notas", font=tema.F_ETIQUETA, text_color=tema.TENUE).grid(
            row=0, column=1, padx=8)
        self.entrada = ctk.CTkEntry(
            cabecera, textvariable=self.busqueda, width=260, height=tema.ALTO_CONTROL,
            font=tema.F_CUERPO, fg_color=tema.CAMPO, border_color=tema.BORDE_CAMPO, border_width=1,
            text_color=tema.TEXTO, corner_radius=tema.RADIO_CAMPO)
        self.entrada.grid(row=0, column=2)
        self.entrada.bind("<Down>", lambda _e: self._enfocar_tabla())
        self.entrada.bind("<Return>", lambda _e: self._abrir())

        marco = ctk.CTkFrame(self, fg_color=tema.TARJETA, corner_radius=tema.RADIO, border_width=1,
                             border_color=tema.BORDE)
        marco.grid(row=1, column=0, sticky="nsew", padx=tema.E3)
        marco.grid_columnconfigure(0, weight=1)
        marco.grid_rowconfigure(0, weight=1)
        self.tabla = ttk.Treeview(marco, columns=list(COLUMNAS), show="headings",
                                  style="Historial.Treeview", selectmode="browse")
        for clave, (titulo, ancho, alineacion) in COLUMNAS.items():
            self.tabla.heading(clave, text=titulo, anchor=alineacion)
            self.tabla.column(clave, width=int(ancho * app.escala()), anchor=alineacion,
                              stretch=clave == "modelo")
        self.tabla.grid(row=0, column=0, sticky="nsew", padx=(12, 0), pady=12)
        barra = ctk.CTkScrollbar(marco, command=self.tabla.yview,
                                 button_color=tema.BORDE_CAMPO, button_hover_color=tema.TENUE)
        sin_repintado_forzado(barra)
        barra.grid(row=0, column=1, sticky="ns", padx=(0, 6), pady=12)
        self.tabla.configure(yscrollcommand=barra_discreta(barra, tema.TARJETA))
        self.tabla.bind("<Double-1>", self._doble_clic)
        self.tabla.bind("<Return>", lambda _e: self._abrir())
        self.tabla.bind("<Delete>", lambda _e: self._eliminar())
        self.tabla.bind("<<TreeviewSelect>>", lambda _e: self._actualizar_botones())
        self._vacio = Etiqueta(marco, text="", font=tema.F_CUERPO, text_color=tema.TENUE)

        acciones = Marco(self)
        acciones.grid(row=2, column=0, sticky="ew", padx=tema.E3, pady=tema.E2)
        anim = app.animador
        self._botones = [
            Boton(acciones, "Abrir para editar", self._abrir, anim, "primario", "abrir"),
            Boton(acciones, "Usar como plantilla", lambda: self._abrir(True), anim,
                  nombre_icono="plantilla"),
            Boton(acciones, "Eliminar", self._eliminar, anim, "peligro", "eliminar"),
        ]
        Tooltip(self._botones[1], "Copia los datos a una cotización nueva.")
        self._botones[0].pack(side="left", padx=(0, 8))
        self._botones[1].pack(side="left")
        self._botones[2].pack(side="right")
        self.al_cambiar_tema()

    # ---------- Datos ----------
    def al_mostrar(self) -> None:
        """Vuelve a leer el archivo al entrar en la sección."""
        try:
            self.app.historial.cargar()
        except OSError as error:
            self.app.mostrar_error_archivo("leer el historial", error)
        self.app.avisar_historial_ilegible()
        self._filtrar()

    def _filtrar(self) -> None:
        self.tabla.delete(*self.tabla.get_children())
        self._visibles.clear()
        palabras = self.busqueda.get().lower().split()
        filas = self.app.historial.filas
        for fila in reversed(filas):
            contenido = " ".join(fila[c] for c in (
                "modelo", "tipo_filamento", "marca", "notas", "fecha", "folio")).lower()
            if all(p in contenido for p in palabras):
                self._visibles[self.tabla.insert("", "end", values=self._valores(fila))] = fila
        total = len(filas)
        self._conteo.configure(text=f"{len(self._visibles)} de {total} cotizaciones")
        if self._visibles:
            self._vacio.place_forget()
            primera = self.tabla.get_children()[0]
            self.tabla.selection_set(primera)
            self.tabla.focus(primera)
        else:
            self._vacio.configure(text="No hay resultados para esa búsqueda." if total
                                  else "Aún no hay cotizaciones. Las que guardes aparecerán aquí.")
            self._vacio.place(relx=0.5, rely=0.5, anchor="center")
        self._actualizar_botones()

    def _valores(self, fila: Fila) -> tuple[str, ...]:
        moneda = self.app.ajustes.moneda
        return (
            fila["fecha"][:16], fila["modelo"],
            " · ".join(v for v in (fila["tipo_filamento"], fila["marca"]) if v) or "—",
            formatear_numero(numero_seguro(fila["piezas"], 1)),
            f"{formatear_numero(numero_seguro(fila['peso_g']))} g",
            formatear_dinero(numero_seguro(fila["costo_total"]), moneda),
            formatear_dinero(numero_seguro(fila["precio_venta"]), moneda))

    def _seleccion(self) -> Fila | None:
        elegidos = self.tabla.selection()
        return self._visibles.get(elegidos[0]) if elegidos else None

    def _actualizar_botones(self) -> None:
        estado = "normal" if self._seleccion() else "disabled"
        for boton in self._botones:
            boton.configure(state=estado)

    def _enfocar_tabla(self) -> None:
        self.tabla.focus_set()

    def enfocar_busqueda(self) -> None:
        """Lleva el cursor al buscador."""
        self.entrada.focus_set()

    # ---------- Acciones ----------
    def _doble_clic(self, evento: tk.Event) -> None:
        if self.tabla.identify_row(evento.y):
            self._abrir()

    def _abrir(self, plantilla: bool = False) -> None:
        fila = self._seleccion()
        if fila and self.app.cotizar.cargar(fila_a_cotizacion(fila), plantilla):
            self.app.mostrar_vista("cotizar")

    def _eliminar(self) -> None:
        fila = self._seleccion()
        if fila is None:
            return
        modelo = fila["modelo"]
        versiones = self.app.historial.versiones(modelo)
        opciones = [("Eliminar esta versión" if versiones > 1 else "Eliminar", "fila", "peligro")]
        if versiones > 1:
            opciones.append((f"Eliminar las {versiones}", "modelo", "peligro"))
        respuesta = dialogos.preguntar(
            self.app, f"Eliminar «{modelo}»",
            f"Cotización del {fila['fecha'][:16]}. La app guarda una copia automática del "
            "historial en datos_usuario/respaldos antes de cada cambio.", opciones)
        if respuesta is None:
            return
        try:
            if respuesta == "modelo":
                self.app.historial.eliminar_modelo(modelo)
            else:
                self.app.historial.eliminar_fila(fila)
        except OSError as error:
            self.app.mostrar_error_archivo("actualizar el historial", error)
            return
        self._filtrar()
        self.app.avisos.mostrar(f"Eliminado: {modelo}", "info")

    def al_cambiar_tema(self) -> None:
        """Aplica los colores del tema a la tabla, que es un widget ttk."""
        escala = self.app.escala()
        estilo = ttk.Style(self)
        estilo.theme_use("clam")
        fondo, texto = tema.actual(tema.TARJETA), tema.actual(tema.TEXTO)
        estilo.configure("Historial.Treeview", background=fondo, fieldbackground=fondo,
                         foreground=texto, borderwidth=0, rowheight=int(36 * escala),
                         font=(tema.FAMILIA, -int(14 * escala)))
        estilo.map("Historial.Treeview",
                   background=[("selected", tema.actual(tema.ACENTO_SUAVE))],
                   foreground=[("selected", texto)])
        estilo.configure("Historial.Treeview.Heading", background=fondo, relief="flat",
                         foreground=tema.actual(tema.TENUE), borderwidth=0, padding=(4, 8),
                         font=(tema.FAMILIA, -int(13 * escala), "bold"))
        estilo.map("Historial.Treeview.Heading", background=[("active", fondo)])
        estilo.layout("Historial.Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
