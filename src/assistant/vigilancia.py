"""Vigila los símbolos que ya están en la lista.

Lee las velas guardadas. No inventa precios. No propone operaciones.
La prioridad solo cambia el orden de lectura.
"""

from __future__ import annotations

import threading
from datetime import datetime, timezone


class Vigilancia:
    def __init__(self, disco, al_priorizar=None):
        self.disco = disco
        self.al_priorizar = al_priorizar
        self.prioridad = "XAUUSD"
        self._cache: dict[str, dict] = {}
        self._lock = threading.Lock()
        self._parar = threading.Event()
        self._hilo: threading.Thread | None = None
        self.ultima_pasada: str | None = None
        self.estado = {
            "activa": False,
            "mensaje": "La vigilancia de la lista todavía no ha empezado.",
        }

    def simbolos(self) -> list[str]:
        grupos = self.disco.listar_simbolos()
        return [item["simbolo"] for item in grupos["oro"] + grupos["divisas"]]

    def conocidos(self) -> set[str]:
        return set(self.simbolos())

    def pedir_prioridad(self, simbolo: str) -> str:
        simbolo = simbolo.upper()
        if simbolo not in self.conocidos():
            raise ValueError("Ese símbolo no está en la lista guardada.")
        with self._lock:
            self.prioridad = simbolo
        if self.al_priorizar:
            self.al_priorizar(simbolo)
        return simbolo

    def arrancar(self) -> None:
        if self._hilo and self._hilo.is_alive():
            return
        self._parar.clear()
        self._hilo = threading.Thread(target=self._bucle, name="vigilancia", daemon=True)
        self._hilo.start()
        self.estado = {
            "activa": True,
            "mensaje": "Está vigilando los símbolos de la lista.",
        }

    def parar(self) -> None:
        self._parar.set()

    def resumen(self) -> dict:
        simbolos = self.simbolos()
        with self._lock:
            prioridad = self.prioridad
            vistos = len(self._cache)
        return {
            "simbolos": len(simbolos),
            "prioridad": prioridad,
            "revisados": vistos,
            "ultima_pasada": self.ultima_pasada,
            "estado": self.estado,
            "propuestas_de_trade": False,
            "ordenes": False,
        }

    def linea(self, simbolo: str) -> str:
        ficha = self._ficha(simbolo)
        if not ficha["tiene_velas"]:
            return f"{simbolo}: no hay velas de 1 hora guardadas. No se inventaron."
        cierre = ficha["cierre"]
        precio = f"{cierre:.3f}" if cierre is not None and abs(cierre) >= 50 else (
            f"{cierre:.5f}" if cierre is not None else "sin cierre"
        )
        faltan = [
            nombre
            for clave, nombre in (("1D", "diario"), ("1H", "1 hora"), ("5m", "5 minutos"))
            if clave not in ficha["temporalidades"]
        ]
        extra = ""
        if faltan:
            extra = " Faltan: " + ", ".join(faltan) + "."
        marca = " Prioridad." if simbolo == self.prioridad else ""
        return (
            f"{simbolo}: 1 hora, última vela {ficha['ultima']}, cierre {precio}."
            f"{extra}{marca}"
        )

    def texto_lista(self, limite_detalle: int | None = None) -> list[str]:
        grupos = self.disco.listar_simbolos()
        oro = [item["simbolo"] for item in grupos["oro"]]
        divisas = [item["simbolo"] for item in grupos["divisas"]]
        simbolos = oro + divisas
        prioridad = self.prioridad
        partes = [
            f"Estoy pendiente de {len(simbolos)} símbolos de la lista.",
            f"La prioridad ahora es {prioridad}.",
            "Puedes cambiarla desde el chat, por ejemplo: prioridad EURUSD.",
        ]
        if self.ultima_pasada:
            partes.append(f"Última revisión de la lista: {self.ultima_pasada}.")
        partes.append(self.linea(prioridad))
        partes.append(f"Oro: {len(oro)} símbolos vigilados.")
        detalle_oro = oro if limite_detalle is None else oro[:limite_detalle]
        for simbolo in detalle_oro:
            if simbolo != prioridad:
                partes.append(self.linea(simbolo))
        partes.append(
            f"Divisas: {len(divisas)} símbolos vigilados. "
            "Pide uno por su nombre para ver el diario, la hora y los 5 minutos."
        )
        return partes

    def revisar(self) -> None:
        simbolos = self.simbolos()
        prioridad = self.prioridad
        orden = [prioridad] + [simbolo for simbolo in simbolos if simbolo != prioridad]
        for simbolo in orden:
            if self._parar.is_set():
                return
            self._ficha(simbolo, forzar=True)
        self.ultima_pasada = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.estado = {
            "activa": True,
            "mensaje": (
                f"Vigilando {len(simbolos)} símbolos. Prioridad {self.prioridad}."
            ),
        }

    def _bucle(self) -> None:
        while not self._parar.is_set():
            try:
                self.revisar()
            except Exception:
                self.estado = {
                    "activa": True,
                    "mensaje": "La vigilancia no pudo leer la lista. Se vuelve a intentar.",
                }
            self._parar.wait(60)

    def _ficha(self, simbolo: str, forzar: bool = False) -> dict:
        ruta = self.disco.ruta_csv(simbolo, "1H")
        marca = ruta.stat().st_mtime if ruta.exists() else 0
        with self._lock:
            previa = self._cache.get(simbolo)
            if previa and not forzar and previa["marca"] == marca:
                return previa
        temporalidades = self.disco.temporalidades_disponibles(simbolo)
        velas = self.disco.leer_velas(simbolo, "1H") if "1H" in temporalidades else []
        ficha = {
            "marca": marca,
            "tiene_velas": bool(velas),
            "ultima": velas[-1]["time_utc"] if velas else None,
            "cierre": velas[-1]["close"] if velas else None,
            "temporalidades": temporalidades,
        }
        with self._lock:
            self._cache[simbolo] = ficha
        return ficha
