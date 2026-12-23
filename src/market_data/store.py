"""Almacén local de velas: archivos CSV y un índice en SQLite.

Si se cierra el programa y se vuelve a abrir, las velas siguen en disco.
Las horas se guardan en UTC.
"""

from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

COLUMNAS = [
    "time_utc",
    "open",
    "high",
    "low",
    "close",
    "volume",
    "ask_open",
    "ask_high",
    "ask_low",
    "ask_close",
    "ask_volume",
]

TEMPORALIDADES = ("1D", "1H", "30m", "15m", "5m", "1m")


class AlmacenVelas:
    def __init__(self, raiz: Path):
        self.raiz = Path(raiz)
        self.carpeta = self.raiz / "candles"
        self.sqlite = self.raiz / "market.sqlite"
        self.carpeta.mkdir(parents=True, exist_ok=True)
        self._crear_indice()

    def _crear_indice(self) -> None:
        with sqlite3.connect(self.sqlite) as conexion:
            conexion.execute(
                """
                CREATE TABLE IF NOT EXISTS series (
                    simbolo TEXT NOT NULL,
                    grupo TEXT NOT NULL,
                    temporalidad TEXT NOT NULL,
                    archivo TEXT NOT NULL,
                    velas INTEGER NOT NULL,
                    primera TEXT,
                    ultima TEXT,
                    origen TEXT NOT NULL,
                    PRIMARY KEY (simbolo, temporalidad)
                )
                """
            )
            conexion.execute(
                """
                CREATE TABLE IF NOT EXISTS simbolos (
                    simbolo TEXT PRIMARY KEY,
                    grupo TEXT NOT NULL,
                    nombre TEXT NOT NULL,
                    descripcion TEXT NOT NULL
                )
                """
            )
            conexion.commit()

    def ruta_csv(self, simbolo: str, temporalidad: str) -> Path:
        return self.carpeta / simbolo / f"{temporalidad}.csv"

    def guardar_simbolo(self, simbolo: str, grupo: str, nombre: str, descripcion: str) -> None:
        with sqlite3.connect(self.sqlite) as conexion:
            conexion.execute(
                """
                INSERT INTO simbolos (simbolo, grupo, nombre, descripcion)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(simbolo) DO UPDATE SET
                    grupo=excluded.grupo,
                    nombre=excluded.nombre,
                    descripcion=excluded.descripcion
                """,
                (simbolo, grupo, nombre, descripcion),
            )
            conexion.commit()

    def guardar_velas(
        self,
        simbolo: str,
        grupo: str,
        temporalidad: str,
        velas: list[dict],
        origen: str,
    ) -> None:
        """Escribe las velas en CSV y actualiza el índice. No inventa filas."""
        if temporalidad not in TEMPORALIDADES:
            raise ValueError(f"Temporalidad no prevista: {temporalidad}")
        ruta = self.ruta_csv(simbolo, temporalidad)
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ordenadas = sorted(velas, key=lambda vela: vela["time_utc"])
        with ruta.open("w", newline="", encoding="utf-8") as archivo:
            escritor = csv.DictWriter(archivo, fieldnames=COLUMNAS, extrasaction="ignore")
            escritor.writeheader()
            for vela in ordenadas:
                fila = {columna: vela.get(columna, "") for columna in COLUMNAS}
                escritor.writerow(fila)

        primera = ordenadas[0]["time_utc"] if ordenadas else None
        ultima = ordenadas[-1]["time_utc"] if ordenadas else None
        with sqlite3.connect(self.sqlite) as conexion:
            conexion.execute(
                """
                INSERT INTO series (
                    simbolo, grupo, temporalidad, archivo, velas, primera, ultima, origen
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(simbolo, temporalidad) DO UPDATE SET
                    grupo=excluded.grupo,
                    archivo=excluded.archivo,
                    velas=excluded.velas,
                    primera=excluded.primera,
                    ultima=excluded.ultima,
                    origen=excluded.origen
                """,
                (
                    simbolo,
                    grupo,
                    temporalidad,
                    str(ruta.relative_to(self.raiz)),
                    len(ordenadas),
                    primera,
                    ultima,
                    origen,
                ),
            )
            conexion.commit()

    def leer_velas(self, simbolo: str, temporalidad: str) -> list[dict]:
        """Lee las velas del disco. Un reinicio usa este mismo camino."""
        ruta = self.ruta_csv(simbolo, temporalidad)
        if not ruta.exists():
            return []
        velas: list[dict] = []
        with ruta.open(newline="", encoding="utf-8") as archivo:
            for fila in csv.DictReader(archivo):
                vela = {
                    "time_utc": fila["time_utc"],
                    "open": float(fila["open"]),
                    "high": float(fila["high"]),
                    "low": float(fila["low"]),
                    "close": float(fila["close"]),
                    "volume": float(fila["volume"]) if fila.get("volume") not in (None, "") else None,
                }
                if fila.get("ask_close") not in (None, ""):
                    vela["ask_open"] = float(fila["ask_open"])
                    vela["ask_high"] = float(fila["ask_high"])
                    vela["ask_low"] = float(fila["ask_low"])
                    vela["ask_close"] = float(fila["ask_close"])
                    vela["ask_volume"] = (
                        float(fila["ask_volume"]) if fila.get("ask_volume") not in (None, "") else None
                    )
                velas.append(vela)
        return velas

    def listar_simbolos(self) -> dict[str, list[dict]]:
        """Símbolos que de verdad tienen velas guardadas, separados en oro y divisas."""
        grupos = {"oro": [], "divisas": []}
        with sqlite3.connect(self.sqlite) as conexion:
            conexion.row_factory = sqlite3.Row
            filas = conexion.execute(
                """
                SELECT s.simbolo, s.grupo, s.nombre, s.descripcion,
                       COUNT(se.temporalidad) AS series
                FROM simbolos s
                JOIN series se ON se.simbolo = s.simbolo
                WHERE se.velas > 0
                GROUP BY s.simbolo
                ORDER BY s.simbolo
                """
            ).fetchall()
        for fila in filas:
            grupo = fila["grupo"]
            if grupo not in grupos:
                continue
            grupos[grupo].append(
                {
                    "simbolo": fila["simbolo"],
                    "nombre": fila["nombre"],
                    "descripcion": fila["descripcion"],
                }
            )
        return grupos

    def temporalidades_disponibles(self, simbolo: str) -> list[str]:
        with sqlite3.connect(self.sqlite) as conexion:
            filas = conexion.execute(
                """
                SELECT temporalidad FROM series
                WHERE simbolo = ? AND velas > 0
                """,
                (simbolo,),
            ).fetchall()
        presentes = {fila[0] for fila in filas}
        return [nombre for nombre in TEMPORALIDADES if nombre in presentes]

    def resumen(self) -> dict:
        with sqlite3.connect(self.sqlite) as conexion:
            series = conexion.execute("SELECT COUNT(*) FROM series WHERE velas > 0").fetchone()[0]
            velas = conexion.execute("SELECT COALESCE(SUM(velas), 0) FROM series").fetchone()[0]
        simbolos = self.listar_simbolos()
        return {
            "simbolos_oro": len(simbolos["oro"]),
            "simbolos_divisas": len(simbolos["divisas"]),
            "series": series,
            "velas": velas,
        }
