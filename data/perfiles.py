"""Perfiles reutilizables, por ejemplo "PLA - Ender 3"."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from config.constantes import MODOS_RESERVA, RESERVA_FILAMENTO
from data.archivos import escribir_atomico, respaldar
from logic.validaciones import REGLAS, numero_seguro

log = logging.getLogger(__name__)

CAMPOS_NUMERICOS = ("costo_kg", "electricidad_hora", "desgaste_hora", "trabajo_hora",
                    "horas_trabajo", "reserva_fallos_pct", "ganancia_pct")
CAMPOS_TEXTO = ("tipo_filamento", "marca")
Perfil = dict[str, Any]


def _limpiar(datos: dict[str, Any]) -> Perfil:
    perfil: Perfil = {}
    for campo in CAMPOS_NUMERICOS:
        valor = numero_seguro(datos.get(campo))
        perfil[campo] = valor if 0 <= valor <= REGLAS[campo].maximo else 0.0
    for campo in CAMPOS_TEXTO:
        perfil[campo] = str(datos.get(campo) or "")
    modo = datos.get("reserva_modo")
    perfil["reserva_modo"] = modo if modo in MODOS_RESERVA else RESERVA_FILAMENTO
    return perfil


class RepositorioPerfiles:
    """Guarda los perfiles en un archivo JSON."""

    def __init__(self, ruta: Path) -> None:
        self.ruta = ruta
        self.perfiles: dict[str, Perfil] = {}
        self.aviso: str | None = None

    def cargar(self) -> dict[str, Perfil]:
        """Lee los perfiles; si el archivo está dañado lo respalda.

        Raises:
            OSError: si el archivo existe pero no se puede leer.
        """
        self.perfiles = {}
        if not self.ruta.exists():
            return self.perfiles
        try:
            datos = json.loads(self.ruta.read_text(encoding="utf-8-sig"))
            self.perfiles = {str(n): _limpiar(p) for n, p in datos.items() if isinstance(p, dict)}
        except (ValueError, AttributeError) as error:
            log.warning("Perfiles ilegibles: %s", error)
            copia = respaldar(self.ruta, self.ruta.parent / "respaldos", "dañado")
            self.aviso = f"No pude leer tus perfiles. Guardé una copia en respaldos/{copia.name}."
        return self.perfiles

    def _guardar(self, perfiles: dict[str, Perfil]) -> None:
        escribir_atomico(self.ruta, json.dumps(
            perfiles, indent=2, ensure_ascii=False, allow_nan=False))
        self.perfiles = perfiles

    def guardar(self, nombre: str, datos: dict[str, Any]) -> None:
        """Crea o actualiza un perfil."""
        self._guardar({**self.perfiles, nombre: _limpiar(datos)})

    def eliminar(self, nombre: str) -> None:
        """Elimina un perfil."""
        self._guardar({n: p for n, p in self.perfiles.items() if n != nombre})

    def nombres(self) -> list[str]:
        """Nombres en orden alfabético."""
        return sorted(self.perfiles, key=str.lower)
