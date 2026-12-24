"""Pruebas de fórmulas, incluida la equivalencia con la versión 1."""

import math
import random

import pytest

from config.constantes import DIR_DATOS, NOMBRE_HISTORIAL
from data.historial import fila_a_cotizacion, leer_csv
from logic.calculos import (analizar_precio, calcular, costo_electrico_hora, margen_para_precio,
                            redondear_arriba, unitario_exacto)
from logic.modelos import DatosCotizacion


def precio_v1(d: DatosCotizacion) -> tuple[float, float]:
    """Fórmula original de legacy/calculadora_3d.py (costo, precio antes de redondear)."""
    peso, tiempo, horas = d.peso_g * d.piezas, d.tiempo_h * d.piezas, d.horas_trabajo * d.piezas
    filamento = (peso / 1000.0) * d.costo_kg
    costo = (filamento + d.electricidad_hora * tiempo + d.desgaste_hora * tiempo
             + d.trabajo_hora * horas + filamento * (d.reserva_fallos_pct / 100.0)
             + d.costos_extras)
    return costo, costo + costo * (d.ganancia_pct / 100.0)


def test_mismos_precios_que_v1():
    azar = random.Random(7)
    for _ in range(20_000):
        d = DatosCotizacion(
            peso_g=azar.randint(1, 1500), costo_kg=azar.randrange(100, 900, 10),
            tiempo_h=azar.randint(0, 120) / 4, piezas=azar.randint(1, 20),
            electricidad_hora=azar.choice([0, .4, 1, 1.2]), desgaste_hora=azar.choice([0, 1.5, 5]),
            trabajo_hora=azar.choice([0, 5, 30]), horas_trabajo=azar.choice([0, .5, 1]),
            reserva_fallos_pct=azar.choice([0, 5, 10]), ganancia_pct=azar.choice([0, 15, 40]),
            costos_extras=azar.choice([0, 12.5]))
        costo, bruto = precio_v1(d)
        nuevo = calcular(d)
        assert nuevo.costo_total == pytest.approx(costo)
        original = math.ceil(bruto / 5.0) * 5.0
        if nuevo.precio_venta != original:  # solo se admite la corrección de ruido decimal
            assert bruto == pytest.approx(nuevo.precio_venta, abs=1e-6)


def test_ejemplo_documentado():
    r = calcular(DatosCotizacion(100, 300, 5, 3, 1, 0, 30, 1, 10, 15))
    assert (round(r.costo_total, 2), r.precio_venta) == (204.0, 235.0)


@pytest.mark.parametrize("modo,reserva,precio", [
    ("filamento", 3, 215), ("impresion", 15, 225), ("todo", 18, 230)])
def test_modos_de_reserva(modo, reserva, precio):
    r = calcular(DatosCotizacion(100, 300, 20, 1, 1, 5, 30, 1, 10, 15, reserva_modo=modo))
    assert (round(r.costo_fallos, 6), r.precio_venta) == (reserva, precio)


@pytest.mark.parametrize("valor,esperado", [
    (0, 0), (-3, 0), (0.01, 5), (5, 5), (5.01, 10), (895.0000000000001, 895), (891, 895)])
def test_redondeo(valor, esperado):
    assert redondear_arriba(valor) == esperado


def test_ruido_decimal_corregido():
    d = DatosCotizacion(1120, 440, 56, 1, 1.2, 1, 100, 1, 0, 25)
    assert calcular(d).precio_venta == 895


def test_margen_inverso_reproduce_el_precio():
    azar = random.Random(3)
    for _ in range(5_000):
        costo = azar.randint(100, 500_000) / 100
        precio = redondear_arriba(costo) + 5 * azar.randint(0, 100)
        margen = margen_para_precio(costo, precio)
        if costo < 40_000:
            assert redondear_arriba(costo * (1 + margen / 100)) == precio
    assert margen_para_precio(100, 99) is None
    assert margen_para_precio(0, 99) is None


def test_analisis_y_auxiliares():
    a = analizar_precio(100, 80)
    assert (a.ganancia, a.sobre_costo, a.sobre_precio) == (-20, -20, -25)
    assert costo_electrico_hora(150, 2) == pytest.approx(0.3)
    assert unitario_exacto(300, 3) and not unitario_exacto(235, 3)


@pytest.mark.skipif(not (DIR_DATOS / NOMBRE_HISTORIAL).exists(), reason="sin historial local")
def test_historial_local_conserva_precios():
    for fila in leer_csv((DIR_DATOS / NOMBRE_HISTORIAL).read_bytes()):
        r = fila_a_cotizacion(fila).resultado
        assert r.precio_venta == float(fila["precio_venta"])
        assert r.costo_total == pytest.approx(float(fila["costo_total"]))
