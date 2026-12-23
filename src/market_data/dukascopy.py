"""Descarga y lectura del histórico público de Dukascopy.

Esta fuente no es TradingView. Dukascopy publica archivos .bi5
(comprimidos) con velas ya hechas. Las horas de esos archivos están en UTC.

El precio de cada archivo BID es el bid. El archivo ASK es el ask.
El volumen que trae la vela es el volumen de Dukascopy, en millones de unidades.
No es el volumen de ticks de MetaTrader.
"""

from __future__ import annotations

import json
import lzma
import struct
import subprocess
import tempfile
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Catálogo público de instrumentos. Hace falta el Referer que pide Dukascopy.
CATALOGO_URL = "https://freeserv.dukascopy.com/2.0/index.php?path=common%2Finstruments"
DATAFEED = "https://datafeed.dukascopy.com/datafeed"

# Metales: no entran en la lista de divisas.
METALES = {"XAU", "XAG", "XPT", "XPD"}

# Divisas que Dukascopy usa en sus pares FX. Si un lado no está aquí,
# no entra en la lista de divisas. Así no se cuelan cripto como Aave o Bitcoin.
DIVISAS_FIAT = {
    "AED", "AUD", "CAD", "CHF", "CNH", "CZK", "DKK", "EUR", "GBP",
    "HKD", "HUF", "ILS", "JPY", "MXN", "NOK", "NZD", "PLN", "RON",
    "SAR", "SEK", "SGD", "THB", "TRY", "USD", "ZAR",
}

REGISTRO = struct.Struct(">IIIIIf")  # tiempo, open, close, low, high, volumen


@dataclass(frozen=True)
class Instrumento:
    simbolo: str
    nombre: str
    descripcion: str
    base: str
    cotizada: str
    pip: float
    grupo: str  # "oro" o "divisas"

    @property
    def factor_precio(self) -> float:
        # Dukascopy guarda el precio como entero. El factor es 10 / pip.
        if not self.pip:
            raise ValueError(f"El catálogo no trae pip para {self.simbolo}")
        return 10.0 / float(self.pip)


class ArchivoNoPublicado(Exception):
    """Dukascopy respondió que ese archivo no existe."""


def _pedir(url: str, referer: str | None = None, intentos: int = 4) -> bytes:
    """Pide un archivo con curl. Reintenta si la red o Dukascopy fallan un momento."""
    ultimo_error: Exception | None = None
    for intento in range(intentos):
        with tempfile.NamedTemporaryFile(delete=False) as temporal:
            destino = temporal.name
        comando = [
            "curl", "-sS", "-L", "--max-time", "25",
            "-A", "sistema-trading-fase1/0.1",
            "-o", destino,
            "-w", "%{http_code}",
            url,
        ]
        if referer:
            comando[1:1] = ["-H", f"Referer: {referer}"]
        try:
            resultado = subprocess.run(comando, capture_output=True, text=True, timeout=35)
            codigo = (resultado.stdout or "").strip()
            if codigo == "404":
                raise ArchivoNoPublicado(url)
            if resultado.returncode == 0 and codigo == "200":
                time.sleep(0.35)
                return Path(destino).read_bytes()
            ultimo_error = RuntimeError(
                f"curl codigo={codigo} exit={resultado.returncode} {resultado.stderr.strip()}"
            )
            if codigo in {"429", "503"}:
                time.sleep(4 * (intento + 1))
        except ArchivoNoPublicado:
            raise
        except Exception as error:
            ultimo_error = error
        finally:
            Path(destino).unlink(missing_ok=True)
        time.sleep(0.8 * (intento + 1))
    assert ultimo_error is not None
    raise ultimo_error


def leer_catalogo() -> list[Instrumento]:
    """Lee el catálogo de Dukascopy y separa oro y divisas.

    No se inventan símbolos: solo salen los que el catálogo nombra.
    """
    crudo = _pedir(CATALOGO_URL, referer="https://freeserv.dukascopy.com/")
    texto = crudo.decode("utf-8", errors="replace")
    inicio = texto.find("{")
    fin = texto.rfind("}")
    if inicio < 0 or fin < 0:
        raise RuntimeError("El catálogo de Dukascopy no llegó en el formato esperado.")
    datos = json.loads(texto[inicio : fin + 1])
    instrumentos = datos.get("instruments") or {}

    salida: list[Instrumento] = []
    for clave, info in instrumentos.items():
        if not isinstance(info, dict):
            continue
        base = str(info.get("base_currency") or "").upper()
        cotizada = str(info.get("quote_currency") or "").upper()
        simbolo = str(info.get("historical_filename") or "").upper()
        nombre = str(info.get("name") or clave)
        descripcion = str(info.get("description") or nombre)
        pip = info.get("pipValue")
        if pip is None or not simbolo:
            continue

        if base == "XAU" and simbolo.startswith("XAU"):
            grupo = "oro"
        elif (
            len(base) == 3
            and len(cotizada) == 3
            and base.isalpha()
            and cotizada.isalpha()
            and base in DIVISAS_FIAT
            and cotizada in DIVISAS_FIAT
            and simbolo == f"{base}{cotizada}"
        ):
            grupo = "divisas"
        else:
            continue

        salida.append(
            Instrumento(
                simbolo=simbolo,
                nombre=nombre,
                descripcion=descripcion,
                base=base,
                cotizada=cotizada,
                pip=float(pip),
                grupo=grupo,
            )
        )

    salida.sort(key=lambda item: (item.grupo, item.simbolo))
    return salida


def url_ticks(simbolo: str, momento: datetime) -> str:
    """Archivo de ticks de una hora. El mes de Dukascopy empieza en 00."""
    momento = momento.astimezone(timezone.utc)
    return (
        f"{DATAFEED}/{simbolo}/{momento.year:04d}/{momento.month - 1:02d}/"
        f"{momento.day:02d}/{momento.hour:02d}h_ticks.bi5"
    )


def url_vela(simbolo: str, lado: str, temporalidad: str, momento: datetime) -> str:
    """Arma la dirección del archivo. El mes de Dukascopy empieza en 00."""
    lado = lado.upper()
    anio = momento.year
    mes = momento.month - 1
    dia = momento.day
    if temporalidad == "1m":
        return f"{DATAFEED}/{simbolo}/{anio:04d}/{mes:02d}/{dia:02d}/{lado}_candles_min_1.bi5"
    if temporalidad == "1H":
        return f"{DATAFEED}/{simbolo}/{anio:04d}/{mes:02d}/{lado}_candles_hour_1.bi5"
    if temporalidad == "1D":
        return f"{DATAFEED}/{simbolo}/{anio:04d}/{lado}_candles_day_1.bi5"
    raise ValueError(f"Dukascopy no publica un archivo nativo para {temporalidad}")


def inicio_archivo(temporalidad: str, momento: datetime) -> datetime:
    """Hora UTC del comienzo del archivo, para sumar el desplazamiento de cada vela."""
    momento = momento.astimezone(timezone.utc)
    if temporalidad == "1m":
        return datetime(momento.year, momento.month, momento.day, tzinfo=timezone.utc)
    if temporalidad == "1H":
        return datetime(momento.year, momento.month, 1, tzinfo=timezone.utc)
    if temporalidad == "1D":
        return datetime(momento.year, 1, 1, tzinfo=timezone.utc)
    raise ValueError(temporalidad)


def decodificar_bi5(contenido: bytes, factor: float, inicio: datetime) -> list[dict]:
    """Convierte un .bi5 en velas. No rellena minutos que el archivo no trae.

    Se omiten las filas de relleno: volumen 0 y open=high=low=close.
    Esas filas las pone Dukascopy cuando el mercado está cerrado.
    No se sustituyen por velas inventadas: el hueco se queda como hueco.
    """
    if not contenido:
        return []
    crudo = lzma.decompress(contenido)
    if len(crudo) % REGISTRO.size != 0:
        raise ValueError("El archivo de velas no tiene el tamaño esperado.")

    velas: list[dict] = []
    for offset in range(0, len(crudo), REGISTRO.size):
        segundos, apertura, cierre, minimo, maximo, volumen = REGISTRO.unpack_from(crudo, offset)
        if volumen == 0 and apertura == cierre == minimo == maximo:
            continue
        instante = inicio + timedelta(seconds=int(segundos))
        velas.append(
            {
                "time_utc": instante.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "open": apertura / factor,
                "high": maximo / factor,
                "low": minimo / factor,
                "close": cierre / factor,
                "volume": float(volumen),
            }
        )
    return velas


def descargar_archivo(
    url: str,
    destino: Path,
    solo_cache: bool = False,
    forzar: bool = False,
    guardar_ausente: bool = True,
) -> bytes | None:
    """Descarga un archivo, o lo lee de la caché local si ya estaba.

    Devuelve None si Dukascopy responde que ese archivo no existe (404).
    Con solo_cache no sale a la red: sirve para reutilizar un ASK ya bajado.
    Con forzar se vuelve a pedir, porque el archivo del día o de la hora
    en curso puede crecer. guardar_ausente=False no deja un 404 fijo:
    ese archivo puede publicarse más tarde.
    """
    if destino.exists() and not forzar:
        return destino.read_bytes()
    if solo_cache:
        return None
    marca_ausente = destino.with_suffix(destino.suffix + ".missing")
    if marca_ausente.exists() and not forzar:
        return None
    try:
        contenido = _pedir(url)
    except ArchivoNoPublicado:
        if guardar_ausente:
            destino.parent.mkdir(parents=True, exist_ok=True)
            marca_ausente.write_text("404", encoding="utf-8")
        return None
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(contenido)
    if marca_ausente.exists():
        marca_ausente.unlink()
    return contenido
