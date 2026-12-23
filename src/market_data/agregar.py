"""Junta velas reales de 1 minuto en velas de 5, 15 y 30 minutos.

No crea una vela si en ese tramo no hubo ninguna vela de 1 minuto.
El hueco se deja como hueco.
"""

from __future__ import annotations

from datetime import datetime, timezone

MINUTOS = {"5m": 5, "15m": 15, "30m": 30}


def _instante(texto: str) -> datetime:
    return datetime.strptime(texto, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def agregar_desde_1m(velas_1m: list[dict], temporalidad: str) -> list[dict]:
    if temporalidad not in MINUTOS:
        raise ValueError(temporalidad)
    paso = MINUTOS[temporalidad]
    cubos: dict[str, list[dict]] = {}
    for vela in velas_1m:
        momento = _instante(vela["time_utc"])
        minuto_cubo = (momento.minute // paso) * paso
        inicio = momento.replace(minute=minuto_cubo, second=0, microsecond=0)
        clave = inicio.strftime("%Y-%m-%dT%H:%M:%SZ")
        cubos.setdefault(clave, []).append(vela)

    salida: list[dict] = []
    for clave in sorted(cubos):
        grupo = cubos[clave]
        vela = {
            "time_utc": clave,
            "open": grupo[0]["open"],
            "high": max(item["high"] for item in grupo),
            "low": min(item["low"] for item in grupo),
            "close": grupo[-1]["close"],
            "volume": sum(item["volume"] or 0 for item in grupo),
        }
        if all(item.get("ask_close") is not None for item in grupo):
            vela["ask_open"] = grupo[0]["ask_open"]
            vela["ask_high"] = max(item["ask_high"] for item in grupo)
            vela["ask_low"] = min(item["ask_low"] for item in grupo)
            vela["ask_close"] = grupo[-1]["ask_close"]
            vela["ask_volume"] = sum(item.get("ask_volume") or 0 for item in grupo)
        salida.append(vela)
    return salida


def agregar_diario_desde_1h(velas_1h: list[dict]) -> list[dict]:
    """Arma velas de 1 día a partir de velas de 1 hora ya descargadas.

    Se usa solo si Dukascopy no publica el archivo anual de ese año.
    """
    cubos: dict[str, list[dict]] = {}
    for vela in velas_1h:
        dia = vela["time_utc"][:10] + "T00:00:00Z"
        cubos.setdefault(dia, []).append(vela)

    salida: list[dict] = []
    for clave in sorted(cubos):
        grupo = cubos[clave]
        vela = {
            "time_utc": clave,
            "open": grupo[0]["open"],
            "high": max(item["high"] for item in grupo),
            "low": min(item["low"] for item in grupo),
            "close": grupo[-1]["close"],
            "volume": sum(item["volume"] or 0 for item in grupo),
        }
        if all(item.get("ask_close") is not None for item in grupo):
            vela["ask_open"] = grupo[0]["ask_open"]
            vela["ask_high"] = max(item["ask_high"] for item in grupo)
            vela["ask_low"] = min(item["ask_low"] for item in grupo)
            vela["ask_close"] = grupo[-1]["ask_close"]
            vela["ask_volume"] = sum(item.get("ask_volume") or 0 for item in grupo)
        salida.append(vela)
    return salida
