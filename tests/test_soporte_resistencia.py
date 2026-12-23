"""En el diario, la resistencia es el máximo más actual y el soporte el mínimo más actual."""

from pathlib import Path

from fastapi.testclient import TestClient

from analysis.niveles import analizar
from app.main import app
from market_data.store import AlmacenVelas

RAIZ = Path(__file__).resolve().parents[1]


def test_diario_nombra_el_maximo_y_el_minimo_mas_actuales():
    velas = AlmacenVelas(RAIZ / "data").leer_velas("XAUUSD", "1D")
    if len(velas) < 10:
        return
    resultado = analizar(velas, incluir_soporte_resistencia=True)
    niveles = resultado["soporte_resistencia"]
    assert niveles is not None
    maximos = [swing for swing in resultado["swings"] if swing["tipo"] == "maximo"]
    minimos = [swing for swing in resultado["swings"] if swing["tipo"] == "minimo"]
    assert niveles["resistencia"] == maximos[-1]["precio"]
    assert niveles["soporte"] == minimos[-1]["precio"]
    assert niveles["resistencia_time_utc"] == maximos[-1]["time_utc"]
    assert niveles["soporte_time_utc"] == minimos[-1]["time_utc"]
    por_hora = {vela["time_utc"]: vela for vela in velas}
    assert niveles["resistencia"] == por_hora[niveles["resistencia_time_utc"]]["high"]
    assert niveles["soporte"] == por_hora[niveles["soporte_time_utc"]]["low"]
    assert niveles["mecha"] is True


def test_el_soporte_no_se_nombra_fuera_del_diario():
    cliente = TestClient(app)
    diario = cliente.get("/api/analisis?simbolo=XAUUSD&temporalidad=1D").json()
    hora = cliente.get("/api/analisis?simbolo=XAUUSD&temporalidad=1H").json()
    assert diario["soporte_resistencia"] is not None
    assert hora["soporte_resistencia"] is None
    assert hora["fibonacci"] is not None


def test_el_chat_dice_el_soporte_y_la_resistencia_del_diario():
    from app.main import CHARLA

    CHARLA.pendiente = None
    cliente = TestClient(app)
    datos = cliente.post(
        "/api/chat",
        json={"pregunta": "Analiza XAUUSD", "simbolo": "XAUUSD"},
    ).json()
    texto = datos["respuesta"].lower()
    assert "resistencia en el máximo más actual" in texto
    assert "soporte en el mínimo más actual" in texto
    assert "desacelerar" in texto
    assert datos["propuesta"] is None
    assert datos["ordenes"] is False
