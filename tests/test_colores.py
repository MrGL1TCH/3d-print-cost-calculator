"""Contraste y diferencia entre los colores, en todos los temas."""

import math
from itertools import combinations

import pytest

from ui import categorias as cat
from ui import tema

ORDEN = [cat.MATERIAL, cat.ELECTRICIDAD, cat.DESGASTE, cat.TRABAJO, cat.RESERVA, cat.EXTRAS,
         cat.GANANCIA]
# Simulación de protanopía y deuteranopía de Machado, Oliveira y Fernandes (2009).
DALTONISMO = [
    ((0.152286, 1.052583, -0.204868), (0.114503, 0.786281, 0.099216),
     (-0.003882, -0.048116, 1.051998)),
    ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413),
     (-0.011820, 0.042940, 0.968881)),
]


@pytest.fixture(params=["light", "dark", "sparkx", "ender"])
def i(request):
    """Activa cada tema y devuelve el índice del color que usa."""
    modo = tema.activar(request.param)
    yield 1 if modo == "dark" else 0
    tema.activar("dark")


def lineal(color: str) -> list[float]:
    canales = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in canales]


def contraste(uno: str, otro: str) -> float:
    luces = sorted(0.2126 * r + 0.7152 * g + 0.0722 * b for r, g, b in (lineal(uno), lineal(otro)))
    return (luces[1] + 0.05) / (luces[0] + 0.05)


def oklab(rgb: list[float]) -> tuple[float, float, float]:
    r, g, b = (max(0.0, min(1.0, c)) for c in rgb)
    x = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    y = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    z = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    return (0.2104542553 * x + 0.7936177850 * y - 0.0040720468 * z,
            1.9779984951 * x - 2.4285922050 * y + 0.4505937099 * z,
            0.0259040371 * x + 0.7827717662 * y - 0.8086757660 * z)


def simular(color: str, matriz) -> list[float]:
    return [sum(m * c for m, c in zip(fila, lineal(color))) for fila in matriz]


@pytest.mark.parametrize("categoria", [*ORDEN, cat.RESTO], ids=lambda c: c.nombre)
def test_contraste_aa(categoria, i):
    for superficie in (tema.TARJETA, tema.CAMPO, tema.NEUTRO):
        assert contraste(categoria.color[i], superficie[i]) >= 3  # elementos gráficos
    for fondo in (categoria.suave, categoria.intenso):
        assert contraste(tema.TEXTO[i], fondo[i]) >= 4.5  # texto de la unidad


def test_precio_final_legible(i):
    for texto in (tema.TEXTO, tema.TENUE):
        assert contraste(texto[i], tema.FONDO_PRECIO[i]) >= 4.5


def test_vecinas_se_distinguen(i):
    for una, otra in zip(ORDEN, ORDEN[1:]):
        a, b = una.color[i], otra.color[i]
        assert 100 * math.dist(oklab(lineal(a)), oklab(lineal(b))) >= 15
        for matriz in DALTONISMO:
            assert 100 * math.dist(oklab(simular(a, matriz)), oklab(simular(b, matriz))) >= 8


def test_ninguna_pareja_se_parece_demasiado(i):
    for una, otra in combinations(ORDEN, 2):
        distancia = math.dist(oklab(lineal(una.color[i])), oklab(lineal(otra.color[i])))
        assert 100 * distancia >= 9.5, (una.nombre, otra.nombre)


def test_textos_legibles(i):
    pares = [(tema.TEXTO, f) for f in (tema.FONDO, tema.TARJETA, tema.CAMPO, tema.NEUTRO,
                                       tema.NEUTRO_HOVER, tema.ACENTO_SUAVE, tema.ACENTO_SELECCION)]
    pares += [(tema.TENUE, f) for f in (tema.FONDO, tema.TARJETA, tema.NEUTRO)]
    pares += [(tema.ACENTO_TEXTO, f) for f in (tema.FONDO, tema.TARJETA)]
    pares += [(c, tema.TARJETA) for c in (tema.EXITO, tema.PELIGRO)]
    pares += [(tema.SOBRE_ACENTO, tema.ACENTO), (tema.SOBRE_ACENTO, tema.ACENTO_HOVER),
              (tema.PELIGRO, tema.PELIGRO_SUAVE), (tema.NAV_TEXTO, tema.LATERAL),
              (tema.NAV_TEXTO, tema.NAV_HOVER), (tema.NAV_ACTIVO_TEXTO, tema.NAV_ACTIVO)]
    for numero, (texto, fondo) in enumerate(pares):
        assert contraste(texto[i], fondo[i]) >= 4.5, (numero, texto[i], fondo[i])


def test_foco_visible(i):
    assert contraste(tema.NAV_FOCO[i], tema.LATERAL[i]) >= 3
    assert contraste(tema.TEXTO[i], tema.NEUTRO[i]) >= 3
