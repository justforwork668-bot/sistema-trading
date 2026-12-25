"""La estrategia aprobada se carga tal cual. Los null siguen en null."""

from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app
from strategy_kb.base import BaseConocimiento

RAIZ = Path(__file__).resolve().parents[1]


def test_carga_la_version_ya_aprobada():
    base = BaseConocimiento(RAIZ, RAIZ / "data")
    resumen = base.resumen()
    assert resumen["estado"] == "aprobada"
    assert resumen["version_aprobada"] == 1
    assert resumen["aprobada_por"] == "Jhon Pareja"
    assert resumen["fecha_aprobacion"] == "2026-12-22"
    assert resumen["estilo"] == "day_trading"
    assert resumen["fibonacci"]["temporalidad"] == "1h"
    assert resumen["fibonacci"]["anclas"] == "maximo_y_minimo_mas_recientes"
    assert resumen["fibonacci"]["mecha_o_cuerpo"] == "mecha"
    assert resumen["fibonacci"]["sentido_del_trazo"]["si_es_venta"] == "del_maximo_al_minimo"
    assert resumen["fibonacci"]["sentido_del_trazo"]["si_es_compra"] == "del_minimo_al_maximo"
    assert resumen["fibonacci"]["ventana_velas"] is None
    riesgo = resumen["reglas"]["riesgo"]["riesgo_porcentaje_cuenta"]
    assert riesgo["para_cuidar_capital"] == 0.50
    assert riesgo["tope_habitual"] == 1
    assert riesgo["maximo_solo_si_acierto_verdaderamente_alto"] == 2
    assert riesgo["que_cuenta_como_acierto_verdaderamente_alto"] is None
    assert riesgo["capital_de_la_cuenta"] is None
    lote = resumen["reglas"]["riesgo"]["tamano_lote"]
    assert lote["forex_unidades_divisa_base"] == 100000
    assert lote["oro_onzas_troy"] == 100
    assert lote["apalancamiento"] is None
    assert lote["apalancamiento_lo_pone_jhon_en_el_broker"] is True
    assert lote["solo_jhon_lo_cambia_a_mano"] is True
    assert lote["el_sistema_no_modifica_el_apalancamiento"] is True
    definicion = resumen["reglas"]["day_trading"]["direccion"]["definicion_soporte_resistencia"]
    assert definicion["resistencia"] == "maximo_mas_actual"
    assert definicion["soporte"] == "minimo_mas_actual"
    assert "day_trading.direccion.definicion_soporte_resistencia" not in resumen["nulos"]
    assert resumen["reglas"]["day_trading"]["direccion"]["definicion_desacelerando"] is None
    assert resumen["propuestas_de_trade"] is False
    texto = str(resumen["reglas"]).lower()
    for prohibido in ("72 velas", "0.382", "segundo toque", "break even"):
        assert prohibido not in texto


def test_api_estrategia_no_pide_otra_aprobacion():
    cliente = TestClient(app)
    respuesta = cliente.get("/api/estrategia")
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["estado"] == "aprobada"
    assert datos["version_aprobada"] == 1
    assert "aprobar" not in respuesta.text.lower()
    pagina = cliente.get("/estrategia")
    assert pagina.status_code == 200
    assert "no pide otra aprobación" in pagina.text.lower()


def test_subir_texto_no_cambia_las_reglas(tmp_path, monkeypatch):
    from app import main

    base = BaseConocimiento(RAIZ, tmp_path)
    monkeypatch.setattr(main, "CONOCIMIENTO", base)
    cliente = TestClient(app)
    respuesta = cliente.post(
        "/api/estrategia/documentos",
        files={"archivo": ("nota.txt", b"Texto de prueba. No es una regla.", "text/plain")},
    )
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["cambia_reglas_aprobadas"] is False
    assert "Texto de prueba" in datos["texto"]
    assert base.reglas()["estado"] == "aprobada"
    assert base.reglas()["day_trading"]["retroceso"]["ventana_velas"] is None
