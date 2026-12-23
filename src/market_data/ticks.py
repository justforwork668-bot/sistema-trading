"""Lee ticks reales de Dukascopy y los junta en velas de 1 minuto.

Cada tick trae bid y ask. El gráfico usa el bid.
Si en un minuto no hubo ningún tick, ese minuto no se crea.
"""

from __future__ import annotations

import lzma
import struct
from datetime import datetime, timedelta, timezone

TICK = struct.Struct(">3I2f")  # milisegundos, ask, bid, volumen ask, volumen bid


def decodificar_ticks(contenido: bytes, factor: float, inicio_hora: datetime) -> list[dict]:
    """Convierte un archivo horario de ticks en una lista ordenada."""
    if not contenido:
        return []
    crudo = lzma.decompress(contenido)
    if len(crudo) % TICK.size != 0:
        raise ValueError("El archivo de ticks no tiene el tamaño esperado.")

    inicio_hora = inicio_hora.astimezone(timezone.utc)
    ticks: list[dict] = []
    for offset in range(0, len(crudo), TICK.size):
        milisegundos, ask, bid, volumen_ask, volumen_bid = TICK.unpack_from(crudo, offset)
        instante = inicio_hora + timedelta(milliseconds=int(milisegundos))
        ticks.append(
            {
                "time_utc": instante.strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
                "ask": ask / factor,
                "bid": bid / factor,
                "ask_volume": float(volumen_ask),
                "bid_volume": float(volumen_bid),
            }
        )
    return ticks


def velas_1m_desde_ticks(ticks: list[dict]) -> list[dict]:
    """Arma velas de 1 minuto solo con ticks que de verdad llegaron.

    El open es el primer bid del minuto. El close es el último.
    El high y el low salen de esos mismos bids.
    """
    cubos: dict[str, list[dict]] = {}
    for tick in ticks:
        minuto = tick["time_utc"][:16] + ":00Z"
        cubos.setdefault(minuto, []).append(tick)

    velas: list[dict] = []
    for clave in sorted(cubos):
        grupo = cubos[clave]
        bids = [tick["bid"] for tick in grupo]
        velas.append(
            {
                "time_utc": clave,
                "open": bids[0],
                "high": max(bids),
                "low": min(bids),
                "close": bids[-1],
                "volume": sum(tick["bid_volume"] or 0 for tick in grupo),
            }
        )
    return velas
