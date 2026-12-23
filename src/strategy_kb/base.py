"""Carga la versión aprobada de la estrategia y guarda documentos que se suban.

La estrategia de partida ya fue aprobada por Jhon Pareja el 22 de diciembre de 2026.
Este módulo no la vuelve a pedir. Los campos en null se quedan en null.
Subir un PDF o un texto guarda el documento. No cambia las reglas aprobadas
y no inventa una ficha nueva.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

import yaml

VERSION_ACTIVA = 1


def _nulos(valor, ruta: str = "") -> list[str]:
    encontrados: list[str] = []
    if valor is None:
        encontrados.append(ruta or "(raiz)")
        return encontrados
    if isinstance(valor, dict):
        for clave, hijo in valor.items():
            siguiente = f"{ruta}.{clave}" if ruta else str(clave)
            encontrados.extend(_nulos(hijo, siguiente))
    elif isinstance(valor, list):
        for indice, hijo in enumerate(valor):
            encontrados.extend(_nulos(hijo, f"{ruta}[{indice}]"))
    return encontrados


def _texto_pdf(contenido: bytes) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise RuntimeError("Falta pypdf para leer un PDF.") from exc
    from io import BytesIO

    lector = PdfReader(BytesIO(contenido))
    partes = []
    for pagina in lector.pages:
        partes.append(pagina.extract_text() or "")
    return "\n".join(partes).strip()


class BaseConocimiento:
    def __init__(self, raiz: Path, datos: Path):
        self.raiz = Path(raiz)
        self.datos = Path(datos)
        self.reglas_ruta = self.raiz / "docs" / "reglas-aprobadas" / f"version-{VERSION_ACTIVA}.yaml"
        self.documento_ruta = self.raiz / "docs" / "estrategia" / "estrategia-aprobada.md"
        self.subidas = self.datos / "estrategia" / "subidas"

    def reglas(self) -> dict:
        if not self.reglas_ruta.exists():
            raise FileNotFoundError("No está la versión aprobada de la estrategia.")
        datos = yaml.safe_load(self.reglas_ruta.read_text(encoding="utf-8"))
        if not isinstance(datos, dict) or datos.get("estado") != "aprobada":
            raise ValueError("La versión cargada no está marcada como aprobada.")
        return datos

    def resumen(self) -> dict:
        reglas = self.reglas()
        retroceso = reglas["day_trading"]["retroceso"]
        return {
            "version_aprobada": VERSION_ACTIVA,
            "estado": "aprobada",
            "aprobada_por": reglas.get("aprobada_por"),
            "fecha_aprobacion": reglas.get("fecha_aprobacion"),
            "estilo": "day_trading",
            "fibonacci": {
                "temporalidad": retroceso.get("temporalidad_del_trazo_en_day_trading"),
                "anclas": retroceso.get("definicion_impulso_y_anclas"),
                "mecha_o_cuerpo": retroceso.get("mecha_o_cuerpo"),
                "sentido_del_trazo": retroceso.get("sentido_del_trazo"),
                "ventana_velas": retroceso.get("ventana_velas"),
            },
            "nulos": _nulos(reglas),
            "reglas": reglas,
            "documento": self.documento_ruta.read_text(encoding="utf-8")
            if self.documento_ruta.exists()
            else "",
            "propuestas_de_trade": False,
            "aviso": (
                "Estas reglas ya están aprobadas. Los puntos en null no están definidos "
                "y no se rellenan. El sistema no propone operaciones."
            ),
        }

    def listar_subidas(self) -> list[dict]:
        if not self.subidas.exists():
            return []
        indice = self.subidas / "indice.json"
        if not indice.exists():
            return []
        return json.loads(indice.read_text(encoding="utf-8"))

    def guardar_subida(self, nombre: str, contenido: bytes) -> dict:
        nombre_limpio = Path(nombre).name
        if not nombre_limpio or nombre_limpio in {".", ".."}:
            raise ValueError("El archivo no tiene un nombre válido.")
        sufijo = Path(nombre_limpio).suffix.lower()
        if sufijo not in {".pdf", ".txt", ".md"}:
            raise ValueError("Solo se aceptan PDF, TXT o MD.")
        if sufijo == ".pdf":
            texto = _texto_pdf(contenido)
        else:
            texto = contenido.decode("utf-8")
        self.subidas.mkdir(parents=True, exist_ok=True)
        marca = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        seguro = re.sub(r"[^A-Za-z0-9._-]+", "_", nombre_limpio)
        destino = self.subidas / f"{marca}_{seguro}"
        destino.write_bytes(contenido)
        texto_ruta = destino.with_suffix(destino.suffix + ".txt")
        texto_ruta.write_text(texto, encoding="utf-8")
        registro = {
            "nombre": nombre_limpio,
            "guardado": destino.name,
            "texto": texto,
            "cambia_reglas_aprobadas": False,
            "aviso": "El documento quedó guardado. No sustituye la versión aprobada y no crea reglas nuevas.",
        }
        indice = self.listar_subidas()
        indice.append({clave: registro[clave] for clave in ("nombre", "guardado", "cambia_reglas_aprobadas")})
        (self.subidas / "indice.json").write_text(
            json.dumps(indice, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return registro
