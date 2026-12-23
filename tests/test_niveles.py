"""Los niveles salen de velas reales y no proponen operaciones."""

import csv
from pathlib import Path

from fastapi.testclient import TestClient

from analysis.niveles import analizar
from app.main import app

FIXTURE = Path(__file__).parent / "fixtures" / "xauusd_1m_muestra.csv"


def _velas_reales() -> list[dict]:
    velas = []
    with FIXTURE.open(newline="", encoding="utf-8") as archivo:
        for fila in csv.DictReader(archivo):
            velas.append(
                {
                    "time_utc": fila["time_utc"],
                    "open": float(fila["open"]),
                    "high": float(fila["high"]),
                    "low": float(fila["low"]),
                    "close": float(fila["close"]),
                    "volume": float(fila["volume"]),
                }
            )
    return velas


def test_analisis_usa_precios_de_las_velas_reales():
    velas = _velas_reales()
    resultado = analizar(velas)
    por_hora = {vela["time_utc"]: vela for vela in velas}
    assert resultado["fibonacci"] is None
    assert resultado["atr"] is not None
    assert resultado["swings"], "La muestra real debe tener algún swing con 2 velas a cada lado."
    for swing in resultado["swings"]:
        vela = por_hora[swing["time_utc"]]
        if swing["tipo"] == "maximo":
            assert swing["precio"] == vela["high"]
        else:
            assert swing["precio"] == vela["low"]
    for ruptura in resultado["rupturas"]:
        assert ruptura["time_utc"] in por_hora
        assert ruptura["cierre"] == por_hora[ruptura["time_utc"]]["close"]


def test_analisis_no_incluye_entrada():
    resultado = analizar(_velas_reales())
    texto = str(resultado).lower()
    for prohibido in ("comprar", "vender", "stop loss"):
        assert prohibido not in texto


def test_api_analisis_no_propone_trade():
    cliente = TestClient(app)
    respuesta = cliente.get("/api/analisis", params={"simbolo": "XAUUSD", "temporalidad": "1m"})
    # Si en esta máquina no hay velas guardadas, la ruta igual no debe hablar de órdenes.
    assert respuesta.status_code in (200, 404)
    if respuesta.status_code == 200:
        datos = respuesta.json()
        assert datos["fibonacci"] is None
        assert "compra" not in str(datos).lower()
        assert "venta" not in str(datos).lower()
