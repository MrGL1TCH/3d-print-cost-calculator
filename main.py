"""Punto de entrada de la calculadora de costos de impresión 3D."""

from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler
from tkinter import messagebox

from config.constantes import (
    APP_NOMBRE, DIR_BASE, DIR_COTIZACIONES, DIR_DATOS, NOMBRE_CONFIG, NOMBRE_HISTORIAL, NOMBRE_LOG,
)
from data.archivos import importar_datos_v1


def configurar_registro() -> None:
    """Prepara las carpetas y el archivo de registro."""
    DIR_DATOS.mkdir(parents=True, exist_ok=True)
    DIR_COTIZACIONES.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[RotatingFileHandler(DIR_DATOS / NOMBRE_LOG, maxBytes=500_000, backupCount=2,
                                      encoding="utf-8")])


def main() -> int:
    """Inicia la aplicación y devuelve el código de salida."""
    try:
        configurar_registro()
        importar_datos_v1(DIR_BASE, DIR_DATOS, [NOMBRE_CONFIG, NOMBRE_HISTORIAL])
        from ui.ventana import Aplicacion
        Aplicacion().mainloop()
        return 0
    except Exception as error:
        logging.getLogger(__name__).critical("La aplicación no pudo iniciar", exc_info=True)
        messagebox.showerror(APP_NOMBRE, f"No se pudo iniciar la aplicación.\n\n{error}\n\n"
                             f"Comprueba que puedes escribir en:\n{DIR_DATOS}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
