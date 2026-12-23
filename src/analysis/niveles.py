"""Detecta hechos del precio sobre velas ya guardadas.

Esto es una lectura del gráfico, no una regla de la estrategia.
Los umbrales de abajo no salen del PDF. Sirven solo para dibujar
lo que se ve. No dicen cuándo entrar.

No se traza Fibonacci: las anclas del impulso siguen sin una definición
completa para compra y venta, y esta fase no presenta un trazado automático.
"""

from __future__ import annotations

# Velas a cada lado para aceptar un swing. Lectura del gráfico, no regla de entrada.
LADO_SWING = 2
# Periodo del ATR. Describe cuánto se mueve el precio. No es una señal.
PERIODO_ATR = 14
# Dos swings cuentan como iguales si su diferencia no pasa de esta parte del ATR.
FRACCION_IGUALES = 0.10
# Un pico de volumen es una vela cuyo volumen supera esta vez la mediana reciente.
VENTANA_VOLUMEN = 20
MULTIPLO_PICO = 2.0


def _atr(velas: list[dict], periodo: int = PERIODO_ATR) -> float | None:
    if len(velas) < periodo + 1:
        return None
    rangos = []
    for i, vela in enumerate(velas):
        alto_bajo = vela["high"] - vela["low"]
        if i == 0:
            rangos.append(alto_bajo)
            continue
        cierre_previo = velas[i - 1]["close"]
        rangos.append(
            max(
                alto_bajo,
                abs(vela["high"] - cierre_previo),
                abs(vela["low"] - cierre_previo),
            )
        )
    atr = sum(rangos[1 : periodo + 1]) / periodo
    for rango in rangos[periodo + 1 :]:
        atr = (atr * (periodo - 1) + rango) / periodo
    return atr


def _swings(velas: list[dict]) -> list[dict]:
    swings = []
    lado = LADO_SWING
    for i in range(lado, len(velas) - lado):
        ventana = velas[i - lado : i + lado + 1]
        alto = velas[i]["high"]
        bajo = velas[i]["low"]
        if alto == max(v["high"] for v in ventana) and all(
            alto > velas[j]["high"] for j in range(i - lado, i + lado + 1) if j != i
        ):
            swings.append(
                {
                    "tipo": "maximo",
                    "time_utc": velas[i]["time_utc"],
                    "precio": alto,
                    "indice": i,
                }
            )
        if bajo == min(v["low"] for v in ventana) and all(
            bajo < velas[j]["low"] for j in range(i - lado, i + lado + 1) if j != i
        ):
            swings.append(
                {
                    "tipo": "minimo",
                    "time_utc": velas[i]["time_utc"],
                    "precio": bajo,
                    "indice": i,
                }
            )
    swings.sort(key=lambda item: item["indice"])
    return swings


def _rupturas(velas: list[dict], swings: list[dict]) -> list[dict]:
    rupturas = []
    for swing in swings:
        for vela in velas[swing["indice"] + 1 :]:
            if swing["tipo"] == "maximo" and vela["close"] > swing["precio"]:
                rupturas.append(
                    {
                        "tipo": "maximo",
                        "swing_time_utc": swing["time_utc"],
                        "time_utc": vela["time_utc"],
                        "precio": swing["precio"],
                        "cierre": vela["close"],
                    }
                )
                break
            if swing["tipo"] == "minimo" and vela["close"] < swing["precio"]:
                rupturas.append(
                    {
                        "tipo": "minimo",
                        "swing_time_utc": swing["time_utc"],
                        "time_utc": vela["time_utc"],
                        "precio": swing["precio"],
                        "cierre": vela["close"],
                    }
                )
                break
    return rupturas


def _iguales(swings: list[dict], atr: float | None) -> list[dict]:
    if not atr or atr <= 0:
        return []
    tolerancia = atr * FRACCION_IGUALES
    pares = []
    for tipo in ("maximo", "minimo"):
        del_tipo = [swing for swing in swings if swing["tipo"] == tipo]
        for i, otro in enumerate(del_tipo):
            # Solo el swing anterior más cercano. Así no se cuenta cada combinación.
            for uno in reversed(del_tipo[:i]):
                if abs(uno["precio"] - otro["precio"]) <= tolerancia:
                    pares.append(
                        {
                            "tipo": tipo,
                            "precio": (uno["precio"] + otro["precio"]) / 2,
                            "desde": uno["time_utc"],
                            "hasta": otro["time_utc"],
                            "diferencia": abs(uno["precio"] - otro["precio"]),
                        }
                    )
                    break
    return pares


def _rango(swings: list[dict], rupturas: list[dict]) -> dict | None:
    rotos = {(item["tipo"], item["swing_time_utc"]) for item in rupturas}
    maximos = [
        swing
        for swing in swings
        if swing["tipo"] == "maximo" and ("maximo", swing["time_utc"]) not in rotos
    ]
    minimos = [
        swing
        for swing in swings
        if swing["tipo"] == "minimo" and ("minimo", swing["time_utc"]) not in rotos
    ]
    if not maximos or not minimos:
        return None
    techo = maximos[-1]
    suelo = minimos[-1]
    if techo["precio"] <= suelo["precio"]:
        return None
    return {
        "maximo": techo["precio"],
        "minimo": suelo["precio"],
        "desde": min(techo["time_utc"], suelo["time_utc"]),
        "hasta_maximo": techo["time_utc"],
        "hasta_minimo": suelo["time_utc"],
    }


def _picos_volumen(velas: list[dict]) -> list[dict]:
    picos = []
    for i in range(VENTANA_VOLUMEN, len(velas)):
        previos = [
            vela["volume"]
            for vela in velas[i - VENTANA_VOLUMEN : i]
            if vela.get("volume")
        ]
        volumen = velas[i].get("volume") or 0
        if len(previos) < VENTANA_VOLUMEN or volumen <= 0:
            continue
        ordenados = sorted(previos)
        mediana = ordenados[len(ordenados) // 2]
        if mediana > 0 and volumen >= mediana * MULTIPLO_PICO:
            picos.append(
                {
                    "time_utc": velas[i]["time_utc"],
                    "volume": volumen,
                    "mediana": mediana,
                }
            )
    return picos


def _fibonacci(swings: list[dict]) -> dict | None:
    """Traza el Fibonacci con el máximo y el mínimo más recientes, en la mecha.

    Si el mínimo es posterior al máximo, el trazo va del máximo al mínimo.
    Si el máximo es posterior al mínimo, el trazo va del mínimo al máximo.
    Los niveles 1/3, 1/2, 2/3 y 0,618 se miden desde el final del impulso.
    Esto dibuja el retroceso. No dice cuándo operar.
    """
    maximos = [swing for swing in swings if swing["tipo"] == "maximo"]
    minimos = [swing for swing in swings if swing["tipo"] == "minimo"]
    if not maximos or not minimos:
        return None
    alto = maximos[-1]
    bajo = minimos[-1]
    if alto["precio"] <= bajo["precio"] or alto["indice"] == bajo["indice"]:
        return None
    rango = alto["precio"] - bajo["precio"]
    if bajo["indice"] > alto["indice"]:
        sentido = "maximo_a_minimo"
        origen = bajo["precio"]
        signo = 1
    else:
        sentido = "minimo_a_maximo"
        origen = alto["precio"]
        signo = -1
    niveles = {
        "1/3": origen + signo * rango / 3,
        "1/2": origen + signo * rango / 2,
        "0.618": origen + signo * rango * 0.618,
        "2/3": origen + signo * rango * 2 / 3,
    }
    return {
        "temporalidad": "1H",
        "sentido": sentido,
        "maximo": alto["precio"],
        "minimo": bajo["precio"],
        "maximo_time_utc": alto["time_utc"],
        "minimo_time_utc": bajo["time_utc"],
        "mecha": True,
        "niveles": niveles,
    }


def _soporte_resistencia(swings: list[dict]) -> dict | None:
    """Soporte y resistencia del diario, según Jhon el 23 de diciembre de 2026.

    La resistencia es el máximo más actual. El soporte es el mínimo más actual.
    Se leen en la mecha, con el mismo swing del gráfico: 2 velas a cada lado.
    Esto nombra los niveles. No dice si el precio está desacelerando o rompiendo.
    """
    maximos = [swing for swing in swings if swing["tipo"] == "maximo"]
    minimos = [swing for swing in swings if swing["tipo"] == "minimo"]
    if not maximos or not minimos:
        return None
    alto = maximos[-1]
    bajo = minimos[-1]
    return {
        "temporalidad": "1D",
        "resistencia": alto["precio"],
        "soporte": bajo["precio"],
        "resistencia_time_utc": alto["time_utc"],
        "soporte_time_utc": bajo["time_utc"],
        "mecha": True,
    }


def analizar(
    velas: list[dict],
    incluir_fibonacci: bool = False,
    incluir_soporte_resistencia: bool = False,
) -> dict:
    """Devuelve hechos del gráfico. El Fibonacci solo se calcula en 1 hora.

    El soporte y la resistencia solo se nombran en el diario.
    """
    swings = _swings(velas)
    rupturas = _rupturas(velas, swings)
    atr = _atr(velas)
    return {
        "lectura": (
            "Hechos del gráfico. No dice cuándo operar. "
            "Un swing usa 2 velas a cada lado y la mecha. "
            "Una ruptura es el primer cierre más allá de ese swing. "
            "El volumen es el de Dukascopy, no el volumen de ticks de MetaTrader."
        ),
        "fibonacci": _fibonacci(swings) if incluir_fibonacci else None,
        "soporte_resistencia": (
            _soporte_resistencia(swings) if incluir_soporte_resistencia else None
        ),
        "atr": atr,
        "swings": [
            {clave: swing[clave] for clave in ("tipo", "time_utc", "precio")}
            for swing in swings
        ],
        "rupturas": rupturas,
        "iguales": _iguales(swings, atr),
        "rango": _rango(swings, rupturas),
        "picos_volumen": _picos_volumen(velas),
    }
