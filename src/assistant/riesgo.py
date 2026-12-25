"""Riesgo de la cuenta, según Jhon el 25 de diciembre de 2026.

El porcentaje no depende del tamaño del capital.
Para cuidar el capital, la recomendación es 0,50% del capital total.
El tope habitual es 1% o menos.
El 2% queda solo para una operación con acierto verdaderamente alto.
Ese acierto todavía no está definido, así que no se recomienda el 2%.
El lotaje en lotes no se calcula mientras falten el stop de la operación
o el valor del lote. No se inventa un lotaje.
"""

from __future__ import annotations

RIESGO_CUIDAR = 0.50
RIESGO_TOPE = 1.0
RIESGO_MAXIMO = 2.0


def dinero(capital: float, porcentaje: float) -> float:
    return capital * porcentaje / 100.0


def texto_dinero(valor: float) -> str:
    texto = f"{valor:.2f}".rstrip("0").rstrip(".")
    return texto.replace(".", ",")


def recomendacion(capital: float | None) -> list[str]:
    lineas = [
        "Para cuidar el capital, te recomiendo arriesgar el 0,50% del capital total.",
        "El tope habitual es 1% o menos.",
        "El 2% queda solo para una operación con un porcentaje de acierto verdaderamente alto.",
        "Ese acierto todavía no está definido, así que ahora no se recomienda el 2%.",
    ]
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
        "El lotaje en lotes todavía no se puede recomendar: "
        "falta la distancia al stop de esta operación y el valor de un lote. "
        "No hay broker y no se inventa ese valor. "
        "Puedes enviar el lotaje que quieras, cualquier número mayor que cero."
    )
    return lineas
