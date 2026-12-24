"""Historial de cotizaciones en CSV, con respaldo antes de cada cambio."""

from __future__ import annotations

import csv
import io
import logging
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from config.constantes import (
    COLUMNAS_HISTORIAL, COLUMNAS_TEXTO, MAX_RESPALDOS, MODOS_RESERVA, RESERVA_FILAMENTO,
)
from data.archivos import escribir_atomico, respaldar
from logic.calculos import calcular
from logic.modelos import Cotizacion, DatosCotizacion
from logic.validaciones import numero_seguro

log = logging.getLogger(__name__)
Fila = dict[str, str]


class HistorialIlegible(ValueError):
    """El archivo existe, pero no tiene el formato de un historial."""


def _decodificar(crudo: bytes) -> str:
    for codificacion in ("utf-8-sig", "cp1252"):
        try:
            return crudo.decode(codificacion)
        except UnicodeDecodeError:
            continue
    return crudo.decode("latin-1")


def _normalizar(clave: str, valor: str | None) -> str:
    valor = (valor or "").strip()
    # Excel en español puede guardar los decimales con coma.
    if clave not in COLUMNAS_TEXTO and "," in valor and "." not in valor:
        valor = valor.replace(",", ".")
    return valor


def leer_csv(crudo: bytes) -> list[Fila]:
    """Interpreta el CSV aunque Excel haya cambiado el separador o la codificación.

    Raises:
        HistorialIlegible: si no se reconoce la columna "modelo".
    """
    texto = _decodificar(crudo)
    if not texto.strip():
        return []
    encabezado = texto.splitlines()[0]
    separador = max(",;\t", key=encabezado.count)
    lector = csv.DictReader(io.StringIO(texto, newline=""), delimiter=separador)
    if "modelo" not in (lector.fieldnames or []):
        raise HistorialIlegible("no se encontró la columna 'modelo'")

    filas = []
    for origen in lector:
        # Migración de la versión 1: trabajo_mxn (fijo) -> trabajo_hora + horas_trabajo
        if "trabajo_mxn" in origen:
            if not (origen.get("trabajo_hora") or "").strip():
                origen["trabajo_hora"] = origen["trabajo_mxn"] or "0"
            if not (origen.get("horas_trabajo") or "").strip():
                origen["horas_trabajo"] = "1"
        fila = {c: _normalizar(c, origen.get(c)) for c in COLUMNAS_HISTORIAL}
        if any(fila.values()):
            filas.append(fila)
    return filas


def escribir_csv(filas: list[Fila]) -> str:
    """Convierte las filas a texto CSV."""
    salida = io.StringIO(newline="")
    escritor = csv.DictWriter(salida, fieldnames=COLUMNAS_HISTORIAL)
    escritor.writeheader()
    escritor.writerows(filas)
    return salida.getvalue()


def cotizacion_a_fila(cotizacion: Cotizacion) -> Fila:
    """Convierte una cotización en una fila del historial."""
    datos, resultado = cotizacion.datos, cotizacion.resultado
    fila = {}
    for columna in COLUMNAS_HISTORIAL:
        for origen in (cotizacion, datos, resultado):
            if hasattr(origen, columna):
                fila[columna] = str(getattr(origen, columna)).strip()
                break
    return fila


def fila_a_cotizacion(fila: Fila) -> Cotizacion:
    """Reconstruye una cotización y recalcula su resultado con las fórmulas actuales."""
    def numero(clave: str, defecto: float = 0.0) -> float:
        return numero_seguro(fila.get(clave), defecto)

    modo = fila.get("reserva_modo", "")
    datos = DatosCotizacion(
        peso_g=numero("peso_g"), costo_kg=numero("costo_kg"), tiempo_h=numero("tiempo_h"),
        piezas=max(1, int(numero("piezas", 1))),
        electricidad_hora=numero("electricidad_hora"), desgaste_hora=numero("desgaste_hora"),
        trabajo_hora=numero("trabajo_hora"), horas_trabajo=numero("horas_trabajo", 1.0),
        reserva_fallos_pct=numero("reserva_fallos_pct"), ganancia_pct=numero("ganancia_pct"),
        costos_extras=numero("costos_extras"),
        reserva_modo=modo if modo in MODOS_RESERVA else RESERVA_FILAMENTO,
    )
    return Cotizacion(
        modelo=fila.get("modelo", ""), datos=datos, resultado=calcular(datos),
        tipo_filamento=fila.get("tipo_filamento", ""), marca=fila.get("marca", ""),
        notas=fila.get("notas", ""), folio=fila.get("folio", ""), fecha=fila.get("fecha", ""),
    )


class RepositorioHistorial:
    """Operaciones sobre el historial.

    Antes de modificar se vuelve a leer el archivo, para no pisar cambios hechos desde fuera.
    """

    def __init__(self, ruta: Path) -> None:
        self.ruta = ruta
        self.respaldos = ruta.parent / "respaldos"
        self.filas: list[Fila] = []
        self.aviso: str | None = None

    def cargar(self) -> list[Fila]:
        """Lee el historial. Un archivo irreconocible se respalda y nunca se pierde.

        Raises:
            OSError: si el archivo existe pero no se puede leer.
        """
        if not self.ruta.exists():
            self.filas = []
            return self.filas
        try:
            self.filas = leer_csv(self.ruta.read_bytes())
        except (HistorialIlegible, csv.Error) as error:
            log.warning("Historial ilegible: %s", error)
            copia = respaldar(self.ruta, self.respaldos, "ilegible")
            self.aviso = ("El historial no tiene un formato reconocible. "
                          f"Guardé una copia intacta en respaldos/{copia.name}.")
            self.filas = []
        return self.filas

    def _modificar(self, cambio: Callable[[list[Fila]], list[Fila]]) -> None:
        nuevas = cambio(list(self.cargar()))
        if self.ruta.exists():
            respaldar(self.ruta, self.respaldos, "auto")
            for antiguo in sorted(self.respaldos.glob(f"{self.ruta.stem}_auto_*"))[:-MAX_RESPALDOS]:
                antiguo.unlink(missing_ok=True)
        # utf-8-sig permite que Excel muestre bien los acentos.
        escribir_atomico(self.ruta, escribir_csv(nuevas), encoding="utf-8-sig")
        self.filas = nuevas

    def agregar(self, cotizacion: Cotizacion) -> None:
        """Añade una cotización sin tocar las versiones anteriores."""
        self._modificar(lambda filas: [*filas, cotizacion_a_fila(cotizacion)])

    def reemplazar(self, cotizacion: Cotizacion) -> None:
        """Sustituye todas las versiones del modelo por esta."""
        self._modificar(lambda filas: [
            *(f for f in filas if f["modelo"] != cotizacion.modelo), cotizacion_a_fila(cotizacion)])

    def eliminar_fila(self, fila: Fila) -> None:
        """Elimina una sola versión."""
        def quitar(filas: list[Fila]) -> list[Fila]:
            if fila in filas:
                filas.remove(fila)
            return filas
        self._modificar(quitar)

    def eliminar_modelo(self, modelo: str) -> None:
        """Elimina todas las versiones de un modelo."""
        self._modificar(lambda filas: [f for f in filas if f["modelo"] != modelo])

    def versiones(self, modelo: str) -> int:
        """Cuenta las versiones guardadas de un modelo."""
        return sum(f["modelo"] == modelo for f in self.filas)


def fecha_actual() -> str:
    """Fecha y hora en el formato del historial."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def nuevo_folio() -> str:
    """Genera un folio de cotización basado en la fecha y hora."""
    return f"COT-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
