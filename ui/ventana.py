"""Ventana principal: navegación, atajos, tema y servicios compartidos."""

from __future__ import annotations

import logging
import re
import tkinter as tk
from pathlib import Path

import customtkinter as ctk

from config.ajustes import TEMAS, RepositorioAjustes
from config.constantes import (
    APP_NOMBRE, APP_VERSION, DIR_DATOS, MODO_ULTIMO, NOMBRE_CONFIG, NOMBRE_HISTORIAL,
    NOMBRE_PERFILES,
)
from data.historial import RepositorioHistorial
from data.perfiles import RepositorioPerfiles
from ui import tema
from ui.animaciones import Animador
from ui.iconos import actualizar_iconos
from ui.repintado import evitar_repintado_total
from ui.velo import Transicion
from ui.vistas.ajustes import VistaAjustes
from ui.vistas.cotizar import VistaCotizar
from ui.vistas.historial import VistaHistorial
from ui.vistas.perfiles import VistaPerfiles
from ui.widgets.avisos import GestorAvisos
from ui.widgets.botones import Boton
from ui.widgets.ligeros import Etiqueta, Marco
from ui.widgets.tooltip import Tooltip

log = logging.getLogger(__name__)

ANCHO_INICIAL, ALTO_INICIAL = 1280, 820
ANCHO_MINIMO, ALTO_MINIMO = 900, 620
LATERAL_ANCHO, LATERAL_COMPACTO = 190, 68
UMBRAL_COMPACTO = 1140
PAUSA_REDIMENSION_MS = 150
DURACION_LATERAL_MS = 200
PAUSA_PREPARAR_MS = 500
PAUSA_PREPARAR_VISTAS_MS = 900  # sin cambios de tamaño durante este tiempo
PAUSA_ENTRE_VISTAS_MS = 120
ICONOS_TEMA = {"light": "sol", "dark": "luna"}
SECCIONES = {
    "cotizar": ("Cotizar", "calcular", VistaCotizar),
    "historial": ("Historial", "historial", VistaHistorial),
    "perfiles": ("Perfiles", "perfil", VistaPerfiles),
    "ajustes": ("Ajustes", "ajustes", VistaAjustes),
}


class Aplicacion(ctk.CTk):
    """Coordina las secciones y los datos del usuario."""

    def __init__(self, carpeta_datos: Path = DIR_DATOS) -> None:
        self._repo_ajustes = RepositorioAjustes(carpeta_datos / NOMBRE_CONFIG)
        self.ajustes = self._repo_ajustes.cargar()
        if self.ajustes.modo_inicial != MODO_ULTIMO:
            self.ajustes.modo = self.ajustes.modo_inicial
        self.historial = RepositorioHistorial(carpeta_datos / NOMBRE_HISTORIAL)
        self.perfiles = RepositorioPerfiles(carpeta_datos / NOMBRE_PERFILES)
        ctk.set_appearance_mode(tema.activar(self.ajustes.tema))
        super().__init__(fg_color=tema.FONDO)
        self.animador = Animador(self)
        self.animador.configurar(self.ajustes.animaciones)
        self.transicion = Transicion(self, self.animador)
        self.avisos = GestorAvisos(self, self.animador)
        self._guardado: str | None = None
        self._compacto = False
        self._estrecha = False  # la ventana no tiene ancho para el menú completo
        self._vista_actual = ""
        self._tema_visible = ctk.get_appearance_mode()

        self.title(APP_NOMBRE)
        self.minsize(ANCHO_MINIMO, ALTO_MINIMO)
        self._aplicar_geometria()
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._crear_lateral()
        exterior = Marco(self)
        exterior.grid(row=0, column=1, sticky="nsew")
        exterior.bind("<Configure>", self._programar_ajuste)
        self._contenedor = Marco(exterior)
        self._tamano: tuple[int, int] = (0, 0)
        self._ajuste: str | None = None
        self._lugar: tuple[int, ...] = ()
        self._preparacion: str | None = None
        self._cargar_datos()
        self.vistas = {clave: clase(self._contenedor, self)
                       for clave, (_, _, clase) in SECCIONES.items()}
        self.mostrar_vista("cotizar")
        self._registrar_atajos()
        self.bind("<Configure>", self._al_redimensionar, add="+")
        self.protocol("WM_DELETE_WINDOW", self.cerrar)
        self._vigilar_tema()
        self.update_idletasks()
        evitar_repintado_total(self)
        self._aparecer()
        self.after(PAUSA_PREPARAR_MS, self.cotizar.preparar)

    # ================================================== Ventana
    def escala(self) -> float:
        """Escala de pantalla (1.0 = 100 %)."""
        return ctk.ScalingTracker.get_widget_scaling(self)

    def _aplicar_geometria(self) -> None:
        guardada = re.fullmatch(r"(\d+)x(\d+)", self.ajustes.geometria)
        ancho, alto = map(int, guardada.groups()) if guardada else (ANCHO_INICIAL, ALTO_INICIAL)
        escala = self.escala()
        ancho = max(ANCHO_MINIMO, min(ancho, int(self.winfo_screenwidth() / escala)))
        alto = max(ALTO_MINIMO, min(alto, int(self.winfo_screenheight() / escala) - 80))
        x = max(0, int((self.winfo_screenwidth() - ancho * escala) / 2))
        y = max(0, int((self.winfo_screenheight() - alto * escala) / 2) - 30)
        self.geometry(f"{ancho}x{alto}+{x}+{y}")

    def _aparecer(self) -> None:
        if self.animador.reducido:
            return
        self.attributes("-alpha", 0.0)
        self.animador.animar("ventana", lambda t: self.attributes("-alpha", t), 350)
        # Garantía de que la ventana nunca quede transparente.
        self.after(1200, lambda: self.attributes("-alpha", 1.0))

    def _crear_lateral(self) -> None:
        self._lateral = ctk.CTkFrame(self, fg_color=tema.LATERAL, corner_radius=0,
                                     width=LATERAL_ANCHO)
        self._lateral.grid(row=0, column=0, sticky="ns")
        self._lateral.grid_propagate(False)
        self._lateral.pack_propagate(False)
        self._boton_menu = Boton(self._lateral, "Costos 3D", self.alternar_lateral, self.animador,
                                 "nav", "menu", anchor="w", height=42)
        self._boton_menu.pack(fill="x", padx=10, pady=(tema.E2, tema.E2))
        self._ayudas = {"menu": Tooltip(self._boton_menu, "")}
        self._navegacion: dict[str, Boton] = {}
        for clave, (texto, nombre_icono, _) in SECCIONES.items():
            boton = Boton(self._lateral, texto, lambda c=clave: self.mostrar_vista(c),
                          self.animador, "nav", nombre_icono, anchor="w", height=42)
            boton.pack(fill="x", padx=10, pady=2)
            self._navegacion[clave] = boton
            self._ayudas[clave] = Tooltip(boton, "")
        self._version = Etiqueta(self._lateral, text=f"v{APP_VERSION}", font=tema.F_AYUDA,
                                 text_color=tema.NAV_TEXTO)
        self._version.pack(side="bottom", pady=(0, 10))
        self._boton_tema = Boton(self._lateral, "", self.alternar_tema, self.animador, "nav",
                                 "sol", anchor="w", height=42)
        self._boton_tema.pack(side="bottom", fill="x", padx=10, pady=4)
        self._ayudas["tema"] = Tooltip(self._boton_tema, "")
        self._aplicar_lateral(animar=False)

    def _programar_ajuste(self, evento) -> None:
        """Reacomoda el contenido una vez, al terminar de cambiar el tamaño.

        Redibujar todos los controles en cada píxel haría lento arrastrar el borde.
        """
        primera_vez = self._tamano == (0, 0)
        self._tamano = (evento.width, evento.height)
        if self._ajuste:
            self.after_cancel(self._ajuste)
        self._ajuste = self.after(1 if primera_vez else PAUSA_REDIMENSION_MS,
                                  self._ajustar_contenido)

    def _ajustar_contenido(self) -> None:
        self._ajuste = None
        ancho, alto = self._tamano

        def cambio() -> None:
            # Se usa place() de Tk porque el de customtkinter no admite medidas en píxeles.
            tk.Place.place_configure(self._contenedor, x=0, y=0, width=ancho, height=alto)

        self.transicion.ejecutar(self._contenedor.master, cambio)
        self._programar_preparacion()

    def _programar_preparacion(self, claves: tuple[str, ...] = ()) -> None:
        if self._preparacion:
            self.after_cancel(self._preparacion)
        espera = PAUSA_ENTRE_VISTAS_MS if claves else PAUSA_PREPARAR_VISTAS_MS
        self._preparacion = self.after(
            espera, lambda: self._preparar_vistas(claves or tuple(self.vistas)))

    def _preparar_vistas(self, claves: tuple[str, ...]) -> None:
        """Acomoda en reposo, detrás de la actual, las secciones ocultas: así abren sin espera."""
        self._preparacion = None
        clave, *resto = claves
        if clave != self._vista_actual:
            vista = self.vistas[clave]
            vista.place(x=0, y=0, relwidth=1, relheight=1)
            vista.lower()
            vista.update_idletasks()
            self.after(PAUSA_ENTRE_VISTAS_MS // 2, lambda: (
                None if clave == self._vista_actual else vista.place_forget()))
        if resto:
            self._programar_preparacion(tuple(resto))

    def _al_redimensionar(self, evento) -> None:
        if evento.widget is not self:
            return
        lugar = (evento.x, evento.y, evento.width, evento.height)
        if lugar != self._lugar:  # el velo no sigue a la ventana: se quita si esta se mueve
            self._lugar = lugar
            self.transicion.terminar()
        estrecha = evento.width / self.escala() < UMBRAL_COMPACTO
        if estrecha != self._estrecha:
            self._estrecha = estrecha
            self._aplicar_lateral(animar=False)

    def alternar_lateral(self) -> None:
        """Reduce el menú a sus iconos o lo muestra completo, y recuerda la preferencia."""
        if self._estrecha:
            self.avisos.mostrar("Ensancha la ventana para ver el menú completo.", "info")
            return
        self.ajustes.lateral_compacto = not self.ajustes.lateral_compacto
        self.programar_guardado()
        self._aplicar_lateral()

    def _aplicar_lateral(self, animar: bool = True) -> None:
        compacto = self._estrecha or self.ajustes.lateral_compacto
        self._compacto = compacto
        self.animador.cancelar("lateral")
        origen = self._lateral.cget("width")
        destino = LATERAL_COMPACTO if compacto else LATERAL_ANCHO
        if compacto:
            self._pintar_lateral()  # el texto se quita antes de estrechar y se pone al terminar
        if not animar or origen == destino:
            self._lateral.configure(width=destino)
            self._pintar_lateral()
            return
        self.animador.animar(
            "lateral", lambda t: self._lateral.configure(width=round(origen + (destino - origen) * t)),
            DURACION_LATERAL_MS, self._pintar_lateral)

    def _pintar_lateral(self) -> None:
        compacto = self._compacto
        textos = {"menu": "Costos 3D"} | {c: s[0] for c, s in SECCIONES.items()}
        for clave, boton in {"menu": self._boton_menu, **self._navegacion}.items():
            boton.configure(text="" if compacto else textos[clave],
                            anchor="center" if compacto else "w")
            self._ayudas[clave].texto = textos[clave] if compacto else ""
        self._ayudas["menu"].texto = "Mostrar el menú" if compacto else "Compactar el menú"
        self._pintar_boton_tema()

    # ================================================== Navegación
    @property
    def cotizar(self) -> VistaCotizar:
        """Sección de cotización."""
        return self.vistas["cotizar"]

    def mostrar_vista(self, clave: str) -> None:
        """Cambia de sección con un fundido corto."""
        if clave == self._vista_actual:
            return
        for nombre, boton in self._navegacion.items():
            boton.cambiar_variante("nav_activo" if nombre == clave else "nav")

        def cambio() -> None:
            if self._vista_actual:
                self.vistas[self._vista_actual].place_forget()
            self._vista_actual = clave
            vista = self.vistas[clave]
            vista.al_mostrar()
            vista.place(x=0, y=0, relwidth=1, relheight=1)
            vista.lift()

        self.transicion.ejecutar(self._contenedor, cambio)

    def abrir_historial(self) -> None:
        """Muestra el historial con el cursor en el buscador."""
        self.mostrar_vista("historial")
        self.vistas["historial"].enfocar_busqueda()

    def _registrar_atajos(self) -> None:
        # Tk asigna estas teclas a funciones de edición (Ctrl+T intercambia letras, etc.).
        for clase in ("Entry", "Text", "TEntry"):
            for tecla in "netodkb":
                self.unbind_class(clase, f"<Control-{tecla}>")
        acciones = {
            "n": self.cotizar.nueva, "e": self.cotizar.exportar, "o": self.abrir_historial,
            "t": self.alternar_tema, "b": self.alternar_lateral, "m": self.cotizar.alternar_modo,
            "Return": self.cotizar.calcular_ahora,
        }
        solo_cotizar = {"n", "e", "m", "Return"}
        for tecla, accion in acciones.items():
            for variante in {tecla, tecla.upper() if len(tecla) == 1 else tecla}:
                self.bind(f"<Control-{variante}>",
                          lambda _e, a=accion, v=tecla in solo_cotizar: self._atajo(a, v))
        for variante in "sS":
            self.bind(f"<Control-{variante}>", lambda e: self._atajo(
                self.cotizar.guardar_perfil if e.state & 0x1 else self.cotizar.guardar, True))
        for indice, clave in enumerate(SECCIONES, start=1):
            self.bind(f"<Control-Key-{indice}>", lambda _e, c=clave: self._atajo(
                lambda: self.mostrar_vista(c)))

    def _atajo(self, accion, en_cotizar: bool = False) -> None:
        if self.grab_current() is not None:
            return  # hay un diálogo abierto
        if en_cotizar:
            self.mostrar_vista("cotizar")
        accion()

    # ================================================== Tema
    def _pintar_boton_tema(self) -> None:
        activo = tema.tema_activo()
        self._boton_tema._icono = ICONOS_TEMA.get(activo, "paleta")
        self._boton_tema.cambiar_variante("nav")
        self._ayudas["tema"].texto = (
            f"Tema: {TEMAS[activo]}. Haz clic para usar {TEMAS[self._siguiente_tema()]}.")
        self._boton_tema.configure(text="" if self._compacto else TEMAS[activo],
                                   anchor="center" if self._compacto else "w")

    @staticmethod
    def _siguiente_tema() -> str:
        claves = [clave for clave in TEMAS if clave != "system"]
        return claves[(claves.index(tema.tema_activo()) + 1) % len(claves)]

    def alternar_tema(self) -> None:
        """Pasa al siguiente tema de la lista."""
        self.cambiar_tema(self._siguiente_tema())

    def cambiar_tema(self, preferencia: str) -> None:
        """Aplica el tema con un fundido breve y recuerda la preferencia."""
        self.ajustes.tema = preferencia
        self.programar_guardado()

        def aplicar() -> None:
            tema_previo, modo_previo = tema.tema_activo(), ctk.get_appearance_mode()
            modo = tema.activar(preferencia)
            actualizar_iconos()
            ctk.set_appearance_mode(modo)
            if tema.tema_activo() != tema_previo and ctk.get_appearance_mode() == modo_previo:
                # customtkinter solo repinta al pasar de claro a oscuro o al revés.
                ctk.AppearanceModeTracker.update_callbacks()
            self._al_cambiar_tema()

        self.transicion.ejecutar(self, aplicar)

    def _al_cambiar_tema(self) -> None:
        self._tema_visible = ctk.get_appearance_mode()
        self._pintar_boton_tema()
        for vista in self.vistas.values():
            vista.al_cambiar_tema()

    def _vigilar_tema(self) -> None:
        """Detecta cambios de tema hechos en Windows cuando se usa «Sistema»."""
        if ctk.get_appearance_mode() != self._tema_visible:
            self._al_cambiar_tema()
        self.after(2000, self._vigilar_tema)

    # ================================================== Datos y errores
    def _cargar_datos(self) -> None:
        for repositorio, accion in ((self.historial, "leer el historial"),
                                    (self.perfiles, "leer los perfiles")):
            try:
                repositorio.cargar()
            except OSError as error:
                log.exception("No se pudo %s", accion)
                self.after(600, lambda a=accion, e=error: self.mostrar_error_archivo(a, e))
        avisos = [r.aviso for r in (self._repo_ajustes, self.historial, self.perfiles) if r.aviso]
        self.historial.aviso = None
        if avisos:
            self.after(600, lambda: self.avisos.mostrar("\n".join(avisos), "error"))

    def avisar_historial_ilegible(self) -> None:
        """Informa una sola vez si el historial tuvo que respaldarse."""
        if self.historial.aviso:
            self.avisos.mostrar(self.historial.aviso, "error")
            self.historial.aviso = None

    def programar_guardado(self) -> None:
        """Guarda los ajustes tras una pausa, en lugar de hacerlo con cada tecla."""
        if self._guardado:
            self.after_cancel(self._guardado)
        self._guardado = self.after(600, self._guardar_ajustes)

    def _guardar_ajustes(self) -> None:
        self._guardado = None
        try:
            self._repo_ajustes.guardar(self.ajustes)
        except OSError as error:
            self.mostrar_error_archivo("guardar tus ajustes", error)

    def mostrar_error_archivo(self, accion: str, error: Exception) -> None:
        """Explica un fallo de archivos en lenguaje claro y lo registra."""
        log.error("No se pudo %s: %r", accion, error)
        if isinstance(error, PermissionError):
            motivo = ("El archivo está abierto en otro programa (como Excel) o la carpeta no "
                      "permite escribir. Ciérralo e inténtalo de nuevo.")
        else:
            motivo = "Revisa si queda espacio en el disco e inténtalo de nuevo."
        self.avisos.mostrar(f"No pude {accion}. {motivo}", "error")

    def report_callback_exception(self, tipo, valor, traza) -> None:
        """Registra errores inesperados sin cerrar la aplicación."""
        log.critical("Error no controlado", exc_info=(tipo, valor, traza))
        self.avisos.mostrar("Algo salió mal, pero tu cotización sigue abierta. Guardé el "
                            "detalle en la carpeta de datos.", "error")

    def cerrar(self) -> None:
        """Cierra tras confirmar cambios pendientes y guardar los ajustes."""
        if self.grab_current() is not None or not self.cotizar.confirmar_descartar():
            return
        if self.state() == "normal":
            escala = self.escala()
            self.ajustes.geometria = (f"{round(self.winfo_width() / escala)}x"
                                      f"{round(self.winfo_height() / escala)}")
        if self._guardado:
            self.after_cancel(self._guardado)
        try:
            self._repo_ajustes.guardar(self.ajustes)
        except OSError:
            log.exception("No se pudieron guardar los ajustes al cerrar")
        self.transicion.terminar()
        self.animador.cancelar_todo()
        self.destroy()
