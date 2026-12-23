"""La actualización junta velas nuevas reales y no borra el histórico."""

import json
from pathlib import Path

from market_data.actualizar import fusionar_velas
from market_data.store import AlmacenVelas
from market_data.ticks import velas_1m_desde_ticks

FIXTURE = Path(__file__).parent / "fixtures" / "xauusd_ticks_muestra.json"


def test_fusionar_conserva_lo_anterior_y_anade_lo_nuevo():
    ticks = json.loads(FIXTURE.read_text(encoding="utf-8"))
    nuevas = velas_1m_desde_ticks(ticks)
    previa = {
        "time_utc": "2026-12-21T23:59:00Z",
        "open": nuevas[0]["open"],
        "high": nuevas[0]["high"],
        "low": nuevas[0]["low"],
        "close": nuevas[0]["close"],
        "volume": nuevas[0]["volume"],
    }
    juntas = fusionar_velas([previa], nuevas)
    assert juntas[0]["time_utc"] == "2026-12-21T23:59:00Z"
    assert juntas[-1]["time_utc"] == nuevas[-1]["time_utc"]
    assert len(juntas) == 1 + len(nuevas)


def test_ticks_reales_arman_solo_minutos_con_ticks():
    ticks = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert ticks, "La muestra de ticks reales no puede estar vacía."
    velas = velas_1m_desde_ticks(ticks)
    assert velas[0]["time_utc"] == "2026-12-23T10:00:00Z"
    assert velas[-1]["time_utc"] == "2026-12-23T10:59:00Z"
    primero = [tick for tick in ticks if tick["time_utc"].startswith("2026-12-23T10:00:")]
    assert velas[0]["open"] == primero[0]["bid"]
    assert velas[0]["close"] == primero[-1]["bid"]
    assert velas[0]["high"] == max(tick["bid"] for tick in primero)
    assert velas[0]["low"] == min(tick["bid"] for tick in primero)
    # Entre el minuto 00 y el 59 de la muestra no hay ticks: ese hueco no se rellena.
    horas = {vela["time_utc"] for vela in velas}
    assert "2026-12-23T10:30:00Z" not in horas


def test_releer_despues_de_fusionar(tmp_path):
    almacen = AlmacenVelas(tmp_path)
    almacen.guardar_simbolo("XAUUSD", "oro", "XAU/USD", "Spot gold")
    ticks = json.loads(FIXTURE.read_text(encoding="utf-8"))
    nuevas = velas_1m_desde_ticks(ticks)
    previas = [
        {
            "time_utc": "2026-12-21T23:59:00Z",
            "open": nuevas[0]["open"],
            "high": nuevas[0]["high"],
            "low": nuevas[0]["low"],
            "close": nuevas[0]["close"],
            "volume": nuevas[0]["volume"],
        }
    ]
    almacen.guardar_velas("XAUUSD", "oro", "1m", previas, "previa")
    almacen.guardar_velas("XAUUSD", "oro", "1m", fusionar_velas(previas, nuevas), "actualizada")

    otra = AlmacenVelas(tmp_path)
    releidas = otra.leer_velas("XAUUSD", "1m")
    assert releidas[0]["time_utc"] == "2026-12-21T23:59:00Z"
    assert releidas[-1]["time_utc"] == "2026-12-23T10:59:00Z"
    assert releidas[-1]["close"] == nuevas[-1]["close"]
