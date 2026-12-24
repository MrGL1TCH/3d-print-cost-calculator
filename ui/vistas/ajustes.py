"""Sección de ajustes; los cambios se guardan solos."""

from __future__ import annotations

import os
from typing import TYPE_CHECKING

import customtkinter as ctk

from config.ajustes import ANIMACIONES, TEMAS
from config.constantes import (
    DIR_DATOS, MODOS_INICIALES, MODOS_RESERVA, MONEDAS, NOMBRES_MONEDA, UNIDADES_TIEMPO,
)
from logic.calculos import costo_electrico_hora
from logic.formato import formatear_dinero, formatear_numero
from logic.validaciones import REGLAS, ErrorValidacion
from ui import categorias, tema
from ui.widgets.botones import Boton
from ui.widgets.campo import Campo, CampoOpciones
from ui.widgets.ligeros import Etiqueta, Marco, ZonaDesplazable
from ui.widgets.plegable import BotonPlegable, Plegable
from ui.widgets.tarjeta import Tarjeta

if TYPE_CHECKING:
    from ui.ventana import Aplicacion

TARIFAS = {  # clave: (etiqueta, unidad; {m} es la moneda)
    "trabajo_hora": ("Tarifa por hora de tu trabajo", "{m}/h"),
    "horas_trabajo": ("Tiempo de trabajo manual por pieza", "min"),
    "desgaste_hora": ("Desgaste de la impresora", "{m}/h"),
    "ganancia_pct": ("Ganancia sobre el costo", "%"),
    "reserva_fallos_pct": ("Reserva para impresiones fallidas", "%"),
}
PESOS = {"g": "Gramos (g)", "kg": "Kilogramos (kg)"}
COLUMNAS_TARIFAS = 2
ATAJOS = [
    ("Ctrl + Enter", "Validar y calcular"), ("Ctrl + S", "Guardar cotización"),
    ("Ctrl + Mayús + S", "Guardar perfil"), ("Ctrl + N", "Nueva cotización"),
    ("Ctrl + O", "Buscar en el historial"), ("Ctrl + E", "Exportar"),
    ("Ctrl + M", "Modo básico o avanzado"), ("Ctrl + B", "Compactar el menú"),
    ("Ctrl + T", "Siguiente tema"), ("Ctrl + 1 a 4", "Cambiar de sección"),
]


def _clave(opciones: dict[str, str], nombre: str) -> str:
    return next(c for c, n in opciones.items() if n == nombre)


class VistaAjustes(Marco):
    """Preferencias generales y tarifas predeterminadas."""

    def __init__(self, master, app: Aplicacion) -> None:
        super().__init__(master)
        self.app = app
        self._cargando = True
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        cabecera = Marco(self)
        cabecera.grid(row=0, column=0, sticky="ew", padx=tema.E3, pady=(tema.E3, 12))
        Etiqueta(cabecera, text="Ajustes", font=tema.F_TITULO, text_color=tema.TEXTO).pack(
            anchor="w")
        Etiqueta(cabecera, text="Los cambios se guardan automáticamente.", height=20,
                 font=tema.F_ETIQUETA, text_color=tema.TENUE).pack(anchor="w")
        zona = ZonaDesplazable(self)
        zona.grid(row=1, column=0, sticky="nsew", padx=(tema.E3, 12), pady=(0, tema.E2))
        zona.grid_columnconfigure((0, 1), weight=1, uniform="ajustes")
        self._crear_tarifas(self._tarjeta(zona, "Tarifas predeterminadas", "dinero", 0, 0, 2))
        self._crear_electricidad(self._tarjeta(zona, "Electricidad", "rayo", 1, 0))
        self._crear_region(self._tarjeta(zona, "Moneda y unidades", "etiqueta", 1, 1))
        self._crear_apariencia(self._tarjeta(zona, "Apariencia y modo", "sol", 2, 0, 2))

        opciones = Plegable(zona, app.animador)
        BotonPlegable(zona, ("Más opciones", "Menos opciones"), opciones, app.animador,
                      "enlace").grid(row=3, column=0, columnspan=2, sticky="w", pady=(0, 8))
        opciones.grid(row=4, column=0, columnspan=2, sticky="ew")
        extra = opciones.contenido
        extra.grid_columnconfigure((0, 1), weight=1, uniform="ajustes")
        self._crear_cotizaciones(self._tarjeta(extra, "Cotizaciones", "notas", 0, 0))
        self._crear_atajos(self._tarjeta(extra, "Atajos de teclado", "teclado", 0, 1))
        self._crear_datos(self._tarjeta(extra, "Tus datos", "carpeta", 1, 0, 2))
        self._cargando = False

    def _tarjeta(self, zona, titulo: str, nombre_icono: str, fila: int, columna: int,
                 ancho: int = 1):
        tarjeta = Tarjeta(zona, titulo, nombre_icono, self.app.animador)
        tarjeta.grid(row=fila, column=columna, columnspan=ancho, sticky="nsew",
                     pady=(0, tema.E2), padx=(0 if columna == 0 else 8, 8))
        return tarjeta.cuerpo

    def _opciones(self, cuerpo, etiqueta: str, valores: list[str], comando, ayuda: str = ""):
        campo = CampoOpciones(cuerpo, etiqueta, valores, ayuda=ayuda)
        campo.control.configure(command=comando)
        campo.pack(fill="x", pady=4)
        return campo

    # ---------- Construcción ----------
    def _crear_apariencia(self, cuerpo) -> None:
        cuerpo.grid_columnconfigure((0, 1, 2), weight=1, uniform="apariencia")
        self.tema = CampoOpciones(
            cuerpo, "Tema", list(TEMAS.values()),
            ayuda="SparkX i7 y Ender-3 V3 SE se inspiran en los colores de esas impresoras.")
        self.tema.control.configure(command=lambda n: self.app.cambiar_tema(_clave(TEMAS, n)))
        self.animaciones = CampoOpciones(
            cuerpo, "Animaciones", list(ANIMACIONES.values()),
            ayuda="«Igual que Windows» respeta la opción de efectos de animación del sistema.")
        self.animaciones.control.configure(command=self._cambiar_animaciones)
        self.modo = CampoOpciones(
            cuerpo, "Modo al abrir la app", list(MODOS_INICIALES.values()),
            ayuda="El modo básico muestra solo lo esencial. El precio es el mismo en ambos.")
        self.modo.control.configure(command=self._cambiar_modo_inicial)
        for columna, campo in enumerate((self.tema, self.animaciones, self.modo)):
            campo.grid(row=0, column=columna, sticky="new", pady=4, padx=(12 if columna else 0, 0))

    def _crear_electricidad(self, cuerpo) -> None:
        simbolo = MONEDAS[self.app.ajustes.moneda]
        self.consumo = Campo(cuerpo, "Consumo de la impresora", self.app.animador, REGLAS["watts"],
                             "Consumo promedio al imprimir. Más watts, más costo de electricidad.",
                             "W", self._cambiar_electricidad,
                             categorias=categorias.DE_CAMPO["watts"])
        self.precio_kwh = Campo(cuerpo, "Precio de la electricidad", self.app.animador,
                                REGLAS["tarifa_kwh"], "Lo que pagas por cada kWh. Búscalo en tu "
                                "recibo de luz.", f"{simbolo}/kWh", self._cambiar_electricidad,
                                categorias=categorias.DE_CAMPO["tarifa_kwh"])
        self.consumo.pack(fill="x", pady=4)
        self.precio_kwh.pack(fill="x", pady=4)
        self._costo_hora = Etiqueta(cuerpo, text="", font=tema.F_CUERPO_B, anchor="w",
                                    text_color=tema.TEXTO, height=22)
        self._costo_hora.pack(fill="x", pady=(8, 0))
        self._nota_electricidad = Etiqueta(
            cuerpo, text="", font=tema.F_AYUDA, text_color=tema.TENUE, justify="left", anchor="w",
            wraplength=340)
        self._nota_electricidad.pack(fill="x")

    def _crear_region(self, cuerpo) -> None:
        self.moneda = self._opciones(cuerpo, "Moneda", list(NOMBRES_MONEDA.values()),
                                     lambda n: self._cambiar_moneda(_clave(NOMBRES_MONEDA, n)),
                                     "Solo cambia el símbolo: no convierte importes.")
        self.unidad = self._opciones(cuerpo, "Unidad de peso", list(PESOS.values()),
                                     lambda n: self.app.cotizar.fijar_unidad(
                                         "peso_g", _clave(PESOS, n)))

    def _crear_tarifas(self, cuerpo) -> None:
        Etiqueta(cuerpo, text="Se usan en las cotizaciones nuevas. Las guardadas no cambian.", font=tema.F_AYUDA,
                 text_color=tema.TENUE, height=20, anchor="w").pack(fill="x")
        rejilla = Marco(cuerpo)
        rejilla.pack(fill="x")
        rejilla.grid_columnconfigure(tuple(range(COLUMNAS_TARIFAS)), weight=1, uniform="tarifas")
        self.tarifas: dict[str, Campo] = {}
        for indice, (clave, (etiqueta, unidad)) in enumerate(TARIFAS.items()):
            campo = Campo(rejilla, etiqueta, self.app.animador, REGLAS[clave],
                          unidad=unidad.format(m=MONEDAS[self.app.ajustes.moneda]),
                          al_cambiar=self._cambiar_tarifas,
                          categorias=categorias.DE_CAMPO.get(clave, ()),
                          unidades=UNIDADES_TIEMPO if clave == "horas_trabajo" else None,
                          al_cambiar_unidad=lambda u: self.app.cotizar.fijar_unidad(
                              "horas_trabajo", u))
            columna = indice % COLUMNAS_TARIFAS
            campo.grid(row=indice // COLUMNAS_TARIFAS, column=columna, sticky="new", pady=4,
                       padx=(12 if columna else 0, 0))
            self.tarifas[clave] = campo
        self.reserva = CampoOpciones(rejilla, "Calcular la reserva sobre",
                                     list(MODOS_RESERVA.values()), categoria=categorias.RESERVA)
        self.reserva.control.configure(command=lambda _n: self._cambiar_tarifas())
        self.reserva.grid(row=2, column=1, sticky="new", padx=(12, 0), pady=4)

    def _crear_cotizaciones(self, cuerpo) -> None:
        self.negocio = Campo(cuerpo, "Nombre de tu negocio", self.app.animador,
                             ayuda="Aparece en el encabezado de la cotización para el cliente.",
                             al_cambiar=self._cambiar_cotizaciones)
        self.negocio.pack(fill="x", pady=4)
        self.vigencia = Campo(cuerpo, "Vigencia de la cotización", self.app.animador,
                              REGLAS["vigencia_dias"], unidad="días",
                              ayuda="Aparece al pie de la cotización del cliente.",
                              al_cambiar=self._cambiar_cotizaciones)
        self.vigencia.pack(fill="x", pady=4)
        self.versiones = ctk.CTkSwitch(
            cuerpo, text="Si el nombre ya existe, guardar\notra versión sin preguntar", font=tema.F_ETIQUETA,
            text_color=tema.TEXTO, progress_color=tema.ACENTO, fg_color=tema.BORDE_CAMPO,
            command=self._cambiar_cotizaciones)
        self.versiones.pack(anchor="w", pady=(12, 0))
        Etiqueta(cuerpo, text="Si está apagado, la app te pregunta qué hacer.",
                 font=tema.F_AYUDA, text_color=tema.TENUE, height=20, wraplength=340,
                 justify="left", anchor="w").pack(fill="x")

    def _crear_atajos(self, cuerpo) -> None:
        cuerpo.grid_columnconfigure(1, weight=1)
        for fila, (teclas, accion) in enumerate(ATAJOS):
            Etiqueta(cuerpo, text=teclas, font=tema.F_CUERPO_B, text_color=tema.TEXTO,
                     height=26).grid(row=fila, column=0, sticky="w", padx=(0, 16))
            Etiqueta(cuerpo, text=accion, font=tema.F_ETIQUETA, text_color=tema.TENUE,
                     height=26).grid(row=fila, column=1, sticky="w")

    def _crear_datos(self, cuerpo) -> None:
        Etiqueta(cuerpo, text="El historial, los perfiles, los ajustes y los respaldos se "
                 "guardan solo en tu equipo.", font=tema.F_ETIQUETA, text_color=tema.TENUE,
                 wraplength=340, justify="left", anchor="w").pack(fill="x", pady=(0, 12))
        Boton(cuerpo, "Abrir carpeta de datos", self._abrir_datos, self.app.animador,
              nombre_icono="carpeta").pack(anchor="w")

    # ---------- Eventos ----------
    def _cambiar_animaciones(self, nombre: str) -> None:
        self.app.ajustes.animaciones = _clave(ANIMACIONES, nombre)
        self.app.animador.configurar(self.app.ajustes.animaciones)
        self.app.programar_guardado()

    def _cambiar_modo_inicial(self, nombre: str) -> None:
        self.app.ajustes.modo_inicial = _clave(MODOS_INICIALES, nombre)
        self.app.programar_guardado()

    def _cambiar_electricidad(self) -> None:
        if self._cargando:
            return
        a = self.app.ajustes
        if not self.consumo.error and not self.precio_kwh.error:
            a.consumo_w = self.consumo.valor if self.consumo.texto else None
            a.precio_kwh = self.precio_kwh.valor if self.precio_kwh.texto else None
            if a.consumo_w is not None and a.precio_kwh is not None:
                costo = round(costo_electrico_hora(a.consumo_w, a.precio_kwh), 6)
                a.tarifas = {**a.tarifas, "electricidad_hora": costo}
                self.app.cotizar.aplicar_tarifas_predeterminadas()
            self.app.programar_guardado()
        self._mostrar_electricidad()

    def _mostrar_electricidad(self) -> None:
        a = self.app.ajustes
        costo = float(a.tarifas["electricidad_hora"])
        self._costo_hora.configure(text=f"Costo: {formatear_dinero(costo, a.moneda)} por hora")
        if a.consumo_w is None or a.precio_kwh is None:
            nota = ("Es la tarifa que ya tenías. Llena ambos datos para recalcularla." if costo
                    else "Llena ambos datos para incluir la electricidad en el precio.")
        else:
            nota = "Se aplica a las cotizaciones nuevas."
        self._nota_electricidad.configure(text=nota)

    def enfocar_electricidad(self) -> None:
        """Lleva el cursor al consumo de la impresora."""
        self.consumo.entrada.focus_set()

    def _cambiar_moneda(self, moneda: str) -> None:
        self.app.ajustes.moneda = moneda
        for clave, campo in self.tarifas.items():
            if clave != "horas_trabajo":
                campo.configurar(unidad=TARIFAS[clave][1].format(m=MONEDAS[moneda]))
        self.precio_kwh.configurar(f"{MONEDAS[moneda]}/kWh")
        self._mostrar_electricidad()
        self.app.cotizar.actualizar_unidades()
        self.app.cotizar.actualizar()
        self.app.programar_guardado()

    def _cambiar_tarifas(self) -> None:
        if self._cargando:
            return
        try:
            nuevas: dict[str, float | str] = {c: campo.valor for c, campo in self.tarifas.items()}
        except ErrorValidacion:
            return
        nuevas["electricidad_hora"] = self.app.ajustes.tarifas["electricidad_hora"]
        nuevas["reserva_modo"] = _clave(MODOS_RESERVA, self.reserva.texto)
        self.app.ajustes.tarifas = nuevas
        self.app.cotizar.aplicar_tarifas_predeterminadas()
        self.app.programar_guardado()

    def _cambiar_cotizaciones(self) -> None:
        if self._cargando:
            return
        ajustes = self.app.ajustes
        ajustes.nombre_negocio = self.negocio.texto[:80]
        ajustes.guardar_historial = bool(self.versiones.get())
        if not self.vigencia.error:
            ajustes.vigencia_dias = int(self.vigencia.valor)
        self.app.programar_guardado()

    def _abrir_datos(self) -> None:
        DIR_DATOS.mkdir(parents=True, exist_ok=True)
        os.startfile(DIR_DATOS)

    def al_mostrar(self) -> None:
        """Muestra los valores vigentes."""
        a = self.app.ajustes
        self._cargando = True
        self.tema.texto, self.animaciones.texto = TEMAS[a.tema], ANIMACIONES[a.animaciones]
        self.moneda.texto, self.unidad.texto = NOMBRES_MONEDA[a.moneda], PESOS[a.unidad_peso]
        self.tarifas["horas_trabajo"].cambiar_unidad(a.unidad_trabajo, avisar=False)
        for clave, campo in self.tarifas.items():
            campo.poner(float(a.tarifas[clave]))
        self.reserva.texto = MODOS_RESERVA[str(a.tarifas["reserva_modo"])]
        for campo, valor in ((self.consumo, a.consumo_w), (self.precio_kwh, a.precio_kwh)):
            campo.texto = "" if valor is None else formatear_numero(valor)
        self._mostrar_electricidad()
        self.modo.texto = MODOS_INICIALES[a.modo_inicial]
        self.negocio.texto = a.nombre_negocio
        self.vigencia.texto = str(a.vigencia_dias)
        (self.versiones.select if a.guardar_historial else self.versiones.deselect)()
        self._cargando = False

    def al_cambiar_tema(self) -> None:
        """Refleja el tema si se cambió desde el menú o con el atajo."""
        self.tema.texto = TEMAS[self.app.ajustes.tema]
