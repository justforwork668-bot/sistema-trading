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
from assistant.vigilancia import Vigilancia

SI = {"si", "sí", "s"}
NO = {"no", "n"}
# Jhon pidió un plazo de 12 horas para responder SÍ o NO.
PLAZO_HORAS = 12
FORMATO_HORA = "%Y-%m-%dT%H:%M:%SZ"


def _plano(texto: str) -> str:
    descompuesto = unicodedata.normalize("NFD", texto.lower())
    return "".join(letra for letra in descompuesto if unicodedata.category(letra) != "Mn")


def _solo_respuesta(texto: str) -> str | None:
    limpio = re.sub(r"[¿?¡!.,;:]", "", texto).strip()
    plano = _plano(limpio)
    if plano in SI:
        return "si"
    if plano in NO:
        return "no"
    return None


class Conversacion:
    def __init__(self, disco, conocimiento, vigilancia: Vigilancia | None = None, diario: Path | None = None):
        self.disco = disco
        self.conocimiento = conocimiento
        self.vigilancia = vigilancia or Vigilancia(disco)
        self.diario = Path(diario) if diario else Path(disco.raiz) / "diario_confirmaciones.jsonl"
        self._lock = threading.Lock()
        self.pendiente: dict | None = None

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
        if caducada:
            salida["respuesta"] = (
                "La pregunta anterior caducó. Pasaron 12 horas sin respuesta.\n"
                + salida["respuesta"]
            )
            salida["decision"] = "caducada"
        return salida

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
            "Primero el contexto del gráfico. El SÍ o el NO va al final.",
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
        partes.append(
            "Después de este contexto, responde SÍ o NO. "
            "SÍ deja anotado que aceptas esta lectura y la acción de no operar. "
            "NO deja anotado que no la aceptas. "
            "Ninguna de las dos respuestas envía una orden. "
            "Tienes 12 horas para responder. Si no respondes en ese plazo, la pregunta caduca."
        )
        texto = "\n".join(partes)
        ahora = datetime.now(timezone.utc)
        caduca = ahora + timedelta(hours=PLAZO_HORAS)
        with self._lock:
            self.pendiente = {
                "simbolos": pedidos,
                "prioridad": prioridad,
                "pregunta": pregunta,
                "creada": ahora.strftime(FORMATO_HORA),
                "caduca": caduca.strftime(FORMATO_HORA),
            }
        return self._salida(
            texto,
            pide=True,
            simbolo=pedidos[0],
            simbolos=pedidos,
            caduca=caduca.strftime(FORMATO_HORA),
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
                "Después de ese contexto podrás responder SÍ o NO.",
                pide=False,
            )
        registro = {
            "hora_utc": datetime.now(timezone.utc).strftime(FORMATO_HORA),
            "respuesta": respuesta,
            "simbolos": pendiente["simbolos"],
            "prioridad": pendiente["prioridad"],
            "pregunta": pendiente["pregunta"],
            "propuesta": None,
            "orden_enviada": False,
        }
        self.diario.parent.mkdir(parents=True, exist_ok=True)
        with self.diario.open("a", encoding="utf-8") as archivo:
            archivo.write(json.dumps(registro, ensure_ascii=False) + "\n")
        if respuesta == "si":
            texto = (
                "Quedó anotado el SÍ. Aceptaste la lectura y la acción de no operar. "
                "No se envió ninguna orden. No hay una propuesta de trade."
            )
        else:
            texto = (
                "Quedó anotado el NO. No se envió ninguna orden. "
                "Puedes pedir otro análisis o cambiar la prioridad."
            )
        return self._salida(texto, pide=False, simbolo=pendiente["simbolos"][0], decision=respuesta)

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
    ) -> dict:
        vigilancia = self.vigilancia.resumen()
        return {
            "simbolo": simbolo or vigilancia["prioridad"],
            "simbolos": simbolos or ([simbolo] if simbolo else []),
            "prioridad": vigilancia["prioridad"],
            "respuesta": texto,
            "pide_confirmacion": pide,
            "decision": decision,
            "caduca": caduca,
            "caduca_en_segundos": caduca_en_segundos,
            "plazo_horas": PLAZO_HORAS,
            "propuesta": None,
            "ordenes": False,
            "vigilancia": vigilancia,
        }
