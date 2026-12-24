"""Sección de perfiles de impresora y material."""

from __future__ import annotations

from typing import TYPE_CHECKING

from config.constantes import MODOS_RESERVA
from data.perfiles import Perfil
from logic.formato import formatear_dinero, formatear_numero
from ui import tema
from ui.widgets import dialogos
from ui.widgets.botones import Boton
from ui.widgets.ligeros import Etiqueta, Marco, ZonaDesplazable
from ui.widgets.tarjeta import Tarjeta

if TYPE_CHECKING:
    from ui.ventana import Aplicacion


class VistaPerfiles(Marco):
    """Lista de perfiles guardados."""

    def __init__(self, master, app: Aplicacion) -> None:
        super().__init__(master)
        self.app = app
        self._mostrado: tuple | None = None
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        cabecera = Marco(self)
        cabecera.grid(row=0, column=0, sticky="ew", padx=tema.E3, pady=(tema.E3, 12))
        Etiqueta(cabecera, text="Perfiles", font=tema.F_TITULO, text_color=tema.TEXTO).pack(
            anchor="w")
        Etiqueta(cabecera, text="Combinaciones de filamento y tarifas listas para usar.",
                 font=tema.F_ETIQUETA, height=20, text_color=tema.TENUE).pack(anchor="w")
        self.lista = ZonaDesplazable(self)
        self.lista.grid(row=1, column=0, sticky="nsew", padx=(tema.E3, 12), pady=(0, tema.E2))

    def al_mostrar(self) -> None:
        """Vuelve a dibujar la lista solo si cambiaron los perfiles o la moneda."""
        estado = (self.app.ajustes.moneda, repr(self.app.perfiles.perfiles))
        if estado == self._mostrado:
            return
        self._mostrado = estado
        for widget in self.lista.winfo_children():
            widget.destroy()
        nombres = self.app.perfiles.nombres()
        for nombre in nombres:
            self._tarjeta(nombre, self.app.perfiles.perfiles[nombre])
        if not nombres:
            Etiqueta(self.lista, text="Aún no hay perfiles.\nEn Cotizar, ajusta tus tarifas y "
                     "elige «Guardar como perfil».", font=tema.F_CUERPO,
                     text_color=tema.TENUE).pack(pady=80)

    def _tarjeta(self, nombre: str, perfil: Perfil) -> None:
        tarjeta = Tarjeta(self.lista, nombre, "perfil", self.app.animador)
        tarjeta.pack(fill="x", pady=(0, 12), padx=(0, 8))
        Boton(tarjeta.cabecera, "Usar", lambda: self._usar(nombre, perfil), self.app.animador,
              "primario", width=80, height=34).grid(row=0, column=1, padx=8)
        Boton(tarjeta.cabecera, "Eliminar", lambda: self._eliminar(nombre), self.app.animador,
              "peligro", width=90, height=34).grid(row=0, column=2)
        moneda = self.app.ajustes.moneda
        material = " · ".join(v for v in (perfil["tipo_filamento"], perfil["marca"]) if v)
        partes = [
            material, f"Filamento {formatear_dinero(perfil['costo_kg'], moneda)}/kg",
            f"Electricidad {formatear_dinero(perfil['electricidad_hora'], moneda)}/h",
            f"Desgaste {formatear_dinero(perfil['desgaste_hora'], moneda)}/h",
            f"Trabajo manual: {formatear_numero(round(perfil['horas_trabajo'] * 60, 2))} min a "
            f"{formatear_dinero(perfil['trabajo_hora'], moneda)}/h",
            f"Impresiones fallidas {formatear_numero(perfil['reserva_fallos_pct'])}% "
            f"({MODOS_RESERVA[perfil['reserva_modo']].lower()})",
            f"Ganancia {formatear_numero(perfil['ganancia_pct'])}%"]
        Etiqueta(tarjeta.cuerpo, text="   |   ".join(p for p in partes if p),
                 font=tema.F_ETIQUETA, text_color=tema.TENUE, justify="left", anchor="w",
                 wraplength=720).pack(fill="x")

    def _usar(self, nombre: str, perfil: Perfil) -> None:
        self.app.mostrar_vista("cotizar")
        self.app.cotizar.aplicar_perfil(nombre, perfil)

    def _eliminar(self, nombre: str) -> None:
        if dialogos.preguntar(self.app, "Eliminar perfil", f"¿Eliminar «{nombre}»? Tus "
                              "cotizaciones guardadas no cambian.",
                              [("Eliminar", "si", "peligro")]) != "si":
            return
        try:
            self.app.perfiles.eliminar(nombre)
        except OSError as error:
            self.app.mostrar_error_archivo("eliminar el perfil", error)
            return
        self.al_mostrar()

    def al_cambiar_tema(self) -> None:
        """No necesita repintado manual."""
