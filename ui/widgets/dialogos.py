"""Ventanas modales con el mismo estilo de la aplicación."""

from __future__ import annotations

import tkinter as tk
from typing import TYPE_CHECKING, Any

import customtkinter as ctk

from ui import tema
from ui.widgets.botones import Boton
from ui.widgets.campo import Campo
from ui.widgets.ligeros import Etiqueta, Marco

if TYPE_CHECKING:
    from ui.ventana import Aplicacion


class Dialogo(ctk.CTkToplevel):
    """Base modal: se cierra con Escape y confirma con Enter."""

    ANCHO_TEXTO = 420

    def __init__(self, app: Aplicacion, titulo: str, mensaje: str = "") -> None:
        super().__init__(app, fg_color=tema.TARJETA)
        self.withdraw()
        self.title(titulo)
        self.resizable(False, False)
        self.transient(app)
        self.app = app
        self.resultado: Any = None
        self.cuerpo = Marco(self)
        self.cuerpo.pack(fill="both", expand=True, padx=tema.E3, pady=tema.E3)
        Etiqueta(self.cuerpo, text=titulo, font=tema.F_SUBTITULO, text_color=tema.TEXTO,
                 anchor="w").pack(fill="x")
        if mensaje:
            Etiqueta(self.cuerpo, text=mensaje, font=tema.F_CUERPO, text_color=tema.TENUE,
                     justify="left", anchor="w", wraplength=self.ANCHO_TEXTO).pack(
                fill="x", pady=(8, 0))
        self.bind("<Escape>", lambda _e: self.destroy())

    def botones(self, opciones: list[tuple[str, Any, str]]) -> list[Boton]:
        """Añade los botones; cada opción es (texto, comando, variante)."""
        fila = Marco(self.cuerpo)
        fila.pack(fill="x", pady=(tema.E3, 0))
        creados = []
        for texto, comando, variante in reversed(opciones):
            boton = Boton(fila, texto, comando, self.app.animador, variante, width=100)
            boton.pack(side="right", padx=(8, 0))
            creados.append(boton)
        return creados

    def cerrar_con(self, resultado: Any) -> None:
        """Cierra y devuelve el resultado."""
        self.resultado = resultado
        self.destroy()

    def mostrar(self, foco: tk.Misc | None = None) -> Any:
        """Centra el diálogo sobre la ventana, espera la respuesta y la devuelve."""
        self.update_idletasks()
        x = self.app.winfo_rootx() + (self.app.winfo_width() - self.winfo_reqwidth()) // 2
        y = self.app.winfo_rooty() + (self.app.winfo_height() - self.winfo_reqheight()) // 3
        tk.Toplevel.geometry(self, f"+{max(0, x)}+{max(0, y)}")
        self.deiconify()
        self.wait_visibility()
        self.grab_set()
        (foco or self).focus_set()
        self.wait_window()
        return self.resultado


def preguntar(app: Aplicacion, titulo: str, mensaje: str,
              opciones: list[tuple[str, str, str]]) -> str | None:
    """Pregunta con botones (texto, clave, variante); devuelve la clave o None al cancelar."""
    dialogo = Dialogo(app, titulo, mensaje)
    dialogo.botones([("Cancelar", dialogo.destroy, "secundario"), *(
        (texto, lambda c=clave: dialogo.cerrar_con(c), variante)
        for texto, clave, variante in opciones)])
    return dialogo.mostrar()


def pedir_texto(app: Aplicacion, titulo: str, mensaje: str, etiqueta: str,
                inicial: str = "") -> str | None:
    """Solicita un texto no vacío."""
    dialogo = Dialogo(app, titulo, mensaje)
    campo = Campo(dialogo.cuerpo, etiqueta, app.animador)
    campo.pack(fill="x", pady=(tema.E2, 0))
    campo.texto = inicial

    def aceptar(_evento=None) -> None:
        if campo.comprobar(requerido=True):
            dialogo.cerrar_con(campo.texto)

    dialogo.botones([("Cancelar", dialogo.destroy, "secundario"),
                     ("Guardar", aceptar, "primario")])
    campo.entrada.bind("<Return>", aceptar)
    return dialogo.mostrar(campo.entrada)


def elegir_exportacion(app: Aplicacion) -> tuple[bool, str] | None:
    """Pregunta destinatario y formato; devuelve (interna, extensión)."""
    dialogo = Dialogo(app, "Exportar cotización")
    explicacion = {
        "Para el cliente": "Muestra el precio, sin costos ni ganancia.",
        "Para mí (con costos)": "Incluye costos y ganancia. No la compartas con el cliente.",
    }
    estilo = dict(font=tema.F_CUERPO, height=tema.ALTO_CONTROL, fg_color=tema.NEUTRO,
                  unselected_color=tema.NEUTRO, unselected_hover_color=tema.NEUTRO_HOVER,
                  selected_color=tema.ACENTO_SELECCION, selected_hover_color=tema.ACENTO_SELECCION,
                  text_color=tema.TEXTO)
    tipo = ctk.CTkSegmentedButton(dialogo.cuerpo, values=list(explicacion), **estilo,
                                  command=lambda v: ayuda.configure(text=explicacion[v]))
    ayuda = Etiqueta(dialogo.cuerpo, text=explicacion["Para el cliente"], font=tema.F_AYUDA,
                     text_color=tema.TENUE, anchor="w", width=400)
    formato = ctk.CTkSegmentedButton(dialogo.cuerpo, values=["PDF", "PNG", "CSV"], **estilo)
    tipo.set("Para el cliente")
    formato.set("PDF")
    tipo.pack(fill="x", pady=(tema.E2, 4))
    ayuda.pack(fill="x")
    formato.pack(fill="x", pady=(tema.E2, 0))

    def aceptar(_evento=None) -> None:
        dialogo.cerrar_con((tipo.get() != "Para el cliente", formato.get().lower()))

    dialogo.botones([("Cancelar", dialogo.destroy, "secundario"),
                     ("Elegir dónde guardar…", aceptar, "primario")])
    dialogo.bind("<Return>", aceptar)
    return dialogo.mostrar()
