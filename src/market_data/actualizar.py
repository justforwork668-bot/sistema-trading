"""Pone al día las velas guardadas con lo que Dukascopy ya publicó.

Al abrir el programa se pide lo nuevo. Mientras sigue abierto, se vuelve
a pedir. No se inventan velas. Si la fuente aún no publicó el día o la
hora en curso, se deja el último dato real y se reintenta después.
"""

from __future__ import annotations

import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from market_data.agregar import agregar_desde_1m, agregar_diario_desde_1h
from market_data.dukascopy import (
    Instrumento,
    decodificar_bi5,
    descargar_archivo,
    inicio_archivo,
    leer_catalogo,
    url_ticks,
    url_vela,
)
from market_data.store import AlmacenVelas
from market_data.ticks import decodificar_ticks, velas_1m_desde_ticks

ORIGEN_1M = (
    "Dukascopy BID. Los minutos nuevos salen del archivo de 1 minuto "
    "o, si ese día aún no está publicado, de ticks reales de cada hora."
)


def fusionar_velas(existentes: list[dict], nuevas: list[dict]) -> list[dict]:
    """Junta velas por hora. Una vela nueva real sustituye a la misma hora anterior."""
    por_hora = {vela["time_utc"]: vela for vela in existentes}
    for vela in nuevas:
        por_hora[vela["time_utc"]] = vela
    return [por_hora[clave] for clave in sorted(por_hora)]


def _dia(momento: datetime) -> datetime:
    momento = momento.astimezone(timezone.utc)
    return datetime(momento.year, momento.month, momento.day, tzinfo=timezone.utc)


def _cache_1m(raiz: Path, simbolo: str, dia: datetime) -> Path:
    return raiz / "raw" / "dukascopy" / simbolo / f"{dia:%Y-%m-%d}_BID_1m.bi5"


def _cache_ticks(raiz: Path, simbolo: str, hora: datetime) -> Path:
    return raiz / "raw" / "dukascopy" / simbolo / f"{hora:%Y-%m-%d_%H}_BID_ticks.bi5"


def _bajar_1m_dia(instrumento: Instrumento, dia: datetime, raiz: Path, dia_en_curso: bool) -> list[dict]:
    url = url_vela(instrumento.simbolo, "BID", "1m", dia)
    contenido = descargar_archivo(
        url,
        _cache_1m(raiz, instrumento.simbolo, dia),
        forzar=dia_en_curso,
        guardar_ausente=not dia_en_curso,
    )
    if not contenido:
        return []
    return decodificar_bi5(contenido, instrumento.factor_precio, inicio_archivo("1m", dia))


def _bajar_ticks_hora(
    instrumento: Instrumento,
    hora: datetime,
    raiz: Path,
    hora_reciente: bool,
) -> list[dict]:
    url = url_ticks(instrumento.simbolo, hora)
    contenido = descargar_archivo(
        url,
        _cache_ticks(raiz, instrumento.simbolo, hora),
        forzar=hora_reciente,
        guardar_ausente=False,
    )
    if not contenido:
        return []
    ticks = decodificar_ticks(contenido, instrumento.factor_precio, hora)
    return velas_1m_desde_ticks(ticks)


def _horas_desde_1m(velas_1m: list[dict]) -> list[dict]:
    cubos: dict[str, list[dict]] = {}
    for vela in velas_1m:
        clave = vela["time_utc"][:13] + ":00:00Z"
        cubos.setdefault(clave, []).append(vela)
    salida = []
    for clave in sorted(cubos):
        grupo = cubos[clave]
        salida.append(
            {
                "time_utc": clave,
                "open": grupo[0]["open"],
                "high": max(item["high"] for item in grupo),
                "low": min(item["low"] for item in grupo),
                "close": grupo[-1]["close"],
                "volume": sum(item["volume"] or 0 for item in grupo),
            }
        )
    return salida


def actualizar_simbolo(
    almacen: AlmacenVelas,
    instrumento: Instrumento,
    ahora: datetime | None = None,
) -> dict:
    """Añade las velas nuevas de un símbolo. Conserva el histórico que ya estaba."""
    ahora = (ahora or datetime.now(timezone.utc)).astimezone(timezone.utc)
    simbolo = instrumento.simbolo
    minutos = almacen.leer_velas(simbolo, "1m")
    if minutos:
        ultimo = datetime.strptime(minutos[-1]["time_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=timezone.utc
        )
        # Se vuelve a pedir el último día guardado: ese archivo pudo estar incompleto.
        dia = _dia(ultimo)
    else:
        dia = _dia(ahora)

    nuevas_total = 0
    hoy = _dia(ahora)
    while dia <= hoy:
        en_curso = dia == hoy
        trozos: list[dict] = []
        try:
            del_archivo = _bajar_1m_dia(instrumento, dia, almacen.raiz, en_curso)
        except Exception:
            del_archivo = []
        if del_archivo:
            trozos.extend(del_archivo)
        else:
            # Si el archivo de minutos aún no está, se usan solo las horas
            # cuyos ticks Dukascopy ya publicó. La hora en curso puede faltar.
            hora = dia
            fin = ahora if en_curso else dia + timedelta(hours=23)
            while hora <= fin:
                reciente = en_curso and hora >= ahora.replace(
                    minute=0, second=0, microsecond=0
                ) - timedelta(hours=1)
                try:
                    trozos.extend(_bajar_ticks_hora(instrumento, hora, almacen.raiz, reciente))
                except Exception:
                    # Un corte de la fuente no borra lo ya bajado. Se reintenta en la siguiente vuelta.
                    hora += timedelta(hours=1)
                    continue
                hora += timedelta(hours=1)
        if trozos:
            minutos = fusionar_velas(minutos, trozos)
            _guardar_derivadas(almacen, instrumento, minutos)
            nuevas_total += len(trozos)
        dia += timedelta(days=1)

    ultima = minutos[-1]["time_utc"] if minutos else None
    return {
        "simbolo": simbolo,
        "velas_1m": len(minutos),
        "ultima": ultima,
        "nuevas": nuevas_total,
    }


def _guardar_derivadas(almacen: AlmacenVelas, instrumento: Instrumento, minutos: list[dict]) -> None:
    """Guarda los minutos nuevos y rearma 5m, 15m, 30m, 1H y 1D solo con datos reales."""
    simbolo = instrumento.simbolo
    almacen.guardar_velas(simbolo, instrumento.grupo, "1m", minutos, ORIGEN_1M)
    for temporalidad in ("5m", "15m", "30m"):
        agregadas = agregar_desde_1m(minutos, temporalidad)
        if agregadas:
            almacen.guardar_velas(
                simbolo,
                instrumento.grupo,
                temporalidad,
                agregadas,
                "Agregado solo con velas reales de 1 minuto. El archivo nativo de esta temporalidad no existe en esta fuente.",
            )

    horas = almacen.leer_velas(simbolo, "1H")
    horas = fusionar_velas(horas, _horas_desde_1m(minutos))
    if horas:
        almacen.guardar_velas(
            simbolo,
            instrumento.grupo,
            "1H",
            horas,
            "Horas previas conservadas. Las horas con minutos nuevos se arman solo con esos minutos reales.",
        )

    diarias = almacen.leer_velas(simbolo, "1D")
    anteriores = [vela for vela in diarias if not vela["time_utc"].startswith("2026-")]
    horas_2026 = [vela for vela in horas if vela["time_utc"].startswith("2026-")]
    diarias_2026 = agregar_diario_desde_1h(horas_2026) if horas_2026 else []
    juntas = anteriores + diarias_2026
    if juntas:
        almacen.guardar_velas(
            simbolo,
            instrumento.grupo,
            "1D",
            juntas,
            "Días anteriores a 2026 conservados. Los días de 2026 se arman con horas reales.",
        )

    almacen.guardar_simbolo(
        simbolo,
        instrumento.grupo,
        instrumento.nombre,
        instrumento.descripcion,
    )


class Actualizador:
    """Hilo que actualiza primero el símbolo que se está mirando."""

    def __init__(self, datos: Path):
        self.datos = Path(datos)
        self._prioridad = "XAUUSD"
        self._lock = threading.Lock()
        self._parar = threading.Event()
        self._hilo: threading.Thread | None = None
        self.estado = {
            "activa": False,
            "simbolo": None,
            "ultima": None,
            "mensaje": "La actualización todavía no ha empezado.",
            "error": None,
        }

    def pedir_prioridad(self, simbolo: str) -> None:
        with self._lock:
            self._prioridad = simbolo.upper()

    def arrancar(self) -> None:
        if self._hilo and self._hilo.is_alive():
            return
        self._parar.clear()
        self._hilo = threading.Thread(target=self._bucle, name="actualizar-velas", daemon=True)
        self._hilo.start()

    def parar(self) -> None:
        self._parar.set()

    def _bucle(self) -> None:
        self.estado["activa"] = True
        self.estado["mensaje"] = "Buscando el catálogo de Dukascopy para actualizar."
        catalogo: dict[str, Instrumento] = {}
        pendientes: list[str] = []
        while not self._parar.is_set():
            try:
                if not catalogo:
                    catalogo = {item.simbolo: item for item in leer_catalogo()}
                    pendientes = sorted(catalogo)
                with self._lock:
                    prioridad = self._prioridad
                orden = []
                if prioridad in catalogo:
                    orden.append(prioridad)
                # Un símbolo más por vuelta, para ir poniendo al día el resto sin frenar el gráfico.
                while pendientes:
                    otro = pendientes.pop(0)
                    pendientes.append(otro)
                    if otro != prioridad:
                        orden.append(otro)
                        break
                almacen = AlmacenVelas(self.datos)
                for simbolo in orden:
                    if self._parar.is_set():
                        break
                    self.estado["simbolo"] = simbolo
                    self.estado["mensaje"] = f"Actualizando {simbolo} con Dukascopy."
                    resultado = actualizar_simbolo(almacen, catalogo[simbolo])
                    self.estado["ultima"] = resultado["ultima"]
                    self.estado["error"] = None
                    self.estado["mensaje"] = (
                        f"{simbolo}: última vela de 1 minuto {resultado['ultima']} UTC."
                        if resultado["ultima"]
                        else f"{simbolo}: la fuente no entregó velas nuevas."
                    )
            except Exception as error:
                self.estado["error"] = str(error)
                self.estado["mensaje"] = "No se pudo actualizar ahora. Se reintenta. No se inventaron velas."
            self._parar.wait(20)
        self.estado["activa"] = False
