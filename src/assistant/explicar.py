"""Explica lo que hay en el gráfico y lo que dicen las reglas aprobadas.

No rellena un campo en null. No propone una operación. No envía órdenes.
"""

from __future__ import annotations

from analysis.niveles import analizar


def _ultima(velas: list[dict]) -> str:
    if not velas:
        return "No hay velas guardadas."
    vela = velas[-1]
    return (
        f"última vela {vela['time_utc']}, "
        f"cierre {vela['close']}, máximo {vela['high']}, mínimo {vela['low']}"
    )


def _fibo(fibo: dict | None) -> str:
    if not fibo:
        return "En esta temporalidad no se traza el Fibonacci. El Fibonacci de la estrategia es de 1 hora."
    sentido = (
        "del máximo al mínimo"
        if fibo["sentido"] == "maximo_a_minimo"
        else "del mínimo al máximo"
    )
    niveles = fibo["niveles"]
    return (
        f"Fibonacci de 1 hora, en la mecha, {sentido}. "
        f"Máximo {fibo['maximo']} ({fibo['maximo_time_utc']}). "
        f"Mínimo {fibo['minimo']} ({fibo['minimo_time_utc']}). "
        f"1/3 en {niveles['1/3']:.3f}, 1/2 en {niveles['1/2']:.3f}, "
        f"0,618 en {niveles['0.618']:.3f}, 2/3 en {niveles['2/3']:.3f}."
    )


def explicar(pregunta: str, simbolo: str, disco, conocimiento) -> dict:
    simbolo = simbolo.upper()
    reglas = conocimiento.resumen()
    partes = [
        f"Símbolo {simbolo}. Esto explica el gráfico y las reglas aprobadas.",
        "No propone una operación y no envía ninguna orden.",
    ]

    lecturas = {}
    for temporalidad, nombre in (("1D", "diario"), ("1H", "1 hora"), ("5m", "5 minutos")):
        velas = disco.leer_velas(simbolo, temporalidad)
        analisis = analizar(velas, incluir_fibonacci=(temporalidad == "1H"))
        lecturas[temporalidad] = (nombre, velas, analisis)
        if not velas:
            partes.append(f"{nombre}: no hay velas guardadas. No se inventaron.")
            continue
        partes.append(
            f"{nombre}: {len(velas)} velas, {_ultima(velas)}. "
            f"Swings {len(analisis['swings'])}, rupturas {len(analisis['rupturas'])}."
        )
        if analisis["atr"] is not None:
            partes.append(f"{nombre}: ATR {analisis['atr']:.5f}. El ATR no es una señal.")
        if temporalidad == "1H":
            partes.append(_fibo(analisis["fibonacci"]))

    nulos = reglas["nulos"]
    partes.append(
        "La estrategia está aprobada, versión "
        f"{reglas['version_aprobada']}. Estilo day trading: diario, 1 hora y 5 minutos."
    )
    partes.append(
        "Siguen sin definir, y no se rellenan: "
        "cómo se reconoce soporte o resistencia en el diario; "
        "qué es desacelerar o romper sin confirmar; "
        "cómo se confirma el cambio de estructura en 1 hora; "
        "si la media de 50 es simple o exponencial; "
        "si el precio tiene que tocar, cerrar o quedarse en el retroceso; "
        "qué ruptura, cierre y confirmación pide la entrada de 5 minutos; "
        "el riesgo por operación; símbolos, horario y noticias."
    )
    partes.append(f"Hay {len(nulos)} campos en null.")

    texto = pregunta.lower()
    if "trade" in texto or "oper" in texto or "por qué no" in texto or "porque no" in texto:
        partes.append(
            "No se puede decir que haya una operación. "
            "Faltan definiciones necesarias para la dirección del diario, "
            "la estructura de 1 hora y la entrada de 5 minutos. "
            "El Fibonacci se puede describir, pero no está definido si el precio "
            "tiene que tocar, cerrar o quedarse en la zona. "
            "Por eso la respuesta es que no hay propuesta."
        )
    else:
        partes.append(
            "Si preguntas por qué no hay operación, la respuesta es la misma: "
            "faltan definiciones y el sistema no propone trades."
        )

    return {
        "simbolo": simbolo,
        "respuesta": "\n".join(partes),
        "propuesta": None,
        "ordenes": False,
    }
