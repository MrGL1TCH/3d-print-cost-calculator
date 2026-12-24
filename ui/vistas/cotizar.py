"""Sección principal: formulario, precio en vivo y acciones."""

from __future__ import annotations

import logging
import os
from pathlib import Path
from tkinter import filedialog
from typing import TYPE_CHECKING

import customtkinter as ctk

from config.constantes import (
    DIR_COTIZACIONES, MODO_AVANZADO, MODO_BASICO, MODOS, MODOS_RESERVA, MONEDAS, RESERVA_FILAMENTO,
    TARIFAS_DEFECTO, TIPOS_FILAMENTO, UNIDADES_PESO, UNIDADES_TIEMPO,
)
from data.exportadores import exportar
from data.exportadores.contenido import crear_documento, nombre_archivo
from data.historial import fecha_actual, nuevo_folio
from data.perfiles import CAMPOS_NUMERICOS, CAMPOS_TEXTO, Perfil
from logic.calculos import analizar_precio, calcular, margen_para_precio, unitario_exacto
from logic.formato import formatear_dinero, formatear_numero
from logic.modelos import Cotizacion, DatosCotizacion, ResultadoCotizacion
from logic.validaciones import REGLAS, ErrorValidacion
from ui import categorias, tema
from ui.tareas import en_segundo_plano
from ui.widgets import dialogos
from ui.widgets.botones import Boton
from ui.widgets.campo import Campo, CampoOpciones
from ui.widgets.conmutador import Conmutador
from ui.widgets.distribucion import Distribucion
from ui.widgets.ligeros import Etiqueta, Marco, ZonaDesplazable, sin_repintado_forzado
from ui.widgets.plegable import BotonPlegable, Plegable
from ui.widgets.tarjeta import Tarjeta
from ui.widgets.tooltip import Tooltip

if TYPE_CHECKING:
    from ui.ventana import Aplicacion

log = logging.getLogger(__name__)
SIN_PERFIL = "Elegir perfil…"
ANCHO_PANEL = 380
ANCHO_MINIMO_CAMPO = 240
MARGEN_AL_REVELAR = 160
LINEAS_NOTAS = (4, 8)  # mínimo y máximo visibles; con más texto se desplaza
MAX_TITULO = 24
# Campos que solo se ven en el modo avanzado; en el básico siguen contando en el precio.
CAMPOS_AVANZADOS = {"marca", "desgaste_hora", "reserva_fallos_pct"}
MODO_POR_NOMBRE = {nombre: modo for modo, nombre in MODOS_RESERVA.items()}
# campo: (unidades elegibles, ajuste que recuerda la elegida)
UNIDADES_ELEGIBLES = {
    "peso_g": (UNIDADES_PESO, "unidad_peso"),
    "tiempo_h": (UNIDADES_TIEMPO, "unidad_impresion"),
    "horas_trabajo": (UNIDADES_TIEMPO, "unidad_trabajo"),
}


class VistaCotizar(Marco):
    """Formulario a la izquierda y resultado siempre visible a la derecha."""

    def __init__(self, master, app: Aplicacion) -> None:
        super().__init__(master)
        self.app = app
        self.campos: dict[str, Campo] = {}
        self.resultado: ResultadoCotizacion | None = None
        self._datos: DatosCotizacion | None = None
        self._cargando = True
        self._modelo_cargado = ""
        # Las tarifas de un modelo o perfil no deben reemplazar las predeterminadas.
        self._tarifas_propias = True
        self._folio: tuple[tuple, str] | None = None
        self._instantanea: tuple = ()
        self._precio_visible = 0.0
        self._pulso: str | None = None
        # rejilla y sus campos, con las columnas que ocupa cada uno
        self._rejillas: list[tuple[Marco, list[tuple[Marco, int]]]] = []
        self._electricidad = 0.0  # se edita en Ajustes; una cotización guardada conserva la suya
        self._columnas = 0

        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, minsize=ANCHO_PANEL)
        self.grid_rowconfigure(1, weight=1)
        self._crear_encabezado()
        self._crear_formulario()
        self._crear_panel()
        self._cargando = False
        self._restablecer()
        self.cambiar_modo(app.ajustes.modo, animar=False)

    # ================================================== Construcción
    def _crear_encabezado(self) -> None:
        fila = Marco(self)
        fila.grid(row=0, column=0, columnspan=2, sticky="ew", padx=tema.E3, pady=(tema.E3, 12))
        fila.grid_columnconfigure(0, weight=1)
        textos = Marco(fila)
        textos.grid(row=0, column=0, sticky="w")
        self._titulo = Etiqueta(textos, text="Nueva cotización", font=tema.F_TITULO,
                                text_color=tema.TEXTO, anchor="w")
        self._titulo.pack(anchor="w")
        self._subtitulo = Etiqueta(textos, text="", font=tema.F_ETIQUETA, height=20,
                                   text_color=tema.TENUE, anchor="w")
        self._subtitulo.pack(anchor="w")
        self._conmutador = Conmutador(fila, MODOS, self.cambiar_modo, self.app.animador)
        self._conmutador.grid(row=0, column=1, padx=8)
        Boton(fila, "Abrir guardada", self.app.abrir_historial, self.app.animador,
              nombre_icono="abrir", width=140).grid(row=0, column=2, padx=(0, 8))
        Boton(fila, "Nueva", self.nueva, self.app.animador,
              nombre_icono="nuevo", width=100).grid(row=0, column=3)

    def _tarjeta(self, master, titulo: str, nombre_icono: str) -> Tarjeta:
        tarjeta = Tarjeta(master, titulo, nombre_icono, self.app.animador)
        tarjeta.pack(fill="x", pady=(0, tema.E2), padx=(0, 8))
        return tarjeta

    def _rejilla(self, master) -> Marco:
        rejilla = Marco(master)
        rejilla.pack(fill="x")
        self._rejillas.append((rejilla, []))
        return rejilla

    def _seccion(self, titulo: str, nombre_icono: str) -> Marco:
        return self._rejilla(self._tarjeta(self.formulario, titulo, nombre_icono).cuerpo)

    def _registrar(self, widget: Marco, columnas: int = 1) -> None:
        self._rejillas[-1][1].append((widget, columnas))

    def _campo(self, rejilla, clave: str, etiqueta: str, ayuda: str = "", unidad: str = "",
               columnas: int = 1) -> Campo:
        unidades, ajuste = UNIDADES_ELEGIBLES.get(clave, (None, ""))
        if ajuste:
            unidad = getattr(self.app.ajustes, ajuste)
        unidad = self._unidades_de_dinero().get(clave, unidad)
        campo = Campo(rejilla, etiqueta, self.app.animador, REGLAS.get(clave), ayuda,
                      unidad, self.actualizar, unidades,
                      lambda nueva: self._recordar_unidad(ajuste, nueva),
                      categorias.DE_CAMPO.get(clave, ()))
        campo.entrada.bind("<FocusIn>", lambda _e: self._asegurar_visible(campo), add="+")
        self.campos[clave] = campo
        self._registrar(campo, columnas)
        return campo

    def _crear_formulario(self) -> None:
        self.formulario = ZonaDesplazable(self)
        self.formulario.grid(row=1, column=0, sticky="nsew", padx=(tema.E3, 0), pady=(0, tema.E2))
        self.formulario.bind("<Configure>", self._reacomodar, add="+")

        r = self._seccion("Modelo e impresión", "etiqueta")
        self._campo(r, "modelo", "Nombre del modelo", "No cambia el precio. Sirve para encontrar la "
                    "cotización después.", columnas=2)
        self._campo(r, "piezas", "Cantidad de piezas",
                    "Multiplica todos los costos, salvo los extra, que son por pedido.",
                    unidad="piezas")
        self._campo(r, "tiempo_h", "Tiempo de impresión por pieza",
                    "Más horas suman electricidad y desgaste. Puedes escribir 2.5, 2:30 o 2h 30m.")

        r = self._seccion("Filamento", "material")
        self._campo(r, "peso_g", "Peso por pieza, con soportes",
                    "Más peso, más costo de filamento. Lo indica tu laminador (Cura, Bambu Studio…).")
        self._campo(r, "costo_kg", "Costo del filamento por kilo",
                    "Precio de 1 kg. Para un rollo de 750 g, divide su precio entre 0.75.")

        r = self._seccion("Trabajo manual", "reloj")
        self._campo(r, "horas_trabajo", "Tiempo de trabajo manual por pieza",
                    "Preparar, quitar soportes y limpiar. Se cobra según tu tarifa por hora.")
        self._campo(r, "trabajo_hora", "Tarifa por hora de tu trabajo",
                    "Lo que quieres ganar por cada hora de trabajo manual.")

        r = self._seccion("Costos extra y ganancia", "dinero")
        self._campo(r, "costos_extras", "Costos extra por pedido",
                    "Tornillos, imanes, pintura o empaque. Se suman una sola vez por pedido.")
        self._campo(r, "ganancia_pct", "Ganancia sobre el costo",
                    "Con 40 %, algo que cuesta $100 se vende en $140, antes de redondear.",
                    unidad="%")

        self._crear_pie_basico()
        self._zona_avanzada = Plegable(self.formulario, self.app.animador)
        self._zona_avanzada.pack(fill="x")
        self._crear_avanzado(self._zona_avanzada.contenido)
        self._crear_notas(self._zona_avanzada.contenido)

    def _crear_pie_basico(self) -> None:
        """Enlace al modo avanzado y aviso de los costos que no se ven en el básico."""
        self._zona_basica = Plegable(self.formulario, self.app.animador, abierto=True)
        self._zona_basica.pack(fill="x")
        pie = self._zona_basica.contenido
        self._resumen_oculto = Etiqueta(
            pie, text="", font=tema.F_ETIQUETA, text_color=tema.TENUE, justify="left", anchor="w")
        self._resumen_oculto.pack(fill="x", padx=tema.E2)
        # Se escucha el marco y no el texto: ajustar el texto volvería a lanzar su propio evento.
        pie.bind("<Configure>", lambda e: self._resumen_oculto.configure(
            wraplength=max(200, int(e.width / self.app.escala()) - 2 * tema.E3)), add="+")
        Boton(pie, "¿Necesitas más opciones? → Modo avanzado",
              lambda: self.cambiar_modo(MODO_AVANZADO), self.app.animador, "enlace",
              height=32).pack(anchor="w", padx=(4, 0), pady=(4, tema.E2))

    def _crear_avanzado(self, master) -> None:
        self._tarjeta_avanzada = self._tarjeta(master, "Configuración avanzada", "ajustes")
        self._detalle_avanzado = Plegable(self._tarjeta_avanzada.cuerpo, self.app.animador, True)
        self._detalle_avanzado.pack(fill="x")
        self._boton_detalle = BotonPlegable(
            self._tarjeta_avanzada.cabecera, ("Mostrar", "Ocultar"), self._detalle_avanzado,
            self.app.animador, height=30, width=80)
        self._boton_detalle.grid(row=0, column=1)

        r = self._rejilla(self._detalle_avanzado.contenido)
        self.perfil = CampoOpciones(
            r, "Perfil de impresora y filamento", [SIN_PERFIL],
            ayuda="Rellena filamento y tarifas de una vez, por ejemplo «PLA - Ender 3».")
        self.perfil.control.configure(command=self._aplicar_perfil)
        self._registrar(self.perfil, 2)
        self.tipo = CampoOpciones(r, "Tipo de filamento (opcional)", TIPOS_FILAMENTO,
                                  self.actualizar, editable=True,
                                  ayuda="No cambia el precio. Aparece en la cotización.")
        self._registrar(self.tipo)
        self._campo(r, "marca", "Marca del filamento (opcional)",
                    "No cambia el precio. Aparece en la cotización, por ejemplo: Bambu Lab.")
        self._campo(r, "desgaste_hora", "Desgaste de la impresora",
                    "Aparta dinero para boquillas, repuestos y mantenimiento por cada hora impresa.")
        self._campo(r, "reserva_fallos_pct", "Reserva para impresiones fallidas",
                    "Sube un poco el precio para compensar las piezas que salen mal.", unidad="%")
        self.reserva = CampoOpciones(r, "Calcular la reserva sobre", list(MODO_POR_NOMBRE),
                                     self.actualizar,
                                     ayuda="Cuantos más costos incluyas, mayor será la reserva.",
                                     categoria=categorias.RESERVA)
        self._registrar(self.reserva, 2)

        linea = Marco(self._detalle_avanzado.contenido)
        linea.pack(fill="x", pady=(8, 0))
        electricidad = Marco(linea)
        electricidad.pack(anchor="w")
        Marco(electricidad, 10, 10, categorias.ELECTRICIDAD.color).pack(side="left", padx=(0, 8))
        self._texto_electricidad = Etiqueta(electricidad, text="", font=tema.F_ETIQUETA, anchor="w",
                                            text_color=tema.TENUE)
        self._texto_electricidad.pack(side="left")
        self._boton_electricidad = Boton(linea, "Cambiar en Ajustes", self._cambiar_electricidad,
                                         self.app.animador, "discreto", height=30, width=80)
        # Debajo del texto: al lado no cabría en la ventana mínima.
        self._boton_electricidad.pack(anchor="w")

    def _crear_notas(self, master) -> None:
        cuerpo = self._tarjeta(master, "Notas para la cotización", "notas").cuerpo
        self.notas = ctk.CTkTextbox(
            cuerpo, height=self._alto_notas(LINEAS_NOTAS[0]), font=tema.F_CUERPO, fg_color=tema.CAMPO, border_width=1,
            border_color=tema.BORDE_CAMPO, text_color=tema.TEXTO, corner_radius=tema.RADIO_CAMPO,
            wrap="word")
        for barra in (self.notas._x_scrollbar, self.notas._y_scrollbar):
            sin_repintado_forzado(barra)
        self.notas.pack(fill="x", pady=(4, 0))
        self.notas.bind("<KeyRelease>", lambda _e: self._al_escribir_notas(), add="+")
        self.notas.bind("<Control-Return>", self._calcular_desde_notas)
        Etiqueta(cuerpo, text="El cliente verá este texto en su cotización.",
                 font=tema.F_AYUDA, text_color=tema.TENUE, height=20, anchor="w").pack(fill="x")

    @staticmethod
    def _alto_notas(lineas: int) -> int:
        return round(lineas * tema.F_CUERPO[1] * 1.36) + 2 * tema.RADIO_CAMPO + 4

    def _al_escribir_notas(self) -> None:
        self._ajustar_notas()
        self.actualizar()

    def _ajustar_notas(self) -> None:
        """Hace crecer el cuadro con el texto, entre el mínimo y el máximo de líneas."""
        texto = self.notas.get("1.0", "end-1c")
        lineas = texto.count("\n") + 1
        if self.notas.winfo_ismapped():  # solo entonces se sabe dónde se parten las líneas
            medidas = self.notas._textbox.count("1.0", "end-1c", "displaylines")
            medidas = medidas[0] if isinstance(medidas, tuple) else medidas or 0
            lineas = max(lineas, medidas + 1)
        minimo, maximo = LINEAS_NOTAS
        alto = self._alto_notas(max(minimo, min(maximo, lineas)))
        if alto != self.notas.cget("height"):
            self.notas.configure(height=alto)

    def _crear_panel(self) -> None:
        panel = Marco(self, ancho=ANCHO_PANEL)
        panel.grid(row=1, column=1, sticky="nsew", padx=(8, tema.E3), pady=(0, tema.E3))
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(1, weight=1)

        precio = ctk.CTkFrame(panel, fg_color=tema.FONDO_PRECIO, corner_radius=tema.RADIO)
        precio.grid(row=0, column=0, sticky="ew", pady=(0, tema.E2))
        self._titulo_precio = Etiqueta(precio, text="Precio de venta", font=tema.F_CUERPO_B,
                                       text_color=tema.TENUE, height=22)
        self._titulo_precio.pack(pady=(14, 0))
        self._precio = Etiqueta(precio, text="$0.00", font=tema.F_PRECIO, height=58,
                                text_color=tema.TEXTO)
        self._precio.pack(padx=12)
        self._detalle_precio = Etiqueta(precio, text="", font=tema.F_ETIQUETA, lineas=2,
                                        text_color=tema.TEXTO, wraplength=ANCHO_PANEL - 50)
        self._detalle_precio.pack(padx=12, pady=(0, 12))

        zona = ZonaDesplazable(panel, width=ANCHO_PANEL - 22)
        zona.grid(row=1, column=0, sticky="nsew")
        desglose = Tarjeta(zona, "Desglose del precio", "grafico", self.app.animador)
        desglose.pack(fill="x", pady=(0, tema.E2))
        copiar = Boton(desglose.cabecera, "Copiar resumen", self.copiar_resumen, self.app.animador,
                       "discreto", "copiar", height=30, width=80)
        copiar.grid(row=0, column=1)
        Tooltip(copiar, "Incluye tus costos y ganancia. No lo envíes al cliente.")
        self.distribucion = Distribucion(desglose.cuerpo, self.app.animador)
        self.distribucion.pack(fill="x")

        inverso = self._inverso = Tarjeta(zona, "¿Y si cobro otro precio?", "calcular", self.app.animador)
        inverso.pack(fill="x")
        self.deseado = Campo(inverso.cuerpo, "Precio total que quieres cobrar", self.app.animador,
                             REGLAS["precio_deseado"], "Muestra cuánto ganarías o perderías con ese "
                             "total. No cambia el precio hasta que lo apliques.",
                             MONEDAS[self.app.ajustes.moneda], self._actualizar_inverso)
        self.deseado.pack(fill="x")
        self._texto_inverso = Etiqueta(inverso.cuerpo, text="", font=tema.F_ETIQUETA,
                                       text_color=tema.TENUE, justify="left", anchor="w",
                                       wraplength=ANCHO_PANEL - 80)
        self._texto_inverso.pack(fill="x", pady=8)
        self._boton_margen = Boton(inverso.cuerpo, "Usar este precio", self._aplicar_margen,
                                   self.app.animador)
        self._boton_margen.pack(fill="x")

        acciones = Marco(panel)
        acciones.grid(row=2, column=0, sticky="ew", pady=(tema.E2, 0))
        acciones.grid_columnconfigure((0, 1), weight=1, uniform="acciones")
        self.boton_guardar = Boton(acciones, "Guardar", self.guardar, self.app.animador,
                                   "primario", "guardar", height=44)
        self.boton_guardar.grid(row=0, column=0, sticky="ew", padx=(0, 4))
        self.boton_exportar = Boton(acciones, "Exportar", self.exportar, self.app.animador,
                                    nombre_icono="exportar", height=44)
        self.boton_exportar.grid(row=0, column=1, sticky="ew", padx=(4, 0))
        self._boton_perfil = Boton(acciones, "Guardar como perfil", self.guardar_perfil,
                                   self.app.animador, "enlace", height=32)
        self._boton_perfil.grid(
            row=1, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        self.progreso = ctk.CTkProgressBar(acciones, mode="indeterminate", height=4,
                                           progress_color=tema.ACENTO, fg_color=tema.NEUTRO)

    def _reacomodar(self, evento) -> None:
        """Adapta el número de columnas al ancho disponible."""
        ancho = evento.width / self.app.escala()
        columnas = max(1, min(4, int((ancho - 40) // ANCHO_MINIMO_CAMPO)))
        if columnas == 3:
            columnas = 2  # las secciones suman 2, 4 u 8 columnas: con 3 quedaría un hueco
        if columnas == self._columnas:
            return
        self._columnas = columnas
        for rejilla, widgets in self._rejillas:
            for columna in range(4):
                activa = columna < columnas
                rejilla.grid_columnconfigure(columna, weight=int(activa),
                                             uniform="campos" if activa else "")
            indice = 0
            for widget, ancho_widget in widgets:
                ocupa = min(ancho_widget, columnas)
                widget.grid(row=indice // columnas, column=indice % columnas, columnspan=ocupa,
                            sticky="new", padx=(0 if indice % columnas == 0 else 12, 0), pady=4)
                indice += ocupa

    def _asegurar_visible(self, widget) -> None:
        """Desplaza el formulario si el campo enfocado con Tab queda oculto."""
        lienzo = self.formulario._parent_canvas
        arriba = widget.winfo_rooty() - lienzo.winfo_rooty()
        abajo = arriba + widget.winfo_height()
        if 0 <= arriba and abajo <= lienzo.winfo_height():
            return
        total = max(1, self.formulario.winfo_height())
        lienzo.yview_moveto(max(0, (widget.winfo_rooty() - self.formulario.winfo_rooty() - 60) / total))

    # ================================================== Modo básico o avanzado
    def cambiar_modo(self, modo: str, animar: bool = True) -> None:
        """Muestra u oculta las opciones avanzadas; ningún valor ni el precio cambian."""
        cambia = (modo == MODO_AVANZADO) != self._zona_avanzada.abierto
        if cambia and animar and self.app.animador.reducido:
            # Sin deslizamiento, el cambio completo aparece de una sola vez.
            self.app.transicion.ejecutar(self, lambda: self._aplicar_modo(modo, animar, cambia))
        else:
            self._aplicar_modo(modo, animar, cambia)

    def _aplicar_modo(self, modo: str, animar: bool, cambia: bool) -> None:
        avanzado = modo == MODO_AVANZADO
        if modo != self.app.ajustes.modo:
            self.app.ajustes.modo = modo
            self.app.programar_guardado()
        self._conmutador.elegir(modo)
        if avanzado and not self._detalle_avanzado.abierto:
            self._detalle_avanzado.mostrar(True, animar=False)
            self._boton_detalle.reflejar()
        self._zona_basica.mostrar(not avanzado, animar)
        self._zona_avanzada.mostrar(
            avanzado, animar, self._llevar_a_avanzado if avanzado and cambia and animar else None)
        self.distribucion.simplificar(not avanzado)
        # El resumen básico junta electricidad, desgaste y reserva: el campo usa ese mismo color.
        self.campos["tiempo_h"].marcar(
            categorias.DE_CAMPO["tiempo_h"] if avanzado else (categorias.IMPRESORA,))
        if avanzado:
            self._inverso.pack(fill="x")
            self._boton_perfil.grid()
        else:
            self._inverso.pack_forget()
            self._boton_perfil.grid_remove()
        self._mostrar_ocultos()

    def preparar(self) -> None:
        """Adelanta el dibujo de la sección avanzada mientras la app está en reposo."""
        self._zona_avanzada.preparar()

    def alternar_modo(self) -> None:
        """Cambia de modo con el atajo de teclado."""
        self.cambiar_modo(MODO_BASICO if self.app.ajustes.modo == MODO_AVANZADO else MODO_AVANZADO)

    def _llevar_a_avanzado(self) -> None:
        """Desplaza el formulario si la sección recién abierta quedó fuera de la vista."""
        self.update_idletasks()
        lienzo = self.formulario._parent_canvas
        arriba = self._tarjeta_avanzada.winfo_rooty() - lienzo.winfo_rooty()
        if 0 <= arriba <= lienzo.winfo_height() - MARGEN_AL_REVELAR * self.app.escala():
            return
        total = max(1, self.formulario.winfo_height())
        origen = lienzo.yview()[0]
        destino = min(1 - lienzo.winfo_height() / total,
                      (self._tarjeta_avanzada.winfo_rooty() - self.formulario.winfo_rooty()) / total)
        self.app.animador.animar(
            "desplazar", lambda t: lienzo.yview_moveto(origen + (destino - origen) * t), 250)

    def _revelar(self, campo: Campo) -> None:
        """Abre la sección donde está un campo que hay que corregir y lo enfoca."""
        if any(self.campos[clave] is campo for clave in CAMPOS_AVANZADOS):
            self.cambiar_modo(MODO_AVANZADO, animar=False)
            self.update_idletasks()
        campo.entrada.focus_set()
        self._asegurar_visible(campo)

    def _mostrar_ocultos(self) -> None:
        """Explica en el modo básico qué más se incluye y refresca la línea de electricidad."""
        actual = float(self.app.ajustes.tarifas["electricidad_hora"])
        propia = abs(self._electricidad - actual) < 1e-9
        texto = f"Electricidad: {self._dinero(self._electricidad)} por hora"
        self._texto_electricidad.configure(text=texto if propia else f"{texto}, la de esta cotización")
        self._boton_electricidad.configure(
            text="Cambiar en Ajustes" if propia else f"Usar la de Ajustes ({self._dinero(actual)})")

        color, d = tema.TENUE, self._datos
        if any(self.campos[clave].error for clave in CAMPOS_AVANZADOS):
            texto, color = "Hay un dato por corregir en el modo avanzado.", tema.PELIGRO
        elif d is None:
            texto = ""
        else:
            partes = [f"{nombre} ({self._dinero(valor)}/h)" for nombre, valor in (
                ("electricidad", d.electricidad_hora), ("desgaste", d.desgaste_hora)) if valor]
            if d.reserva_fallos_pct:
                partes.append(f"reserva ({formatear_numero(d.reserva_fallos_pct)} %)")
            texto = f"El precio también incluye: {', '.join(partes)}." if partes else ""
            if self.notas.get("1.0", "end-1c").strip():
                texto += " La cotización lleva notas."
        self._resumen_oculto.configure(text=texto.strip(), text_color=color)

    def _cambiar_electricidad(self) -> None:
        actual = float(self.app.ajustes.tarifas["electricidad_hora"])
        if abs(self._electricidad - actual) < 1e-9:
            self.app.mostrar_vista("ajustes")
            self.app.vistas["ajustes"].enfocar_electricidad()
            return
        self._electricidad = actual
        self.actualizar()

    # ================================================== Unidades y moneda
    def _unidades_de_dinero(self) -> dict[str, str]:
        simbolo = MONEDAS[self.app.ajustes.moneda]
        return {"costo_kg": f"{simbolo}/kg", "desgaste_hora": f"{simbolo}/h", "trabajo_hora": f"{simbolo}/h",
                "costos_extras": simbolo}

    def actualizar_unidades(self) -> None:
        """Refresca el símbolo de moneda de los campos."""
        for clave, unidad in self._unidades_de_dinero().items():
            self.campos[clave].configurar(unidad)
        self.deseado.configurar(MONEDAS[self.app.ajustes.moneda])

    def fijar_unidad(self, clave: str, unidad: str) -> None:
        """Muestra un campo en otra unidad, convirtiendo lo que ya tiene escrito."""
        self.campos[clave].cambiar_unidad(unidad)

    def _recordar_unidad(self, ajuste: str, unidad: str) -> None:
        setattr(self.app.ajustes, ajuste, unidad)
        self.app.programar_guardado()

    # ================================================== Lectura y cálculo
    def _leer_datos(self) -> DatosCotizacion | None:
        """Reúne los valores; devuelve None si algún campo no es válido."""
        try:
            valores = {clave: campo.valor for clave, campo in self.campos.items() if campo.regla}
        except ErrorValidacion:
            return None
        valores["piezas"] = int(valores["piezas"])
        return DatosCotizacion(**valores, electricidad_hora=self._electricidad,
                               reserva_modo=MODO_POR_NOMBRE[self.reserva.texto])

    def actualizar(self) -> None:
        """Recalcula y refresca el resultado; se llama con cada cambio."""
        if self._cargando:
            return
        self._datos = self._leer_datos()
        self.resultado = calcular(self._datos) if self._datos else None
        self._mostrar_precio()
        self.distribucion.mostrar(self.resultado, self.app.ajustes.moneda)
        self._actualizar_inverso()
        self._mostrar_ocultos()
        if self._datos and self._tarifas_propias:
            self._recordar_tarifas(self._datos)
        self._programar_pulso()

    def _recordar_tarifas(self, datos: DatosCotizacion) -> None:
        tarifas = {clave: getattr(datos, clave) for clave in TARIFAS_DEFECTO}
        if tarifas != self.app.ajustes.tarifas:
            self.app.ajustes.tarifas = tarifas
            self.app.programar_guardado()

    def _dinero(self, valor: float) -> str:
        return formatear_dinero(valor, self.app.ajustes.moneda)

    def _mostrar_precio(self) -> None:
        r = self.resultado
        if r is None or self._datos is None:
            self.app.animador.cancelar("precio")
            self._precio_visible = 0.0
            errores = sum(bool(c.error) for c in self.campos.values())
            self._precio.configure(text="—")
            self._titulo_precio.configure(text="Precio de venta")
            self._detalle_precio.configure(
                text=f"Corrige {errores} campo{'s' if errores != 1 else ''} para ver el precio.")
            return
        piezas = self._datos.piezas
        self._titulo_precio.configure(
            text=f"Precio de venta · {piezas} piezas" if piezas > 1 else "Precio de venta sugerido")
        self._detalle_precio.configure(text=self._texto_detalle(r, self._datos))
        self._animar_precio(r.precio_venta)

    def _texto_detalle(self, r: ResultadoCotizacion, datos: DatosCotizacion) -> str:
        faltan = [nombre for clave, nombre in (("peso_g", "el peso"),
                                         ("costo_kg", "el costo del filamento"))
                  if getattr(datos, clave) <= 0]
        if faltan:
            return f"Estimación incompleta: falta{'n' * (len(faltan) > 1)} {' y '.join(faltan)}."
        ganancia = f"Ganas {self._dinero(r.ganancia_real)} ({r.ganancia_sobre_costo:.0f}% sobre el costo)"
        if datos.piezas == 1:
            return ganancia
        aprox = "" if unitario_exacto(r.precio_venta, datos.piezas) else "aprox. "
        return f"{aprox}{self._dinero(r.precio_unitario)} por pieza\n{ganancia}"

    def _animar_precio(self, destino: float, desde_cero: bool = False) -> None:
        origen = 0.0 if desde_cero else self._precio_visible

        def paso(t: float) -> None:
            self._precio_visible = origen + (destino - origen) * t
            self._precio.configure(text=self._dinero(self._precio_visible))

        self.app.animador.animar("precio", paso, 400 if desde_cero else 260)

    # ================================================== Cálculo inverso
    def _precio_deseado(self) -> float | None:
        try:
            return self.deseado.valor or None
        except ErrorValidacion:
            return None

    def _actualizar_inverso(self) -> None:
        r, precio = self.resultado, self._precio_deseado()
        margen = None
        color = tema.TENUE
        if r is None or r.costo_total <= 0:
            texto = "Completa la cotización para comparar precios."
        elif precio is None:
            texto = f"Por debajo de {self._dinero(r.costo_total)} pierdes dinero."
        else:
            analisis = analizar_precio(r.costo_total, precio)
            margen = margen_para_precio(r.costo_total, precio)
            if analisis.ganancia < 0:
                color = tema.PELIGRO
                texto = f"Perderías {self._dinero(-analisis.ganancia)}: no cubre el costo."
            else:
                color = tema.TEXTO
                texto = (f"Ganarías {self._dinero(analisis.ganancia)}: "
                         f"{analisis.sobre_costo:.1f}% sobre el costo y "
                         f"{analisis.sobre_precio:.1f}% del precio.")
                if precio % 5:
                    texto += " Al usarlo se redondeará al siguiente múltiplo de 5."
        self._texto_inverso.configure(text=texto, text_color=color)
        valido = margen is not None and margen <= REGLAS["ganancia_pct"].maximo
        self._boton_margen.configure(state="normal" if valido else "disabled")

    def _aplicar_margen(self) -> None:
        precio = self._precio_deseado()
        margen = (margen_para_precio(self.resultado.costo_total, precio)
                  if precio and self.resultado else None)
        if margen is not None:
            self._tarifas_propias = False  # es un precio puntual, no una tarifa habitual
            self.campos["ganancia_pct"].texto = formatear_numero(margen)
            self.app.avisos.mostrar(f"Ganancia ajustada a {formatear_numero(margen)}%.", "info")

    # ================================================== Estado del formulario
    def _estado(self) -> tuple:
        return (*(c.estado for c in self.campos.values()), self.tipo.texto, self.reserva.texto,
                round(self._electricidad, 9), self.notas.get("1.0", "end-1c").strip())

    def _marcar_guardado(self) -> None:
        self._instantanea = self._estado()
        self.boton_guardar.detener_pulso()

    def hay_cambios(self) -> bool:
        """Indica si el formulario difiere de lo último guardado o cargado."""
        return self._estado() != self._instantanea

    def _programar_pulso(self) -> None:
        if self._pulso:
            self.after_cancel(self._pulso)
        self._pulso = self.after(900, self._pulsar_si_hay_cambios)

    def _pulsar_si_hay_cambios(self) -> None:
        self._pulso = None
        if self.resultado and self.hay_cambios() and self._completa():
            self.boton_guardar.pulsar()

    def _completa(self) -> bool:
        return bool(self._datos and self._datos.peso_g > 0 and self._datos.costo_kg > 0)

    def _poner_notas(self, texto: str) -> None:
        self.notas.delete("1.0", "end")
        self.notas.insert("1.0", texto)
        self._ajustar_notas()

    def _poner_valores(self, valores: dict[str, float]) -> None:
        for clave, valor in valores.items():
            if clave == "electricidad_hora":
                self._electricidad = valor
            else:
                self.campos[clave].poner(valor)

    def _poner_tarifas(self, tarifas: dict[str, float | str]) -> None:
        self._poner_valores({c: float(v) for c, v in tarifas.items() if c != "reserva_modo"})
        self.reserva.texto = MODOS_RESERVA[str(tarifas["reserva_modo"])]

    def _restablecer(self) -> None:
        self._cargando = True
        for campo in self.campos.values():
            campo.texto = ""
        self.campos["piezas"].texto = "1"
        self.tipo.texto = ""
        self.deseado.texto = ""
        self.perfil.texto = SIN_PERFIL
        self._poner_notas("")
        self._poner_tarifas(self.app.ajustes.tarifas)
        self._modelo_cargado, self._tarifas_propias, self._folio = "", True, None
        self._terminar_carga("Nueva cotización",
                             "El precio se actualiza mientras escribes.")

    @staticmethod
    def _recortar(titulo: str) -> str:
        return titulo if len(titulo) <= MAX_TITULO else titulo[:MAX_TITULO - 1] + "…"

    def _terminar_carga(self, titulo: str, subtitulo: str) -> None:
        self._cargando = False
        for campo in self.campos.values():
            campo.limpiar_error()
        self._titulo.configure(text=self._recortar(titulo))
        self._subtitulo.configure(text=subtitulo)
        self._marcar_guardado()
        self.actualizar()

    def aplicar_tarifas_predeterminadas(self) -> None:
        """Refleja en una cotización nueva las tarifas editadas en Ajustes."""
        if not self._tarifas_propias:
            return
        habia_cambios = self.hay_cambios()
        self._cargando = True
        self._poner_tarifas(self.app.ajustes.tarifas)
        self._cargando = False
        if not habia_cambios:
            self._marcar_guardado()
        self.actualizar()

    def confirmar_descartar(self) -> bool:
        """Pide confirmación si se van a perder cambios."""
        if not self.hay_cambios():
            return True
        return dialogos.preguntar(
            self.app, "Hay cambios sin guardar", "Si continúas, se perderán los cambios de esta "
            "cotización.", [("Descartar cambios", "si", "peligro")]) == "si"

    # ================================================== Acciones
    def nueva(self) -> None:
        """Empieza una cotización vacía con las tarifas predeterminadas."""
        if self.confirmar_descartar():
            self._restablecer()
            self.formulario._parent_canvas.yview_moveto(0)
            self.campos["modelo"].entrada.focus_set()

    def cargar(self, cotizacion: Cotizacion, plantilla: bool = False) -> bool:
        """Carga una cotización guardada para editarla o usarla como plantilla."""
        if not self.confirmar_descartar():
            return False
        d = cotizacion.datos
        self._cargando = True
        self.campos["modelo"].texto = "" if plantilla else cotizacion.modelo
        self.campos["marca"].texto = cotizacion.marca
        self.tipo.texto = cotizacion.tipo_filamento
        self._poner_valores({clave: getattr(d, clave) for clave, campo in self.campos.items()
                             if campo.regla} | {"electricidad_hora": d.electricidad_hora})
        self.reserva.texto = MODOS_RESERVA[d.reserva_modo]
        self.deseado.texto = ""
        self.perfil.texto = SIN_PERFIL
        self._poner_notas(cotizacion.notas)
        self._tarifas_propias = False
        self._modelo_cargado = "" if plantilla else cotizacion.modelo
        if plantilla:
            self._folio = None
            self._terminar_carga("Nueva cotización", f"Plantilla: {cotizacion.modelo}")
            self.campos["modelo"].entrada.focus_set()
        else:
            self._terminar_carga(cotizacion.modelo, f"Editando · guardada el {cotizacion.fecha}")
            self._folio = (self._estado(), cotizacion.folio) if cotizacion.folio else None
        return True

    def validar_todo(self, exigir_nombre: bool = False) -> bool:
        """Comprueba todos los campos, muestra los errores y enfoca el primero."""
        requeridos = {"peso_g", "costo_kg"} | ({"modelo"} if exigir_nombre else set())
        fallidos = [campo for clave, campo in self.campos.items()
                    if not campo.comprobar(clave in requeridos)]
        if fallidos:
            self._revelar(fallidos[0])
            return False
        return True

    def calcular_ahora(self) -> None:
        """Valida todo y repite la animación del resultado (Ctrl+Enter)."""
        self.actualizar()
        if self.validar_todo() and self.resultado:
            self._animar_precio(self.resultado.precio_venta, desde_cero=True)
            self.distribucion.repetir()

    def _calcular_desde_notas(self, _evento) -> str:
        self.calcular_ahora()
        return "break"

    def _folio_actual(self) -> str:
        """El folio se mantiene mientras la cotización no cambie."""
        estado = self._estado()
        if self._folio is None or self._folio[0] != estado:
            self._folio = (estado, nuevo_folio())
        return self._folio[1]

    def _cotizacion_actual(self) -> Cotizacion:
        assert self._datos is not None and self.resultado is not None
        return Cotizacion(
            modelo=self.campos["modelo"].texto, datos=self._datos, resultado=self.resultado,
            tipo_filamento=self.tipo.texto, marca=self.campos["marca"].texto,
            notas=self.notas.get("1.0", "end-1c").strip(),
            folio=self._folio_actual(), fecha=fecha_actual())

    def _preguntar_reemplazo(self, modelo: str, versiones: int) -> str | None:
        plural = versiones > 1
        nota = "" if modelo == self._modelo_cargado else " Es distinto del modelo que abriste."
        if not self._modelo_cargado:
            nota = ""
        return dialogos.preguntar(
            self.app, f"«{modelo}» ya existe",
            f"Hay {versiones} versi{'ones guardadas' if plural else 'ón guardada'} con ese nombre."
            f"{nota}\n\n¿Quieres conservarla{'s' if plural else ''} y añadir esta, o "
            f"reemplazar{'las' if plural else 'la'}?",
            [(f"Reemplazar las {versiones} anteriores" if plural else "Reemplazar", "reemplazar", "peligro"),
             ("Añadir versión", "agregar", "primario")])

    def guardar(self) -> None:
        """Guarda la cotización en el historial."""
        if not self.validar_todo(exigir_nombre=True):
            return
        cotizacion = self._cotizacion_actual()
        historial = self.app.historial
        try:
            historial.cargar()
            versiones = historial.versiones(cotizacion.modelo)
            accion: str | None = "agregar"
            if versiones and not self.app.ajustes.guardar_historial:
                accion = self._preguntar_reemplazo(cotizacion.modelo, versiones)
            if accion is None:
                return
            if accion == "reemplazar":
                historial.reemplazar(cotizacion)
            else:
                historial.agregar(cotizacion)
        except OSError as error:
            self.app.mostrar_error_archivo("guardar el historial", error)
            return
        self._modelo_cargado = cotizacion.modelo
        self._tarifas_propias = False
        self._marcar_guardado()
        self._titulo.configure(text=self._recortar(cotizacion.modelo))
        self._subtitulo.configure(text=f"Guardada el {cotizacion.fecha} · {cotizacion.folio}")
        self.app.avisos.mostrar(f"Cotización guardada: {cotizacion.modelo}")
        self.app.avisar_historial_ilegible()

    def exportar(self) -> None:
        """Exporta la cotización a PDF, PNG o CSV."""
        if self.boton_exportar.cget("state") == "disabled" or not self.validar_todo():
            return
        eleccion = dialogos.elegir_exportacion(self.app)
        if eleccion is None:
            return
        interna, extension = eleccion
        cotizacion, ajustes = self._cotizacion_actual(), self.app.ajustes
        carpeta = DIR_COTIZACIONES if DIR_COTIZACIONES.is_dir() else Path.home()
        elegido = filedialog.asksaveasfilename(
            parent=self.app, title="Guardar cotización", initialdir=carpeta,
            initialfile=nombre_archivo(cotizacion.modelo, interna, cotizacion.folio),
            defaultextension=f".{extension}", filetypes=[(extension.upper(), f"*.{extension}")])
        if not elegido:
            return
        ruta = Path(elegido)
        if ruta.suffix.lower() != f".{extension}":
            ruta = ruta.with_name(f"{ruta.name}.{extension}")
        documento = crear_documento(cotizacion, interna, ajustes.moneda, ajustes.nombre_negocio,
                                    ajustes.vigencia_dias)
        self._ocupado(True)
        en_segundo_plano(self.app, lambda: exportar(documento, ruta),
                         self._exportacion_lista, self._exportacion_fallida)

    def _ocupado(self, activo: bool) -> None:
        self.boton_exportar.configure(state="disabled" if activo else "normal",
                                      text="Exportando…" if activo else "Exportar")
        if activo:
            self.progreso.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(8, 0))
            self.progreso.start()
        else:
            self.progreso.stop()
            self.progreso.grid_forget()

    def _exportacion_lista(self, ruta: Path) -> None:
        self._ocupado(False)
        self.app.avisos.mostrar(f"Exportado: {ruta.name}", "exito",
                                ("Abrir", lambda: os.startfile(ruta)))

    def _exportacion_fallida(self, error: Exception) -> None:
        self._ocupado(False)
        self.app.mostrar_error_archivo("exportar la cotización", error)

    def copiar_resumen(self) -> None:
        """Copia el desglose al portapapeles."""
        if not self.validar_todo():
            return
        doc = crear_documento(self._cotizacion_actual(), True, self.app.ajustes.moneda)
        filas = [*doc.detalles, *doc.partidas, ("Costo total", doc.costo_total),
                 ("Precio de venta", doc.precio)]
        texto = "\n".join([doc.modelo, *(f"{a}: {b}" for a, b in filas), doc.nota_precio])
        self.app.clipboard_clear()
        self.app.clipboard_append(texto)
        self.app.avisos.mostrar("Resumen copiado. Incluye costos y ganancia.", "info")

    # ================================================== Perfiles
    def refrescar_perfiles(self) -> None:
        """Actualiza la lista de perfiles disponibles."""
        nombres = self.app.perfiles.nombres()
        self.perfil.control.configure(values=nombres or ["Aún no hay perfiles"])
        if self.perfil.texto not in nombres:
            self.perfil.texto = SIN_PERFIL

    def _aplicar_perfil(self, nombre: str) -> None:
        perfil = self.app.perfiles.perfiles.get(nombre)
        if perfil is None:
            self.perfil.texto = SIN_PERFIL
            return
        self.aplicar_perfil(nombre, perfil)

    def aplicar_perfil(self, nombre: str, perfil: Perfil) -> None:
        """Carga material y tarifas sin tocar peso, tiempo ni piezas."""
        self._cargando = True
        self._poner_valores({clave: perfil[clave] for clave in CAMPOS_NUMERICOS})
        self.tipo.texto, self.campos["marca"].texto = (perfil[c] for c in CAMPOS_TEXTO)
        self.reserva.texto = MODOS_RESERVA[perfil["reserva_modo"]]
        self.perfil.texto = nombre
        self._tarifas_propias = False
        self._cargando = False
        self.actualizar()
        self.app.avisos.mostrar(f"Perfil aplicado: {nombre}", "info")

    def guardar_perfil(self) -> None:
        """Guarda material y tarifas actuales como perfil."""
        numericos = {c: self.campos[c] for c in CAMPOS_NUMERICOS if c in self.campos}
        invalidos = [campo for campo in numericos.values() if not campo.comprobar()]
        if invalidos:
            self._revelar(invalidos[0])
            return
        inicial = "" if self.perfil.texto == SIN_PERFIL else self.perfil.texto
        nombre = dialogos.pedir_texto(
            self.app, "Guardar perfil", "Guarda el filamento y las tarifas actuales para usarlos "
            "en otras cotizaciones.", "Nombre (por ejemplo, PLA - Ender 3)", inicial)
        if not nombre:
            return
        if nombre in self.app.perfiles.perfiles and dialogos.preguntar(
                self.app, "El perfil ya existe", f"¿Reemplazar «{nombre}» con los valores actuales?",
                [("Reemplazar", "si", "primario")]) != "si":
            return
        datos = {c: campo.valor for c, campo in numericos.items()}
        datos["electricidad_hora"] = self._electricidad
        datos |= {"tipo_filamento": self.tipo.texto, "marca": self.campos["marca"].texto,
                  "reserva_modo": MODO_POR_NOMBRE.get(self.reserva.texto, RESERVA_FILAMENTO)}
        try:
            self.app.perfiles.guardar(nombre, datos)
        except OSError as error:
            self.app.mostrar_error_archivo("guardar el perfil", error)
            return
        self.refrescar_perfiles()
        self.perfil.texto = nombre
        self.app.avisos.mostrar(f"Perfil guardado: {nombre}")

    def al_mostrar(self) -> None:
        """Se llama al entrar en la sección."""
        self.refrescar_perfiles()

    def al_cambiar_tema(self) -> None:
        """No necesita repintado manual."""
