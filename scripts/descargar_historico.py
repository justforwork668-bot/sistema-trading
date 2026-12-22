#!/usr/bin/env python3
"""Descarga velas históricas reales de Dukascopy y las guarda en disco.

Uso, desde la carpeta del proyecto y con el entorno activado:

    python scripts/descargar_historico.py

No inventa precios. Si un símbolo o un archivo no se puede bajar, se anota
en data/informe_descarga.json y ese hueco se deja vacío.
"""

from __future__ import annotations

import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from market_data.agregar import agregar_desde_1m, agregar_diario_desde_1h
from market_data.dukascopy import (
    descargar_archivo,
    decodificar_bi5,
    inicio_archivo,
    leer_catalogo,
    url_vela,
)
from market_data.store import AlmacenVelas

# Ventana corta y reciente. No se rellenan días que la fuente no publique.
# El oro usa una ventana un poco más larga. Las divisas usan una más corta
# porque Dukascopy limita las peticiones y la lista de pares es grande.
DIAS_1M_ORO = [
    datetime(2026, 12, 17, tzinfo=timezone.utc),
    datetime(2026, 12, 18, tzinfo=timezone.utc),
    datetime(2026, 12, 21, tzinfo=timezone.utc),
]
DIAS_1M_DIVISAS = [
    datetime(2026, 12, 18, tzinfo=timezone.utc),
]
MESES_1H_ORO = [
    datetime(2026, 10, 1, tzinfo=timezone.utc),
    datetime(2026, 11, 1, tzinfo=timezone.utc),
    datetime(2026, 12, 1, tzinfo=timezone.utc),
]
# Las divisas que faltan solo piden el día de 1 minuto.
# La hora y el día se arman con esos minutos reales, para no multiplicar peticiones.
MESES_1H_DIVISAS = []
ANIOS_1D_ORO = [
    datetime(2024, 1, 1, tzinfo=timezone.utc),
    datetime(2025, 1, 1, tzinfo=timezone.utc),
    datetime(2026, 1, 1, tzinfo=timezone.utc),
]
ANIOS_1D_DIVISAS = []


def _cache(simbolo: str, lado: str, temporalidad: str, momento: datetime) -> Path:
    if temporalidad == "1m":
        nombre = f"{momento:%Y-%m-%d}_{lado}_1m.bi5"
    elif temporalidad == "1H":
        nombre = f"{momento:%Y-%m}_{lado}_1H.bi5"
    else:
        nombre = f"{momento:%Y}_{lado}_1D.bi5"
    return RAIZ / "data" / "raw" / "dukascopy" / simbolo / nombre


def _bajar_un_archivo(
    instrumento, lado: str, temporalidad: str, momento: datetime, solo_cache: bool = False
) -> tuple[list[dict], str | None]:
    url = url_vela(instrumento.simbolo, lado, temporalidad, momento)
    destino = _cache(instrumento.simbolo, lado, temporalidad, momento)
    try:
        contenido = descargar_archivo(url, destino, solo_cache=solo_cache)
    except Exception as error:
        return [], f"{temporalidad} {lado} {momento.date()}: {error}"
    if contenido is None:
        return [], f"{temporalidad} {lado} {momento.date()}: la fuente no publicó el archivo"
    try:
        trozo = decodificar_bi5(
            contenido,
            instrumento.factor_precio,
            inicio_archivo(temporalidad, momento),
        )
    except Exception as error:
        return [], f"{temporalidad} {lado} {momento.date()}: no se pudo leer ({error})"
    return trozo, None


def _bajar_lado(
    instrumento,
    lado: str,
    temporalidad: str,
    momentos: list[datetime],
    solo_cache: bool = False,
) -> tuple[list[dict], list[str]]:
    velas: list[dict] = []
    faltantes: list[str] = []
    # Un solo hilo: Dukascopy responde 429 si se le pide en paralelo.
    with ThreadPoolExecutor(max_workers=1) as pool:
        futuros = [
            pool.submit(_bajar_un_archivo, instrumento, lado, temporalidad, momento, solo_cache)
            for momento in momentos
        ]
        for futuro in as_completed(futuros):
            trozo, falta = futuro.result()
            if falta:
                faltantes.append(falta)
            else:
                velas.extend(trozo)
    # Si el mismo instante aparece dos veces, se queda la última lectura real.
    unicas = {vela["time_utc"]: vela for vela in velas}
    return [unicas[clave] for clave in sorted(unicas)], faltantes


def _juntar_ask(bid: list[dict], ask: list[dict]) -> list[dict]:
    por_hora = {vela["time_utc"]: vela for vela in ask}
    salida = []
    for vela in bid:
        copia = dict(vela)
        otra = por_hora.get(vela["time_utc"])
        if otra:
            copia["ask_open"] = otra["open"]
            copia["ask_high"] = otra["high"]
            copia["ask_low"] = otra["low"]
            copia["ask_close"] = otra["close"]
            copia["ask_volume"] = otra["volume"]
        salida.append(copia)
    return salida


def _agregar_horas_desde_1m(velas_1m: list[dict]) -> list[dict]:
    """Junta minutos reales en velas de 1 hora. No inventa horas vacías."""
    cubos: dict[str, list[dict]] = {}
    for vela in velas_1m:
        clave = vela["time_utc"][:13] + ":00:00Z"
        cubos.setdefault(clave, []).append(vela)
    salida = []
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


def descargar_simbolo(almacen: AlmacenVelas, instrumento) -> dict:
    informe = {
        "simbolo": instrumento.simbolo,
        "grupo": instrumento.grupo,
        "cargado": False,
        "temporalidades": [],
        "huecos": [],
        "notas": [],
    }

    dias = DIAS_1M_ORO if instrumento.grupo == "oro" else DIAS_1M_DIVISAS
    meses = MESES_1H_ORO if instrumento.grupo == "oro" else MESES_1H_DIVISAS
    anios = ANIOS_1D_ORO if instrumento.grupo == "oro" else ANIOS_1D_DIVISAS
    # El ask se usa solo si el archivo ya está en la caché local.
    # No se piden archivos ASK nuevos: Dukascopy limita las peticiones
    # y el gráfico de la Fase 1 muestra el bid.
    pedir_ask = True

    bid_1m, huecos = _bajar_lado(instrumento, "BID", "1m", dias)
    informe["huecos"].extend(huecos)
    ask_1m, huecos_ask = _bajar_lado(instrumento, "ASK", "1m", dias, solo_cache=True)
    if not ask_1m:
        informe["notas"].append("No hay ask guardado para 1 minuto. El gráfico usa el bid.")
    if bid_1m:
        velas_1m = _juntar_ask(bid_1m, ask_1m) if ask_1m else bid_1m
        if not ask_1m:
            informe["notas"].append("No se guardó el ask de 1 minuto: la fuente no lo entregó.")
        almacen.guardar_velas(
            instrumento.simbolo,
            instrumento.grupo,
            "1m",
            velas_1m,
            "Dukascopy BID; ask en columnas aparte si el archivo ASK existía",
        )
        informe["temporalidades"].append("1m")
        for temporalidad in ("5m", "15m", "30m"):
            agregadas = agregar_desde_1m(velas_1m, temporalidad)
            if agregadas:
                almacen.guardar_velas(
                    instrumento.simbolo,
                    instrumento.grupo,
                    temporalidad,
                    agregadas,
                    "Agregado solo con velas reales de 1 minuto de Dukascopy. El archivo nativo de 5m, 15m y 30m no existe en esta fuente.",
                )
                informe["temporalidades"].append(temporalidad)
    else:
        informe["huecos"].append("1m: no hubo velas reales en la ventana descargada")

    bid_1h, huecos = _bajar_lado(instrumento, "BID", "1H", meses)
    informe["huecos"].extend(huecos)
    ask_1h, _huecos_ask = _bajar_lado(instrumento, "ASK", "1H", meses, solo_cache=True)
    velas_1h = _juntar_ask(bid_1h, ask_1h) if bid_1h and ask_1h else list(bid_1h)
    # El archivo mensual de horas del mes en curso a veces aún no está publicado.
    # Si faltan horas y hay velas de 1 minuto, las horas se arman solo con esos minutos reales.
    if bid_1m:
        horas_desde_minutos = _agregar_horas_desde_1m(
            _juntar_ask(bid_1m, ask_1m) if ask_1m else bid_1m
        )
        ya = {vela["time_utc"] for vela in velas_1h}
        añadidas = [vela for vela in horas_desde_minutos if vela["time_utc"] not in ya]
        if añadidas:
            velas_1h.extend(añadidas)
            velas_1h.sort(key=lambda vela: vela["time_utc"])
            informe["notas"].append(
                "Algunas velas de 1 hora se armaron con minutos reales, porque faltaba el archivo horario de ese tramo."
            )
    if velas_1h:
        almacen.guardar_velas(
            instrumento.simbolo,
            instrumento.grupo,
            "1H",
            velas_1h,
            "Dukascopy BID horario; ask aparte si existía. Si faltaba el mes, horas armadas con minutos reales.",
        )
        informe["temporalidades"].append("1H")
    else:
        informe["huecos"].append("1H: no hubo velas reales")

    bid_1d, huecos = _bajar_lado(instrumento, "BID", "1D", anios)
    informe["huecos"].extend(huecos)
    ask_1d, _huecos_ask = _bajar_lado(instrumento, "ASK", "1D", anios, solo_cache=True)
    velas_1d = _juntar_ask(bid_1d, ask_1d) if bid_1d and ask_1d else list(bid_1d)

    # El archivo anual del año en curso a veces aún no está publicado.
    # En ese caso el día se arma solo con horas reales de ese año, sin inventar precios.
    tiene_2026 = any(vela["time_utc"].startswith("2026-") for vela in velas_1d)
    if not tiene_2026 and velas_1h:
        diarias_2026 = agregar_diario_desde_1h(
            [vela for vela in velas_1h if vela["time_utc"].startswith("2026-")]
        )
        if diarias_2026:
            velas_1d.extend(diarias_2026)
            informe["notas"].append(
                "Las velas diarias de 2026 se armaron con las velas horarias reales, porque Dukascopy aún no publicó el archivo anual de 2026."
            )

    if velas_1d:
        almacen.guardar_velas(
            instrumento.simbolo,
            instrumento.grupo,
            "1D",
            velas_1d,
            "Dukascopy BID diario; 2026 puede venir de horas reales si faltaba el archivo anual",
        )
        informe["temporalidades"].append("1D")
    else:
        informe["huecos"].append("1D: no hubo velas reales")

    if informe["temporalidades"]:
        almacen.guardar_simbolo(
            instrumento.simbolo,
            instrumento.grupo,
            instrumento.nombre,
            instrumento.descripcion,
        )
        informe["cargado"] = True
    return informe


def _escribir_informe(oro, divisas, informes) -> Path:
    cargados_oro = [item["simbolo"] for item in informes if item["grupo"] == "oro" and item["cargado"]]
    cargados_fx = [item["simbolo"] for item in informes if item["grupo"] == "divisas" and item["cargado"]]
    faltan_oro = [item["simbolo"] for item in informes if item["grupo"] == "oro" and not item["cargado"]]
    faltan_fx = [item["simbolo"] for item in informes if item["grupo"] == "divisas" and not item["cargado"]]
    resumen = {
        "fuente": "Dukascopy Bank SA, datafeed público",
        "catalogo": CATALOGO_NOTA,
        "zona_horaria": "UTC",
        "precio_grafico": "bid",
        "ask": "guardado aparte cuando el archivo ASK existía",
        "volumen": "volumen de Dukascopy en millones de unidades; no es volumen de ticks",
        "oro_en_catalogo": [item.simbolo for item in oro],
        "divisas_en_catalogo": [item.simbolo for item in divisas],
        "oro_cargado": cargados_oro,
        "divisas_cargadas": cargados_fx,
        "oro_no_descargado": faltan_oro,
        "divisas_no_descargadas": faltan_fx,
        "detalle": informes,
    }
    salida = RAIZ / "data" / "informe_descarga.json"
    salida.write_text(json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8")
    return salida


def main() -> int:
    print("Leyendo el catálogo de Dukascopy...")
    catalogo = leer_catalogo()
    oro = [item for item in catalogo if item.grupo == "oro"]
    divisas = [item for item in catalogo if item.grupo == "divisas"]
    print(f"El catálogo nombra {len(oro)} cruces de oro y {len(divisas)} pares de divisas.")

    almacen = AlmacenVelas(RAIZ / "data")
    informes = []
    pedidos = oro + divisas
    previos = {}
    informe_previo = RAIZ / "data" / "informe_descarga.json"
    if informe_previo.exists():
        previos = {
            item["simbolo"]: item
            for item in json.loads(informe_previo.read_text(encoding="utf-8")).get("detalle", [])
        }
    for indice, instrumento in enumerate(pedidos, start=1):
        print(f"[{indice}/{len(pedidos)}] {instrumento.grupo} {instrumento.simbolo}", flush=True)
        ya = set(almacen.temporalidades_disponibles(instrumento.simbolo))
        previo = previos.get(instrumento.simbolo) or {}
        huecos_temporales = [
            hueco
            for hueco in previo.get("huecos", [])
            if "no publicó" not in hueco and "no hubo velas" not in hueco
        ]
        if (
            {"1m", "5m", "15m", "30m", "1H", "1D"} <= ya
            and previo
            and not huecos_temporales
        ):
            informes.append(previo)
            print("    ya estaba guardado", flush=True)
            continue
        try:
            informe = descargar_simbolo(almacen, instrumento)
        except Exception as error:
            informe = {
                "simbolo": instrumento.simbolo,
                "grupo": instrumento.grupo,
                "cargado": False,
                "temporalidades": [],
                "huecos": [str(error)],
                "notas": [],
            }
        informes.append(informe)
        estado = "cargado" if informe["cargado"] else "sin velas"
        print(f"    {estado}: {', '.join(informe['temporalidades']) or 'ninguna temporalidad'}", flush=True)
        _escribir_informe(oro, divisas, informes)

    salida = _escribir_informe(oro, divisas, informes)
    cargados_oro = [item["simbolo"] for item in informes if item["grupo"] == "oro" and item["cargado"]]
    cargados_fx = [item["simbolo"] for item in informes if item["grupo"] == "divisas" and item["cargado"]]
    print(f"Oro cargado: {len(cargados_oro)}. Divisas cargadas: {len(cargados_fx)}.")
    print(f"Informe: {salida}")
    if not cargados_oro:
        print("No se pudo cargar ningún cruce de oro. No se inventan precios.")
        return 1
    return 0


CATALOGO_NOTA = "https://freeserv.dukascopy.com/2.0/index.php?path=common%2Finstruments"


if __name__ == "__main__":
    raise SystemExit(main())
