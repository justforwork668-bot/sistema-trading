"""Riesgo de la cuenta y tamaño del lote, según Jhon el 25 de diciembre de 2026.

El porcentaje no depende del tamaño del capital.
Para cuidar el capital, la recomendación es 0,50% del capital total.
El tope habitual es 1% o menos.
El 2% queda solo para una operación con acierto verdaderamente alto.
Ese acierto todavía no está definido, así que no se recomienda el 2%.

En Forex, 1 lote estándar son 100.000 unidades de la divisa base.
En oro, 1 lote estándar son 100 onzas troy. El valor nominal es
100 por el precio actual. No es un precio fijo.
El apalancamiento lo pone Jhon en el broker y solo él lo cambia, a mano.
El sistema no lo modifica.
El número de lotes no se calcula mientras falte la distancia al stop.
No se inventa un lotaje.
"""

from __future__ import annotations

RIESGO_CUIDAR = 0.50
RIESGO_TOPE = 1.0
RIESGO_MAXIMO = 2.0
LOTE_FOREX = 100_000
LOTE_ORO_ONZAS = 100


def dinero(capital: float, porcentaje: float) -> float:
    return capital * porcentaje / 100.0


def texto_dinero(valor: float) -> str:
    texto = f"{valor:.2f}".rstrip("0").rstrip(".")
    return texto.replace(".", ",")


def _precio(valor: float) -> str:
    if abs(valor) >= 50:
        return f"{valor:.3f}".replace(".", ",")
    return f"{valor:.5f}".replace(".", ",")


def contrato(simbolo: str, precio: float | None) -> str:
    simbolo = simbolo.upper()
    base = simbolo[:3]
    cotizada = simbolo[3:6] if len(simbolo) >= 6 else ""
    if simbolo.startswith("XAU"):
        texto = (
            f"{simbolo}: 1 lote estándar son {LOTE_ORO_ONZAS} onzas troy. "
            "El valor nominal es 100 por el precio actual. No es un precio fijo."
        )
        if precio is None:
            return texto + " No hay un precio guardado para calcular ese valor."
        nominal = LOTE_ORO_ONZAS * precio
        moneda = f" {cotizada}" if cotizada else ""
        return (
            texto
            + f" Con el último cierre {_precio(precio)}, "
            f"1 lote vale {texto_dinero(nominal)}{moneda} nominales."
        )
    texto = (
        f"{simbolo}: 1 lote estándar son 100.000 unidades de la divisa base"
        f"{', ' + base if base else ''}."
    )
    if precio is None or not cotizada:
        return texto + " No hay un precio guardado para el valor nominal."
    nominal = LOTE_FOREX * precio
    return (
        texto
        + f" Con el último cierre {_precio(precio)}, "
        f"1 lote equivale a {texto_dinero(nominal)} {cotizada} nominales."
    )


def recomendacion(capital: float | None, contratos: list[str] | None = None) -> list[str]:
    lineas = [
        "Para cuidar el capital, te recomiendo arriesgar el 0,50% del capital total.",
        "El tope habitual es 1% o menos.",
        "El 2% queda solo para una operación con un porcentaje de acierto verdaderamente alto.",
        "Ese acierto todavía no está definido, así que ahora no se recomienda el 2%.",
    ]
    if contratos:
        lineas.extend(contratos)
    lineas.append(
        "El apalancamiento lo pones tú en el broker y solo tú lo cambias, a mano. "
        "El sistema no lo modifica. El margen para abrir depende de ese apalancamiento."
    )
    if capital is None:
        lineas.append(
            "Dime el capital total de la cuenta para pasar ese 0,50% a dinero. "
            "No se inventa el capital."
        )
        return lineas
    cuidar = dinero(capital, RIESGO_CUIDAR)
    tope = dinero(capital, RIESGO_TOPE)
    lineas.append(
        f"Con capital {texto_dinero(capital)}, el 0,50% son {texto_dinero(cuidar)} "
        f"y el 1% son {texto_dinero(tope)}."
    )
    lineas.append(
        "El número de lotes todavía no se puede recomendar: "
        "falta la distancia al stop de esta operación. "
        "Sin esa distancia no se sabe cuánto se pierde si salta el stop. "
        "Puedes enviar el lotaje que quieras, cualquier número mayor que cero."
    )
    return lineas
