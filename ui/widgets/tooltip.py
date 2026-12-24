"""Ayuda emergente al pasar el cursor."""

from __future__ import annotations

import tkinter as tk

from ui import tema

ESPERA_MS = 350


class Tooltip:
    """Muestra un texto breve junto al widget tras una pausa."""

    def __init__(self, widget: tk.Misc, texto: str, *partes: tk.Misc) -> None:
        # ``partes``: widgets dentro del principal que muestran la misma ayuda.
        self._widget = widget
        self.texto = texto
        self._espera: str | None = None
        self._ventana: tk.Toplevel | None = None
        for zona in (widget, *partes):
            zona.bind("<Enter>", self._programar, add="+")
            for evento in ("<Leave>", "<Button-1>", "<Destroy>"):
                zona.bind(evento, self._ocultar, add="+")

    def _programar(self, _evento: tk.Event | None = None) -> None:
        self._ocultar()
        if not self.texto:
            return
        self._espera = self._widget.after(ESPERA_MS, self._mostrar)

    def _mostrar(self) -> None:
        self._espera = None
        ventana = self._ventana = tk.Toplevel(self._widget)
        ventana.wm_overrideredirect(True)
        ventana.attributes("-topmost", True)
        tk.Label(ventana, text=self.texto, justify="left", wraplength=320, padx=12, pady=8,
                 bg=tema.actual(("#25252f", "#f1f1f5")), fg=tema.actual(("#ffffff", "#1b1b24")),
                 font=(tema.FAMILIA, 9)).pack()
        ventana.update_idletasks()
        x = self._widget.winfo_rootx()
        y = self._widget.winfo_rooty() + self._widget.winfo_height() + 6
        x = min(x, ventana.winfo_screenwidth() - ventana.winfo_reqwidth() - 8)
        if y + ventana.winfo_reqheight() > ventana.winfo_screenheight():
            y = self._widget.winfo_rooty() - ventana.winfo_reqheight() - 6
        ventana.wm_geometry(f"+{x}+{y}")

    def _ocultar(self, _evento: tk.Event | None = None) -> None:
        if self._espera:
            self._widget.after_cancel(self._espera)
            self._espera = None
        if self._ventana:
            self._ventana.destroy()
            self._ventana = None
