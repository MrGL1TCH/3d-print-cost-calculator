"""Pruebas de interpretación de números y tiempos."""

import pytest

from logic.formato import formatear_dinero, formatear_numero
from logic.validaciones import (
    REGLAS, ErrorValidacion, Regla, limpiar_pegado, se_puede_escribir, validar,
)


@pytest.mark.parametrize("texto,valor", [
    ("", 0), ("300", 300), ("$300", 300), ("$ 1,500.50", 1500.5), ("1.500,50", 1500.5),
    ("1,5", 1.5), ("0,500", .5), ("1.500", 1.5), ("1.", 1), (".5", .5), ("1,234,567", 1234567)])
def test_numeros_validos(texto, valor):
    assert validar(texto, Regla(maximo=1e9)) == valor


@pytest.mark.parametrize("texto", [
    "nan", "inf", "-inf", "1e999", "1e3", "abc", "300 g", "-5", "1,500", "1..2", "²"])
def test_numeros_rechazados(texto):
    with pytest.raises(ErrorValidacion):
        validar(texto, Regla(maximo=1e9))


@pytest.mark.parametrize("texto,horas", [
    ("2.5", 2.5), ("2:30", 2.5), ("2h 30m", 2.5), ("2h30", None), ("45m", .75), ("45 min", .75),
    ("1d 3h 30m", 27.5), ("8h", 8), ("3 horas", 3)])
def test_tiempos(texto, horas):
    if horas is None:
        with pytest.raises(ErrorValidacion):
            validar(texto, REGLAS["tiempo_h"])
    else:
        assert validar(texto, REGLAS["tiempo_h"]) == horas


def test_reglas_de_piezas_y_porcentajes():
    assert validar("", REGLAS["piezas"]) == 1
    assert validar("15 %", REGLAS["ganancia_pct"]) == 15
    for texto in ("0", "2.9"):
        with pytest.raises(ErrorValidacion):
            validar(texto, REGLAS["piezas"])
    with pytest.raises(ErrorValidacion):
        validar("101", REGLAS["reserva_fallos_pct"])


def test_formato():
    assert formatear_numero(0.1 + 0.2) == "0.3"
    assert formatear_numero(1200.0) == "1200"
    assert formatear_dinero(-1234.5) == "-$1,234.50"
    assert formatear_dinero(-0.001) == "$0.00"
    assert formatear_dinero(5, "EUR") == "€5.00"


@pytest.mark.parametrize("texto,horas", [("15", .25), ("90", 1.5), ("0:15", .25), ("1h 30m", 1.5), ("2h", 2)])
def test_tiempo_en_minutos(texto, horas):
    assert validar(texto, REGLAS["horas_trabajo"], 1 / 60) == pytest.approx(horas)


def test_mensajes_en_la_unidad_elegida():
    with pytest.raises(ErrorValidacion, match="600,000"):
        validar("600001", REGLAS["horas_trabajo"], 1 / 60)
    with pytest.raises(ErrorValidacion, match="minutos"):
        validar("2h30", REGLAS["horas_trabajo"], 1 / 60)


@pytest.mark.parametrize("clave,texto,permitido", [
    ("peso_g", "", True), ("peso_g", "12.", True), ("peso_g", ",5", True), ("peso_g", "1,250.5", True),
    ("peso_g", "a", False), ("peso_g", "-", False), ("peso_g", "1..", False), ("peso_g", "1e3", False),
    ("peso_g", "1 2", False), ("peso_g", "٣", False), ("piezas", "12", True), ("piezas", "1.", False),
    ("tiempo_h", "2:", True), ("tiempo_h", "2:30", True), ("tiempo_h", "2:75", False),
    ("tiempo_h", "h", False), ("tiempo_h", "2hh", False), ("tiempo_h", "2x", False)])
def test_escritura(clave, texto, permitido):
    assert se_puede_escribir(texto, REGLAS[clave]) is permitido


@pytest.mark.parametrize("texto", ["2h 30m", "1d 3h 30 min", "45m", "2.5h"])
def test_tiempo_se_puede_teclear_letra_por_letra(texto):
    assert all(se_puede_escribir(texto[:i], REGLAS["tiempo_h"]) for i in range(len(texto) + 1))


def test_pegado():
    assert limpiar_pegado(" $ 1,250.50\n", REGLAS["costo_kg"]) == "1,250.50"
    assert limpiar_pegado("15 %", REGLAS["ganancia_pct"]) == "15"
