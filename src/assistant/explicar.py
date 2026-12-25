"""Explica lo que hay en el gráfico y lo que dicen las reglas aprobadas.

No rellena un campo en null. No propone una operación. No envía órdenes.
"""

from __future__ import annotations

from analysis.niveles import analizar


def _precio(valor: float) -> str:
    if abs(valor) >= 50:
        return f"{valor:.3f}"
    return f"{valor:.5f}"


def _ultima(velas: list[dict]) -> str:
    if not velas:
        return "No hay velas guardadas."
    vela = velas[-1]
    return (
        f"última vela {vela['time_utc']}, "
        f"cierre {_precio(vela['close'])}, "
        f"máximo {_precio(vela['high'])}, "
        f"mínimo {_precio(vela['low'])}"
    )


def _fibo(fibo: dict | None) -> str:
    if not fibo:
        return (
            "En 1 hora no hay un máximo y un mínimo recientes para trazar el Fibonacci. "
            "No se inventó el trazo."
        )
    sentido = (
        "del máximo al mínimo"
        if fibo["sentido"] == "maximo_a_minimo"
        else "del mínimo al máximo"
    )
    niveles = fibo["niveles"]
    return (
        f"Fibonacci de 1 hora, en la mecha, {sentido}. "
        f"Máximo {_precio(fibo['maximo'])} ({fibo['maximo_time_utc']}). "
        f"Mínimo {_precio(fibo['minimo'])} ({fibo['minimo_time_utc']}). "
        f"1/3 en {_precio(niveles['1/3'])}, 1/2 en {_precio(niveles['1/2'])}, "
        f"0,618 en {_precio(niveles['0.618'])}, 2/3 en {_precio(niveles['2/3'])}. "
        "Este trazo describe el retroceso. No dice si el precio tiene que tocar, "
        "cerrar o quedarse en la zona."
    )


def _ultimo_swing(analisis: dict, tipo: str) -> dict | None:
    del_tipo = [swing for swing in analisis["swings"] if swing["tipo"] == tipo]
    return del_tipo[-1] if del_tipo else None


def _hechos(nombre: str, analisis: dict, velas: list[dict]) -> list[str]:
    cierre = velas[-1]["close"]
    recientes = {vela["time_utc"] for vela in velas[-20:]}
    lineas = []
    alto = _ultimo_swing(analisis, "maximo")
    bajo = _ultimo_swing(analisis, "minimo")
    if alto:
        lineas.append(
            f"{nombre}: último swing máximo {_precio(alto['precio'])} en {alto['time_utc']}."
        )
    if bajo:
        lineas.append(
            f"{nombre}: último swing mínimo {_precio(bajo['precio'])} en {bajo['time_utc']}."
        )
    if analisis["rupturas"]:
        ruptura = analisis["rupturas"][-1]
        lado = "máximo" if ruptura["tipo"] == "maximo" else "mínimo"
        lineas.append(
            f"{nombre}: última ruptura de swing {lado} "
            f"{_precio(ruptura['precio'])}, cierre {_precio(ruptura['cierre'])} "
            f"en {ruptura['time_utc']}."
        )
    else:
        lineas.append(f"{nombre}: no hay una ruptura de swing guardada.")
    rango = analisis["rango"]
    if rango:
        lineas.append(
            f"{nombre}: rango aún no roto entre {_precio(rango['minimo'])} "
            f"y {_precio(rango['maximo'])}."
        )
    else:
        lineas.append(f"{nombre}: no hay un rango de swings sin romper.")
    atr = analisis["atr"]
    cercanos = []
    if atr:
        cercanos = [
            igual
            for igual in analisis["iguales"]
            if igual["hasta"] in recientes and abs(igual["precio"] - cierre) <= atr * 2
        ]
    if cercanos:
        igual = cercanos[-1]
        lado = "máximos" if igual["tipo"] == "maximo" else "mínimos"
        lineas.append(
            f"{nombre}: {lado} iguales cerca de {_precio(igual['precio'])}. "
            "Es una lectura del precio, no el libro de órdenes."
        )
    picos_recientes = [
        pico for pico in analisis["picos_volumen"] if pico["time_utc"] in recientes
    ]
    if picos_recientes:
        pico = picos_recientes[-1]
        lineas.append(
            f"{nombre}: último pico de volumen de Dukascopy en {pico['time_utc']}. "
            "No es volumen de ticks de MetaTrader y no mueve ningún stop."
        )
    return lineas


def contexto_simbolo(simbolo: str, disco) -> list[str]:
    """Cuenta lo que se ve en diario, 1 hora y 5 minutos. No decide una entrada."""
    simbolo = simbolo.upper()
    partes = [f"Contexto de {simbolo}."]
    for temporalidad, nombre in (("1D", "diario"), ("1H", "1 hora"), ("5m", "5 minutos")):
        velas = disco.leer_velas(simbolo, temporalidad)
        analisis = analizar(
            velas,
            incluir_fibonacci=(temporalidad == "1H"),
            incluir_soporte_resistencia=(temporalidad == "1D"),
        )
        if not velas:
            partes.append(f"{nombre}: no hay velas guardadas. No se inventaron.")
            continue
        partes.append(f"{nombre}: {len(velas)} velas, {_ultima(velas)}.")
        partes.extend(_hechos(nombre, analisis, velas))
        if analisis["atr"] is not None:
            partes.append(
                f"{nombre}: ATR {_precio(analisis['atr'])}. El ATR no es una señal."
            )
        if temporalidad == "1D":
            partes.append(_soporte(analisis["soporte_resistencia"]))
        if temporalidad == "1H":
            partes.append(_fibo(analisis["fibonacci"]))
    return partes


def _soporte(niveles: dict | None) -> str:
    if not niveles:
        return (
            "En el diario no hay un máximo y un mínimo actuales para nombrar "
            "la resistencia y el soporte. No se inventaron."
        )
    return (
        f"Diario: resistencia en el máximo más actual, {_precio(niveles['resistencia'])} "
        f"({niveles['resistencia_time_utc']}). "
        f"Soporte en el mínimo más actual, {_precio(niveles['soporte'])} "
        f"({niveles['soporte_time_utc']}). "
        "Todavía no está definido qué es desacelerar o romper sin confirmar."
    )


def decision_sin_propuesta(reglas: dict) -> list[str]:
    """Dice qué se puede decidir ahora. No inventa una compra ni una venta."""
    nulos = reglas["nulos"]
    return [
        "Qué se puede decidir con las reglas aprobadas:",
        "La estrategia está aprobada, versión "
        f"{reglas['version_aprobada']}. Estilo day trading: diario, 1 hora y 5 minutos.",
        "No se puede elegir una compra ni una venta. "
        "Faltan definiciones para la dirección del diario, "
        "el cambio de estructura de 1 hora y la entrada de 5 minutos.",
        "En el diario, la resistencia es el máximo más actual y el soporte es el mínimo más actual. "
        "Siguen sin definir, y no se rellenan: "
        "qué es desacelerar o romper sin confirmar; "
        "cómo se confirma el cambio de estructura en 1 hora; "
        "si la media de 50 es simple o exponencial; "
        "si el precio tiene que tocar, cerrar o quedarse en el retroceso; "
        "qué ruptura, cierre y confirmación pide la entrada de 5 minutos; "
        "qué cuenta como acierto verdaderamente alto; símbolos, horario y noticias.",
        f"Hay {len(nulos)} campos en null.",
        "La acción que sí se puede tomar ahora: no operar, "
        "seguir vigilando la lista y mirar primero el símbolo que pediste. "
        "Esto no es una propuesta de trade.",
    ]


def explicar(pregunta: str, simbolo: str, disco, conocimiento) -> dict:
    """Explica un símbolo. La conversación completa vive en conversacion.py."""
    from assistant.conversacion import Conversacion

    charla = Conversacion(disco, conocimiento)
    return charla.responder(pregunta, simbolo)
