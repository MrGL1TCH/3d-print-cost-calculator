"""Pruebas de persistencia y exportación con carpetas temporales."""

import csv
import json
import os

import pytest

from config.ajustes import RepositorioAjustes
from config.constantes import COLUMNAS_HISTORIAL
from data.archivos import importar_datos_v1
from data.exportadores import exportar
from data.exportadores.contenido import crear_documento, nombre_archivo
from data.historial import RepositorioHistorial, fila_a_cotizacion, leer_csv
from data.perfiles import RepositorioPerfiles
from logic.calculos import calcular
from logic.modelos import Cotizacion, DatosCotizacion

COLUMNAS_V1 = COLUMNAS_HISTORIAL[:24]
FILA_V1 = ("2026-01-02 10:00:00,Piñata,PLA,Marca,nota,1,100.0,300.0,8.0,1.2,5.0,30.0,1.0,5.0,15.0,"
           "0.0,30.0,9.6,40.0,30.0,1.5,111.1,130.0,130.0")
CSV_V1 = ",".join(COLUMNAS_V1) + "\r\n" + FILA_V1 + "\r\n"


def cotizacion(modelo="Soporte", piezas=1, **extra):
    datos = DatosCotizacion(100, 300, 5, piezas, 1, 0, 30, 1, 10, 15)
    return Cotizacion(modelo, datos, calcular(datos), fecha="2026-01-01 10:00:00",
                      folio="COT-1", **extra)


@pytest.mark.parametrize("crudo", [
    CSV_V1.encode("utf-8"), CSV_V1.encode("utf-8-sig"), CSV_V1.encode("cp1252"),
    CSV_V1.replace(".", "@").replace(",", ";").replace("@", ",").encode("cp1252")])
def test_lee_variantes_de_excel(crudo):
    fila, = leer_csv(crudo)
    c = fila_a_cotizacion(fila)
    assert (c.modelo, c.fecha, c.datos.electricidad_hora) == ("Piñata", "2026-01-02 10:00:00", 1.2)
    assert c.resultado.precio_venta == 130


def test_migra_trabajo_fijo():
    fila, = leer_csv(b"modelo,peso_g,costo_kg,trabajo_mxn\r\nA,100,300,30\r\n")
    assert fila_a_cotizacion(fila).resultado.costo_trabajo == 30


def test_historial_completo(tmp_path):
    repo = RepositorioHistorial(tmp_path / "h.csv")
    assert repo.cargar() == []
    for piezas in (1, 2, 3):
        repo.agregar(cotizacion(piezas=piezas, notas="línea 1\nlínea, 2"))
    repo.agregar(cotizacion("Otro"))
    otro = RepositorioHistorial(repo.ruta)
    assert otro.cargar() == repo.filas and otro.versiones("Soporte") == 3
    assert fila_a_cotizacion(otro.filas[0]).notas == "línea 1\nlínea, 2"
    otro.eliminar_fila(otro.filas[1])
    assert [f["piezas"] for f in otro.filas if f["modelo"] == "Soporte"] == ["1", "3"]
    otro.reemplazar(cotizacion(piezas=9))
    assert otro.versiones("Soporte") == 1
    otro.eliminar_modelo("Soporte")
    assert [f["modelo"] for f in otro.cargar()] == ["Otro"]


def test_no_pisa_cambios_externos(tmp_path):
    a, b = (RepositorioHistorial(tmp_path / "h.csv") for _ in range(2))
    a.agregar(cotizacion("A"))
    b.agregar(cotizacion("B"))
    a.agregar(cotizacion("C"))
    assert [f["modelo"] for f in a.filas] == ["A", "B", "C"]


def test_archivo_ajeno_se_respalda(tmp_path):
    ruta = tmp_path / "h.csv"
    ruta.write_text("esto no es un historial")
    repo = RepositorioHistorial(ruta)
    assert repo.cargar() == [] and repo.aviso
    assert next(repo.respaldos.iterdir()).read_text() == "esto no es un historial"
    assert ruta.read_text() == "esto no es un historial"


def test_fallo_al_escribir_conserva_el_original(tmp_path, monkeypatch):
    repo = RepositorioHistorial(tmp_path / "h.csv")
    repo.agregar(cotizacion("A"))
    antes = repo.ruta.read_bytes()

    def falla(*_):
        raise PermissionError("abierto en Excel")
    monkeypatch.setattr(os, "replace", falla)
    with pytest.raises(PermissionError):
        repo.agregar(cotizacion("B"))
    assert repo.ruta.read_bytes() == antes
    assert not list(tmp_path.glob(".*tmp")) and len(repo.filas) == 1


@pytest.mark.parametrize("contenido", ["{ roto", "[]", "", '{"electricidad_hora": NaN}',
                                       '{"desgaste_hora": Infinity, "tema": 5, "vigencia_dias": -1}'])
def test_configuracion_danada_no_impide_abrir(tmp_path, contenido):
    ruta = tmp_path / "c.json"
    ruta.write_text(contenido)
    ajustes = RepositorioAjustes(ruta).cargar()
    assert ajustes.tarifas["electricidad_hora"] == 0 and ajustes.vigencia_dias == 15


def test_configuracion_v1(tmp_path):
    ruta = tmp_path / "c.json"
    ruta.write_text(json.dumps({"electricidad_hora": 1.0, "trabajo_mxn": 30, "ganancia_pct": 15}))
    repo = RepositorioAjustes(ruta)
    ajustes = repo.cargar()
    assert ajustes.tarifas["trabajo_hora"] == 30 and ajustes.tarifas["horas_trabajo"] == 1
    repo.guardar(ajustes)
    assert repo.cargar() == ajustes


def test_perfiles(tmp_path):
    repo = RepositorioPerfiles(tmp_path / "p.json")
    repo.guardar("PLA - Ender 3", {"costo_kg": 300, "reserva_modo": "todo", "ganancia_pct": -4})
    otro = RepositorioPerfiles(repo.ruta)
    perfil = otro.cargar()["PLA - Ender 3"]
    assert (perfil["costo_kg"], perfil["reserva_modo"], perfil["ganancia_pct"]) == (300, "todo", 0)
    otro.eliminar("PLA - Ender 3")
    assert RepositorioPerfiles(repo.ruta).cargar() == {}


def test_importa_datos_v1_una_sola_vez(tmp_path):
    (tmp_path / "h.csv").write_text("original")
    destino = tmp_path / "datos"
    assert importar_datos_v1(tmp_path, destino, ["h.csv", "x.json"]) == ["h.csv"]
    (destino / "h.csv").write_text("nuevo")
    assert importar_datos_v1(tmp_path, destino, ["h.csv"]) == []
    assert (destino / "h.csv").read_text() == "nuevo"


@pytest.mark.parametrize("interna", [True, False])
@pytest.mark.parametrize("formato", ["pdf", "png", "csv"])
def test_exporta(tmp_path, interna, formato):
    c = cotizacion("Modelo \U0001F600 " + "largo " * 20, 3, notas="uno\ndos\n" + "palabra " * 700)
    ruta = exportar(crear_documento(c, interna), tmp_path / f"x.{formato}")
    assert ruta.stat().st_size > 300


def test_documento_de_cliente_no_revela_costos(tmp_path):
    doc = crear_documento(cotizacion(piezas=3), interna=False)
    assert not doc.partidas and "anancia" not in doc.nota_precio
    assert (doc.titulo_precio, doc.precio) == ("PRECIO TOTAL", "$235.00")
    texto = exportar(doc, tmp_path / "x.csv").read_text(encoding="utf-8-sig")
    assert "204" not in texto and "anancia" not in texto and "Costo" not in texto
    assert list(csv.reader(texto.splitlines()))[0] == ["Concepto", "Valor"]


def test_nombre_de_archivo_seguro():
    assert nombre_archivo('a/b:*?"<> c', True, "COT-9") == "Cotizacion_interna_a_b_c_9"
