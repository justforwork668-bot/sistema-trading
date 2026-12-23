"""Comprueba que las velas se guardan y se vuelven a leer tras un reinicio."""

import csv
from pathlib import Path

from market_data.agregar import agregar_desde_1m
from market_data.store import AlmacenVelas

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


def test_guardar_y_releer_tras_reinicio(tmp_path):
    velas = _velas_reales()
    assert velas, "La muestra de velas reales no puede estar vacía."

    primero = AlmacenVelas(tmp_path)
    primero.guardar_simbolo("XAUUSD", "oro", "XAU/USD", "Spot gold")
    primero.guardar_velas("XAUUSD", "oro", "1m", velas, "muestra real Dukascopy")

    # Un reinicio abre de nuevo el almacén sobre la misma carpeta.
    segundo = AlmacenVelas(tmp_path)
    releidas = segundo.leer_velas("XAUUSD", "1m")

    assert len(releidas) == len(velas)
    assert releidas[0]["time_utc"] == velas[0]["time_utc"]
    assert releidas[-1]["close"] == velas[-1]["close"]
    assert releidas[0]["open"] == velas[0]["open"]
    assert segundo.listar_simbolos()["oro"][0]["simbolo"] == "XAUUSD"
    assert "1m" in segundo.temporalidades_disponibles("XAUUSD")


def test_agregar_5m_usa_solo_minutos_reales():
    velas = _velas_reales()
    agregadas = agregar_desde_1m(velas, "5m")
    assert agregadas
    assert agregadas[0]["time_utc"] == "2026-12-18T00:00:00Z"
    tramo = [vela for vela in velas if vela["time_utc"] < "2026-12-18T00:05:00Z"]
    assert len(tramo) == 5
    assert agregadas[0]["open"] == tramo[0]["open"]
    assert agregadas[0]["close"] == tramo[-1]["close"]
    assert agregadas[0]["high"] == max(vela["high"] for vela in tramo)
    assert agregadas[0]["low"] == min(vela["low"] for vela in tramo)


def test_agregar_15m_no_inventa_huecos():
    velas = _velas_reales()
    agregadas = agregar_desde_1m(velas, "15m")
    assert agregadas
    # La muestra cubre de 00:00 a 00:29, así que salen dos velas de 15 minutos.
    assert [vela["time_utc"] for vela in agregadas] == [
        "2026-12-18T00:00:00Z",
        "2026-12-18T00:15:00Z",
    ]
    primera = agregadas[0]
    tramo = [vela for vela in velas if vela["time_utc"] < "2026-12-18T00:15:00Z"]
    assert primera["open"] == tramo[0]["open"]
    assert primera["close"] == tramo[-1]["close"]
    assert primera["high"] == max(vela["high"] for vela in tramo)
    assert primera["low"] == min(vela["low"] for vela in tramo)
