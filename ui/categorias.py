"""Categorías que forman el precio: nombre, color y datos de los que dependen."""

from __future__ import annotations

from dataclasses import dataclass

from ui import tema


@dataclass(frozen=True)
class Categoria:
    """Concepto del desglose; su color es el mismo en los campos y en las barras."""

    nombre: str
    color: tema.Color
    depende: str = ""

    @property
    def suave(self) -> tema.Color:
        """Fondo del bloque de unidad."""
        return tema.Tono(self.color, 0.20, 0.32)

    @property
    def intenso(self) -> tema.Color:
        """Fondo del bloque de unidad con el cursor encima."""
        return tema.Tono(self.color, 0.36, 0.50)

    @property
    def borde(self) -> tema.Color:
        """Recuadro del campo en reposo."""
        return tema.Tono(self.color, 0.55, 0.60)


MATERIAL = Categoria("Filamento", tema.COLOR_MATERIAL,
                     "el peso por pieza, el costo por kilo y la cantidad de piezas")
ELECTRICIDAD = Categoria("Electricidad", tema.COLOR_ELECTRICIDAD,
                         "el tiempo de impresión, la tarifa de Ajustes y la cantidad de piezas")
DESGASTE = Categoria("Desgaste de la impresora", tema.COLOR_DESGASTE,
                     "el tiempo de impresión, la tarifa de desgaste y la cantidad de piezas")
TRABAJO = Categoria("Trabajo manual", tema.COLOR_TRABAJO,
                    "el tiempo de trabajo, tu tarifa por hora y la cantidad de piezas")
RESERVA = Categoria("Impresiones fallidas", tema.COLOR_RESERVA,
                    "el porcentaje de reserva y los costos sobre los que se calcula")
EXTRAS = Categoria("Costos extra", tema.COLOR_EXTRAS, "lo que escribas como costo extra del pedido")
GANANCIA = Categoria("Ganancia", tema.COLOR_GANANCIA,
                     "tu porcentaje de ganancia y el redondeo del precio a múltiplos de 5")
COSTO = Categoria("Costo", tema.COLOR_AGRUPADO, "todos los costos juntos")
RESTO = Categoria("Resto del costo", tema.COLOR_AGRUPADO, "los demás costos juntos")
IMPRESORA = Categoria("Impresora y reserva", tema.COLOR_AGRUPADO,
                      "la electricidad, el desgaste y la reserva para impresiones fallidas")

DE_CAMPO: dict[str, tuple[Categoria, ...]] = {
    "peso_g": (MATERIAL,), "costo_kg": (MATERIAL,),
    "tiempo_h": (ELECTRICIDAD, DESGASTE),
    "watts": (ELECTRICIDAD,), "tarifa_kwh": (ELECTRICIDAD,),
    "desgaste_hora": (DESGASTE,),
    "horas_trabajo": (TRABAJO,), "trabajo_hora": (TRABAJO,),
    "reserva_fallos_pct": (RESERVA,), "reserva_modo": (RESERVA,),
    "costos_extras": (EXTRAS,), "ganancia_pct": (GANANCIA,),
}


def describir(categorias: tuple[Categoria, ...]) -> str:
    """Explica a qué parte del desglose corresponde el color de un campo."""
    if not categorias:
        return ""
    nombres = " y ".join(f"«{c.nombre}»" for c in categorias)
    return f"Cuenta en {nombres}: busca el mismo color en el desglose del precio."
