"""Pruebas de los flujos principales con la ventana real y datos temporales."""

import json

import pytest

from config.ajustes import TEMAS
from config.constantes import NOMBRE_CONFIG
from ui import tema
from ui.widgets import dialogos

TARIFAS = {"electricidad_hora": 1, "desgaste_hora": 0, "trabajo_hora": 30, "horas_trabajo": 1,
           "reserva_fallos_pct": 10, "ganancia_pct": 15, "animaciones": "reducidas"}


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    from ui.ventana import Aplicacion
    datos = tmp_path_factory.mktemp("datos")
    (datos / NOMBRE_CONFIG).write_text(json.dumps(TARIFAS))
    ventana = Aplicacion(datos)
    ventana.update()
    yield ventana
    ventana.destroy()


@pytest.fixture
def vista(app, monkeypatch):
    monkeypatch.setattr(dialogos, "preguntar", lambda *_: "si")
    app.ajustes.tarifas = {**TARIFAS, "reserva_modo": "filamento"}
    app.ajustes.tarifas.pop("animaciones")
    app.cotizar.nueva()
    for clave, texto in {"modelo": "Soporte", "peso_g": "100", "costo_kg": "300",
                         "tiempo_h": "5", "piezas": "3"}.items():
        app.cotizar.campos[clave].texto = texto
    return app.cotizar


def test_calcula_en_vivo(vista):
    assert vista.resultado.precio_venta == 235
    assert vista._precio.cget("text") == "$235.00"


def test_dato_invalido_oculta_el_precio(vista):
    vista.campos["peso_g"].texto = "nan"
    assert vista.resultado is None and vista._precio.cget("text") == "—"
    assert not vista.validar_todo()


def test_guardar_y_abrir_no_cambia_tarifas(app, vista, monkeypatch):
    vista.campos["desgaste_hora"].texto = "5"
    vista.guardar()
    assert not vista.hay_cambios()
    app.ajustes.tarifas["desgaste_hora"] = 0
    app.mostrar_vista("historial")
    app.vistas["historial"]._abrir()
    assert vista.campos["desgaste_hora"].texto == "5"
    assert app.ajustes.tarifas["desgaste_hora"] == 0
    monkeypatch.setattr(dialogos, "preguntar", lambda *_: None)
    vista.campos["peso_g"].texto = "200"
    vista.guardar()  # cancelar el diálogo no guarda nada
    assert app.historial.versiones("Soporte") == 1 and vista.hay_cambios()


def test_precio_deseado(vista):
    vista.deseado.texto = "300"
    vista._aplicar_margen()
    assert vista.resultado.precio_venta == 300


def test_folio_estable_mientras_no_cambien_los_datos(vista):
    vista._folio_actual()
    vista._folio = (vista._folio[0], "COT-FIJO")
    assert vista._folio_actual() == "COT-FIJO"
    vista.campos["piezas"].texto = "4"
    assert vista._folio_actual() != "COT-FIJO"


def test_cambiar_unidad_no_cambia_precio_ni_cotizacion(app, vista):
    campo = vista.campos["horas_trabajo"]
    campo.texto = "20"
    vista.guardar()
    folio, precio, costo = vista._folio_actual(), vista.resultado.precio_venta, vista.resultado.costo_total
    for clave in ("horas_trabajo", "tiempo_h", "peso_g"):
        vista.campos[clave]._siguiente_unidad()
    assert campo.texto == "0.3333" and vista.campos["tiempo_h"].texto == "300"
    assert vista.campos["peso_g"].texto == "0.1"
    assert vista.resultado.precio_venta == precio and vista.resultado.costo_total == costo
    assert not vista.hay_cambios() and vista._folio_actual() == folio
    assert app.ajustes.unidad_trabajo == "h" and app.ajustes.unidad_peso == "kg"
    for clave in ("horas_trabajo", "tiempo_h", "peso_g"):
        vista.campos[clave]._siguiente_unidad()
    assert campo.texto == "20" and vista.campos["peso_g"].texto == "100"


def _teclear(campo, caracter):
    from types import SimpleNamespace
    return campo._filtrar_tecla(SimpleNamespace(char=caracter))


def test_solo_numeros_al_teclear_y_pegar(app, vista):
    campo, entrada = vista.campos["peso_g"], vista.campos["peso_g"].entrada._entry
    entrada.icursor("end")
    assert [_teclear(campo, c) for c in "7.a- "] == [None, None, "break", "break", "break"]
    assert _teclear(campo, "\x08") is None  # Retroceso
    app.clipboard_clear()
    app.clipboard_append("$1,250.50")
    entrada.selection_range(0, "end")
    campo._pegar(None)
    assert campo.texto == "1,250.50"
    app.clipboard_clear()
    app.clipboard_append("hola")
    entrada.selection_range(0, "end")
    campo._pegar(None)
    assert campo.texto == "1,250.50"  # lo seleccionado no se pierde


def test_cambiar_de_modo_conserva_valores_y_precio(app, vista):
    vista.cambiar_modo("avanzado")
    vista.campos["desgaste_hora"].texto = "5"
    vista.campos["marca"].texto = "eSun"
    vista._poner_notas("Entregar el viernes")
    estado, precio = vista._estado(), vista.resultado.precio_venta
    vista.cambiar_modo("basico")
    assert not vista._zona_avanzada.abierto and app.ajustes.modo == "basico"
    assert vista._estado() == estado and vista.resultado.precio_venta == precio
    assert "desgaste ($5.00/h)" in vista._resumen_oculto.cget("text")
    vista.cambiar_modo("avanzado")
    assert vista._estado() == estado and vista.resultado.precio_venta == precio


def test_error_oculto_abre_el_modo_avanzado(app, vista):
    vista.cambiar_modo("basico")
    vista.campos["reserva_fallos_pct"].texto = "101"
    assert "modo avanzado" in vista._resumen_oculto.cget("text")
    assert not vista.validar_todo() and app.ajustes.modo == "avanzado"


def test_electricidad_se_calcula_en_ajustes(app, vista):
    ajustes = app.vistas["ajustes"]
    app.mostrar_vista("ajustes")
    ajustes.consumo.texto = "150"
    assert vista._electricidad == 1  # falta el precio por kWh: se conserva la tarifa anterior
    ajustes.precio_kwh.texto = "2"
    assert vista._electricidad == 0.3 and app.ajustes.tarifas["electricidad_hora"] == 0.3
    app.mostrar_vista("cotizar")
    vista.guardar()
    app.mostrar_vista("ajustes")
    ajustes.precio_kwh.texto = "4"
    assert vista._electricidad == 0.3  # la guardada no cambia
    vista._cambiar_electricidad()
    assert vista._electricidad == 0.6 and vista.hay_cambios()
    ajustes.consumo.texto = ajustes.precio_kwh.texto = ""
    app.mostrar_vista("cotizar")


def test_menu_compacto(app):
    app._estrecha = False
    app.alternar_lateral()
    assert app.ajustes.lateral_compacto and app._navegacion["historial"].cget("text") == ""
    assert app._ayudas["historial"].texto == "Historial"
    app.alternar_lateral()
    assert app._navegacion["historial"].cget("text") == "Historial"


def test_todos_los_temas_se_aplican_y_se_recuerdan(app, vista):
    precio = vista.resultado.precio_venta
    vistos = set()
    for _ in range(4):
        app.alternar_tema()
        app.update()
        vistos.add(app.ajustes.tema)
        assert app.cget("bg") == tema.actual(tema.FONDO)
        assert app._boton_tema.cget("text") in ("", TEMAS[app.ajustes.tema])
    assert vistos == {"light", "dark", "sparkx", "ender"}
    assert vista.resultado.precio_venta == precio
