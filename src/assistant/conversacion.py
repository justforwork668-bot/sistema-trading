"""Conversación del chat.

Primero da el contexto del gráfico que se pidió analizar.
Después dice qué se puede decidir. Solo al final pregunta SÍ o NO.
Un SÍ o un NO no envía ninguna orden.
"""

from __future__ import annotations

import json
import re
import threading
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

from assistant.explicar import contexto_simbolo, decision_sin_propuesta
from assistant.riesgo import contrato, recomendacion, texto_dinero
from assistant.vigilancia import Vigilancia

SI = {"si", "sí", "s"}
NO = {"no", "n"}
# Jhon pidió un plazo de 12 horas para responder SÍ o NO.
PLAZO_HORAS = 12
FORMATO_HORA = "%Y-%m-%dT%H:%M:%SZ"


def _plano(texto: str) -> str:
    descompuesto = unicodedata.normalize("NFD", texto.lower())
    return "".join(letra for letra in descompuesto if unicodedata.category(letra) != "Mn")


def _numero_positivo(texto: str, sufijos: str) -> float | None:
    limpio = texto.strip().lower().replace(",", ".")
    limpio = re.sub(rf"\s*({sufijos})\s*$", "", limpio).strip()
    if not re.fullmatch(r"\d+(\.\d+)?", limpio):
        return None
    valor = float(limpio)
    if valor <= 0:
        return None
    return valor


def _lotaje(texto: str) -> float | None:
    return _numero_positivo(texto, r"lotes?|lotaje")


def _capital(texto: str) -> float | None:
    limpio = texto.strip().lower()
    limpio = re.sub(r"^(capital|cuenta)\s*[:=]?\s*", "", limpio).strip()
    return _numero_positivo(limpio, r"de capital|capital")


def _texto_lotaje(valor: float) -> str:
    texto = f"{valor:.4f}".rstrip("0").rstrip(".")
    return texto.replace(".", ",")


def _solo_respuesta(texto: str) -> str | None:
    limpio = re.sub(r"[¿?¡!.,;:]", "", texto).strip()
    plano = _plano(limpio)
    if plano in SI:
        return "si"
    if plano in NO:
        return "no"
    return None


class Conversacion:
    def __init__(
        self,
        disco,
        conocimiento,
        vigilancia: Vigilancia | None = None,
        diario: Path | None = None,
        capital: Path | None = None,
    ):
        self.disco = disco
        self.conocimiento = conocimiento
        self.vigilancia = vigilancia or Vigilancia(disco)
        self.diario = Path(diario) if diario else Path(disco.raiz) / "diario_confirmaciones.jsonl"
        self.capital_ruta = Path(capital) if capital else Path(disco.raiz) / "capital_cuenta.json"
        self._lock = threading.Lock()
        self.pendiente: dict | None = None

    def _ultimo_cierre(self, simbolo: str) -> float | None:
        for temporalidad in ("1H", "1D", "5m"):
            velas = self.disco.leer_velas(simbolo, temporalidad)
            if velas:
                return float(velas[-1]["close"])
        return None

    def _contratos(self, simbolos: list[str]) -> list[str]:
        return [contrato(simbolo, self._ultimo_cierre(simbolo)) for simbolo in simbolos]

    def capital_guardado(self) -> float | None:
        if not self.capital_ruta.exists():
            return None
        try:
            datos = json.loads(self.capital_ruta.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
        valor = datos.get("capital")
        if not isinstance(valor, (int, float)) or valor <= 0:
            return None
        return float(valor)

    def responder(self, pregunta: str, simbolo: str | None = None) -> dict:
        pregunta = (pregunta or "").strip()
        if not pregunta:
            raise ValueError("Escribe una pregunta.")
        caducada = self._caducar_si_toca()
        respuesta_corta = _solo_respuesta(pregunta)
        if respuesta_corta:
            if caducada:
                return self._salida(
                    "La pregunta caducó. Pasaron 12 horas sin respuesta. "
                    "Ese SÍ o ese NO ya no cuenta. No se envió ninguna orden. "
                    "Pide otro análisis si quieres un contexto nuevo.",
                    pide=False,
                    decision="caducada",
                )
            return self._cerrar(respuesta_corta)

        if self._espera_capital():
            capital = _capital(pregunta)
            if capital is not None:
                salida = self._guardar_capital(capital)
            elif self._parece_orden(pregunta):
                salida = self._seguir(pregunta, simbolo)
            else:
                salida = self._pedir_capital()
            if caducada:
                salida["respuesta"] = (
                    "La pregunta anterior caducó. Pasaron 12 horas sin respuesta.\n"
                    + salida["respuesta"]
                )
                salida["decision"] = "caducada"
            return salida

        if self._espera_lotaje():
            lotaje = _lotaje(pregunta)
            if lotaje is not None:
                salida = self._guardar_lotaje(lotaje, pregunta)
            elif self._parece_orden(pregunta):
                salida = self._seguir(pregunta, simbolo)
            else:
                salida = self._pedir_lotaje()
            if caducada:
                salida["respuesta"] = (
                    "La pregunta anterior caducó. Pasaron 12 horas sin respuesta.\n"
                    + salida["respuesta"]
                )
                salida["decision"] = "caducada"
            return salida

        salida = self._seguir(pregunta, simbolo)
        if caducada:
            salida["respuesta"] = (
                "La pregunta anterior caducó. Pasaron 12 horas sin respuesta.\n"
                + salida["respuesta"]
            )
            salida["decision"] = "caducada"
        return salida

    def _seguir(self, pregunta: str, simbolo: str | None) -> dict:
        mencionados = self._simbolos_en(pregunta)
        plano = _plano(pregunta)
        if self._pide_prioridad(plano):
            salida = self._prioridad(mencionados, simbolo)
        elif self._pide_lista(plano) and not self._pide_analisis(plano) and not mencionados:
            salida = self._lista()
        else:
            salida = self._analizar(
                pregunta, mencionados, simbolo, incluir_lista=self._pide_lista(plano)
            )
        return salida

    def _parece_orden(self, pregunta: str) -> bool:
        plano = _plano(pregunta)
        return bool(self._simbolos_en(pregunta)) or self._pide_prioridad(plano) or self._pide_lista(plano) or self._pide_analisis(plano)

    def _espera_capital(self) -> bool:
        pendiente = self.pendiente
        return bool(pendiente) and pendiente.get("fase") == "capital"

    def _espera_lotaje(self) -> bool:
        pendiente = self.pendiente
        return bool(pendiente) and pendiente.get("fase") == "lotaje"

    def _simbolos_en(self, pregunta: str) -> list[str]:
        conocidos = self.vigilancia.conocidos()
        hallados = []
        for pieza in re.findall(r"[A-Za-z]{6,12}", pregunta.upper()):
            if pieza in conocidos and pieza not in hallados:
                hallados.append(pieza)
        return hallados

    def _pide_prioridad(self, plano: str) -> bool:
        return any(
            marca in plano
            for marca in ("prioridad", "prioriza", "primero el", "primero la", "dale prioridad")
        )

    def _pide_lista(self, plano: str) -> bool:
        return any(
            marca in plano
            for marca in (
                "lista",
                "vigilando",
                "pendiente",
                "todos los activos",
                "todos los simbolos",
                "que estas mirando",
            )
        )

    def _pide_analisis(self, plano: str) -> bool:
        return any(
            marca in plano
            for marca in ("analiz", "mira", "revisa", "explica", "contexto", "grafico")
        )

    def _prioridad(self, mencionados: list[str], simbolo: str | None) -> dict:
        elegido = mencionados[0] if mencionados else (simbolo or "").upper()
        if not elegido:
            return self._salida(
                "Dime qué símbolo quieres poner primero. Ejemplo: prioridad XAUUSD.",
                pide=False,
            )
        try:
            self.vigilancia.pedir_prioridad(elegido)
        except ValueError as exc:
            return self._salida(str(exc), pide=False)
        partes = [
            f"Prioridad cambiada a {elegido}.",
            "Sigo pendiente de todos los símbolos de la lista.",
            "Cuando quieras el contexto de un gráfico, pide que lo analice.",
            "El SÍ o el NO llega después de ese contexto, no antes.",
        ]
        return self._salida("\n".join(partes), pide=False, simbolo=elegido)

    def _lista(self) -> dict:
        partes = self.vigilancia.texto_lista()
        partes.append(
            "Esta lista no es una propuesta. Si quieres el contexto de un gráfico, "
            "dime cuál analizar."
        )
        return self._salida("\n".join(partes), pide=False)

    def _analizar(
        self,
        pregunta: str,
        mencionados: list[str],
        simbolo: str | None,
        incluir_lista: bool = False,
    ) -> dict:
        pedidos = mencionados[:]
        if not pedidos:
            candidato = (simbolo or self.vigilancia.prioridad or "XAUUSD").upper()
            pedidos = [candidato]
        desconocidos = [item for item in pedidos if item not in self.vigilancia.conocidos()]
        if desconocidos:
            return self._salida(
                f"{desconocidos[0]} no está en la lista guardada. No se inventaron velas.",
                pide=False,
            )

        prioridad = self.vigilancia.prioridad
        pedidos.sort(key=lambda item: (item != prioridad, item))
        reglas = self.conocimiento.resumen()
        partes = [
            "Primero el contexto del gráfico. Después el capital, si falta, y el lotaje. El SÍ o el NO va al final.",
            f"Prioridad actual: {prioridad}.",
            f"Símbolos pedidos: {', '.join(pedidos)}.",
        ]
        if incluir_lista:
            partes.extend(self.vigilancia.texto_lista(limite_detalle=12))
            partes.append(
                "El detalle del diario, de 1 hora y de 5 minutos va solo "
                "en los símbolos pedidos, con la prioridad primero."
            )
        for item in pedidos:
            partes.extend(contexto_simbolo(item, self.disco))
        if len(pedidos) == 1:
            partes.append(
                f"También estoy pendiente de los otros símbolos de la lista "
                f"({self.vigilancia.resumen()['simbolos']} en total)."
            )
        partes.extend(decision_sin_propuesta(reglas))
        capital = self.capital_guardado()
        partes.extend(recomendacion(capital, self._contratos(pedidos)))
        if capital is None:
            partes.append(
                "Después de este contexto, dime el capital total de la cuenta. "
                "Luego te preguntaré el lotaje. Puedes enviar el número que quieras. "
                "Cuando esté el lotaje, preguntaré SÍ o NO. "
                "Tienes 12 horas para responder. Si no respondes en ese plazo, la pregunta caduca."
            )
            fase = "capital"
        else:
            partes.append(
                "Después de este contexto, dime el lotaje. "
                "Puedes enviar el número que quieras, mayor que cero. "
                "No hay un lotaje por defecto y no se inventa. "
                "Cuando lo digas, entonces preguntaré SÍ o NO. "
                "Tienes 12 horas para responder. Si no respondes en ese plazo, la pregunta caduca."
            )
            fase = "lotaje"
        texto = "\n".join(partes)
        ahora = datetime.now(timezone.utc)
        caduca = ahora + timedelta(hours=PLAZO_HORAS)
        with self._lock:
            self.pendiente = {
                "fase": fase,
                "simbolos": pedidos,
                "prioridad": prioridad,
                "pregunta": pregunta,
                "capital": capital,
                "lotaje": None,
                "creada": ahora.strftime(FORMATO_HORA),
                "caduca": caduca.strftime(FORMATO_HORA),
            }
        return self._salida(
            texto,
            pide=False,
            pide_capital=fase == "capital",
            pide_lotaje=fase == "lotaje",
            simbolo=pedidos[0],
            simbolos=pedidos,
            capital=capital,
            caduca=caduca.strftime(FORMATO_HORA),
            caduca_en_segundos=PLAZO_HORAS * 3600,
        )

    def _pedir_capital(self) -> dict:
        pendiente = self.pendiente or {}
        return self._salida(
            "Antes del lotaje, dime el capital total de la cuenta. "
            "Escribe un número mayor que cero, por ejemplo 10000. "
            "Con ese capital te diré cuánto es el 0,50% para cuidar el capital. "
            "No se inventa el capital.",
            pide=False,
            pide_capital=True,
            simbolo=(pendiente.get("simbolos") or [None])[0],
            simbolos=pendiente.get("simbolos"),
        )

    def _pedir_lotaje(self) -> dict:
        pendiente = self.pendiente or {}
        partes = recomendacion(
            pendiente.get("capital") or self.capital_guardado(),
            self._contratos(pendiente.get("simbolos") or []),
        )
        partes.append(
            "Antes del SÍ o el NO, dime el lotaje. "
            "Puedes enviar el número que quieras, mayor que cero, por ejemplo 0,10. "
            "No hay un lotaje por defecto."
        )
        return self._salida(
            "\n".join(partes),
            pide=False,
            pide_lotaje=True,
            simbolo=(pendiente.get("simbolos") or [None])[0],
            simbolos=pendiente.get("simbolos"),
            capital=pendiente.get("capital"),
        )

    def _guardar_capital(self, capital: float) -> dict:
        with self._lock:
            pendiente = self.pendiente
            if not pendiente or pendiente.get("fase") != "capital":
                return self._salida(
                    "Todavía no hay un contexto pendiente. "
                    "Primero pide que analice un gráfico. "
                    "Después de ese contexto te preguntaré el capital y el lotaje.",
                    pide=False,
                )
            pendiente["capital"] = capital
            pendiente["fase"] = "lotaje"
            caduca = pendiente["caduca"]
            simbolos = list(pendiente["simbolos"])
        self.capital_ruta.parent.mkdir(parents=True, exist_ok=True)
        self.capital_ruta.write_text(
            json.dumps({"capital": capital}, ensure_ascii=False),
            encoding="utf-8",
        )
        partes = [f"Capital anotado: {texto_dinero(capital)}."]
        partes.extend(recomendacion(capital, self._contratos(simbolos)))
        partes.append(
            "Ahora dime el lotaje. Puedes enviar el número que quieras, mayor que cero. "
            "Cuando lo digas, entonces preguntaré SÍ o NO."
        )
        return self._salida(
            "\n".join(partes),
            pide=False,
            pide_lotaje=True,
            simbolo=simbolos[0],
            simbolos=simbolos,
            capital=capital,
            caduca=caduca,
            caduca_en_segundos=PLAZO_HORAS * 3600,
        )

    def _guardar_lotaje(self, lotaje: float, escrito: str) -> dict:
        with self._lock:
            pendiente = self.pendiente
            if not pendiente or pendiente.get("fase") != "lotaje":
                return self._salida(
                    "Todavía no hay un contexto pendiente. "
                    "Primero pide que analice un gráfico. "
                    "Después de ese contexto te preguntaré el lotaje.",
                    pide=False,
                )
            pendiente["lotaje"] = lotaje
            pendiente["lotaje_texto"] = escrito.strip().replace(".", ",")
            pendiente["fase"] = "confirmacion"
            caduca = pendiente["caduca"]
            simbolos = list(pendiente["simbolos"])
            capital = pendiente.get("capital")
        texto = (
            f"Lotaje anotado: {pendiente['lotaje_texto']}. "
            "Eso es el número que enviaste. No es un lotaje por defecto.\n"
            "Después de este contexto y de ese lotaje, responde SÍ o NO. "
            "SÍ deja anotado que aceptas esta lectura, la acción de no operar y ese lotaje. "
            "NO deja anotado que no la aceptas. "
            "Ninguna de las dos respuestas envía una orden. "
            "Tienes 12 horas para responder. Si no respondes en ese plazo, la pregunta caduca."
        )
        return self._salida(
            texto,
            pide=True,
            simbolo=simbolos[0],
            simbolos=simbolos,
            lotaje=lotaje,
            capital=capital,
            caduca=caduca,
            caduca_en_segundos=PLAZO_HORAS * 3600,
        )

    def _cerrar(self, respuesta: str) -> dict:
        with self._lock:
            pendiente = self.pendiente
            self.pendiente = None
        if not pendiente:
            return self._salida(
                "Todavía no hay un contexto pendiente. "
                "Primero pide que analice un gráfico. "
                "Después de ese contexto te preguntaré el capital, el lotaje, y luego SÍ o NO.",
                pide=False,
            )
        if pendiente.get("fase") == "capital" or pendiente.get("capital") is None:
            with self._lock:
                self.pendiente = pendiente
            return self._pedir_capital()
        if pendiente.get("fase") != "confirmacion" or pendiente.get("lotaje") is None:
            with self._lock:
                self.pendiente = pendiente
            return self._pedir_lotaje()
        registro = {
            "hora_utc": datetime.now(timezone.utc).strftime(FORMATO_HORA),
            "respuesta": respuesta,
            "simbolos": pendiente["simbolos"],
            "prioridad": pendiente["prioridad"],
            "pregunta": pendiente["pregunta"],
            "capital": pendiente.get("capital"),
            "lotaje": pendiente["lotaje"],
            "propuesta": None,
            "orden_enviada": False,
        }
        self.diario.parent.mkdir(parents=True, exist_ok=True)
        with self.diario.open("a", encoding="utf-8") as archivo:
            archivo.write(json.dumps(registro, ensure_ascii=False) + "\n")
        lotaje = pendiente.get("lotaje_texto") or _texto_lotaje(pendiente["lotaje"])
        if respuesta == "si":
            texto = (
                f"Quedó anotado el SÍ, con lotaje {lotaje}. "
                "Aceptaste la lectura y la acción de no operar. "
                "No se envió ninguna orden. No hay una propuesta de trade."
            )
        else:
            texto = (
                f"Quedó anotado el NO, con lotaje {lotaje}. No se envió ninguna orden. "
                "Puedes pedir otro análisis o cambiar la prioridad."
            )
        return self._salida(
            texto,
            pide=False,
            simbolo=pendiente["simbolos"][0],
            decision=respuesta,
            lotaje=pendiente["lotaje"],
        )

    def _caducar_si_toca(self) -> bool:
        with self._lock:
            pendiente = self.pendiente
            if not pendiente:
                return False
            caduca = datetime.strptime(pendiente["caduca"], FORMATO_HORA).replace(tzinfo=timezone.utc)
            if datetime.now(timezone.utc) < caduca:
                return False
            self.pendiente = None
        registro = {
            "hora_utc": datetime.now(timezone.utc).strftime(FORMATO_HORA),
            "respuesta": "caducada",
            "simbolos": pendiente["simbolos"],
            "prioridad": pendiente["prioridad"],
            "pregunta": pendiente["pregunta"],
            "capital": pendiente.get("capital"),
            "lotaje": pendiente.get("lotaje"),
            "propuesta": None,
            "orden_enviada": False,
        }
        self.diario.parent.mkdir(parents=True, exist_ok=True)
        with self.diario.open("a", encoding="utf-8") as archivo:
            archivo.write(json.dumps(registro, ensure_ascii=False) + "\n")
        return True

    def _salida(
        self,
        texto: str,
        pide: bool,
        simbolo: str | None = None,
        simbolos: list[str] | None = None,
        decision: str | None = None,
        caduca: str | None = None,
        caduca_en_segundos: int | None = None,
        pide_capital: bool = False,
        pide_lotaje: bool = False,
        capital: float | None = None,
        lotaje: float | None = None,
    ) -> dict:
        vigilancia = self.vigilancia.resumen()
        return {
            "simbolo": simbolo or vigilancia["prioridad"],
            "simbolos": simbolos or ([simbolo] if simbolo else []),
            "prioridad": vigilancia["prioridad"],
            "respuesta": texto,
            "pide_confirmacion": pide,
            "pide_capital": pide_capital,
            "pide_lotaje": pide_lotaje,
            "capital": capital,
            "lotaje": lotaje,
            "decision": decision,
            "caduca": caduca,
            "caduca_en_segundos": caduca_en_segundos,
            "plazo_horas": PLAZO_HORAS,
            "propuesta": None,
            "ordenes": False,
            "vigilancia": vigilancia,
        }
