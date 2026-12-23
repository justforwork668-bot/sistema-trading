"""Aplicación local.

Muestra velas, dibuja hechos del gráfico y carga la estrategia ya aprobada.
El chat vigila la lista, da el contexto y solo después pregunta SÍ o NO.
No envía órdenes, no habla con un broker y no propone compras ni ventas.
"""

from __future__ import annotations

import json
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from analysis.niveles import analizar
from assistant.conversacion import Conversacion
from assistant.telegram import ChatTelegram
from assistant.vigilancia import Vigilancia
from market_data.actualizar import Actualizador
from market_data.store import TEMPORALIDADES, AlmacenVelas
from strategy_kb.base import BaseConocimiento

RAIZ = Path(__file__).resolve().parents[2]
DATOS = Path(os.environ.get("DATA_DIR", RAIZ / "data"))
ESTATICOS = RAIZ / "src" / "chart" / "static"
ACTUALIZADOR = Actualizador(DATOS)
CONOCIMIENTO = BaseConocimiento(RAIZ, DATOS)


def _cargar_entorno() -> None:
    ruta = RAIZ / ".env"
    if not ruta.exists():
        return
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        clave, valor = linea.split("=", 1)
        os.environ.setdefault(clave.strip(), valor.strip())


_cargar_entorno()


def almacen() -> AlmacenVelas:
    return AlmacenVelas(DATOS)


VIGILANCIA = Vigilancia(almacen(), al_priorizar=ACTUALIZADOR.pedir_prioridad)
CHARLA = Conversacion(almacen(), CONOCIMIENTO, VIGILANCIA)


def _respuesta_chat(pregunta: str, simbolo: str | None = None) -> str:
    return CHARLA.responder(pregunta, simbolo)["respuesta"]


TELEGRAM = ChatTelegram(_respuesta_chat)


@asynccontextmanager
async def ciclo(app: FastAPI):
    # Las pruebas apagan la red con ACTUALIZAR=0. En el uso normal se actualiza solo.
    if os.environ.get("ACTUALIZAR", "1") != "0":
        ACTUALIZADOR.arrancar()
    if os.environ.get("VIGILAR", "1") != "0":
        VIGILANCIA.arrancar()
    if os.environ.get("TELEGRAM", "1") != "0":
        TELEGRAM.arrancar()
    yield
    TELEGRAM.parar()
    VIGILANCIA.parar()
    ACTUALIZADOR.parar()


app = FastAPI(
    title="Sistema de trading — Fase 5",
    docs_url=None,
    redoc_url=None,
    lifespan=ciclo,
)
app.mount("/static", StaticFiles(directory=ESTATICOS), name="static")


@app.get("/")
def inicio():
    return FileResponse(ESTATICOS / "index.html")


@app.get("/estrategia")
def pagina_estrategia():
    return FileResponse(ESTATICOS / "estrategia.html")


@app.get("/chat")
def pagina_chat():
    return FileResponse(ESTATICOS / "chat.html")


@app.get("/api/estado")
def estado():
    disco = almacen()
    informe_ruta = DATOS / "informe_descarga.json"
    informe = None
    if informe_ruta.exists():
        informe = json.loads(informe_ruta.read_text(encoding="utf-8"))
    return {
        "fase": 5,
        "telegram": TELEGRAM.estado,
        "vigilancia": VIGILANCIA.resumen(),
        "estrategia": {
            "version_aprobada": 1,
            "estado": "aprobada",
            "propuestas_de_trade": False,
        },
        "ordenes": False,
        "senales": False,
        "broker": False,
        "plazo_confirmacion_horas": 12,
        "zona_horaria": "UTC",
        "precio_grafico": "bid",
        "almacen": disco.resumen(),
        "informe": {
            "oro_cargado": (informe or {}).get("oro_cargado", []),
            "divisas_cargadas": (informe or {}).get("divisas_cargadas", []),
            "oro_no_descargado": (informe or {}).get("oro_no_descargado", []),
            "divisas_no_descargadas": (informe or {}).get("divisas_no_descargadas", []),
        }
        if informe
        else None,
    }


@app.get("/api/simbolos")
def simbolos():
    return almacen().listar_simbolos()


@app.get("/api/vigilancia")
def vigilancia():
    """Dice qué lista se está mirando. No propone operaciones."""
    return VIGILANCIA.resumen()


@app.get("/api/actualizacion")
def actualizacion(simbolo: str | None = None):
    """Dice si el programa está pidiendo velas nuevas. No envía órdenes."""
    if simbolo:
        ACTUALIZADOR.pedir_prioridad(simbolo)
    return ACTUALIZADOR.estado


@app.get("/api/velas")
def velas(
    simbolo: str = Query(..., min_length=6, max_length=12),
    temporalidad: str = Query(...),
):
    if temporalidad not in TEMPORALIDADES:
        raise HTTPException(status_code=400, detail="Temporalidad no válida.")
    simbolo = simbolo.upper()
    ACTUALIZADOR.pedir_prioridad(simbolo)
    disco = almacen()
    grupos = disco.listar_simbolos()
    conocidos = {item["simbolo"] for item in grupos["oro"] + grupos["divisas"]}
    if simbolo not in conocidos:
        raise HTTPException(status_code=404, detail="Ese símbolo no está guardado en local.")
    disponibles = disco.temporalidades_disponibles(simbolo)
    if temporalidad not in disponibles:
        return {
            "simbolo": simbolo,
            "temporalidad": temporalidad,
            "disponible": False,
            "aviso": "Esta temporalidad no está guardada para este símbolo. No se inventaron velas.",
            "velas": [],
        }
    return {
        "simbolo": simbolo,
        "temporalidad": temporalidad,
        "disponible": True,
        "zona_horaria": "UTC",
        "precio": "bid",
        "velas": disco.leer_velas(simbolo, temporalidad),
    }


@app.get("/api/analisis")
def analisis(
    simbolo: str = Query(..., min_length=6, max_length=12),
    temporalidad: str = Query(...),
):
    """Hechos del gráfico sobre las velas guardadas. No propone operaciones."""
    if temporalidad not in TEMPORALIDADES:
        raise HTTPException(status_code=400, detail="Temporalidad no válida.")
    simbolo = simbolo.upper()
    disco = almacen()
    grupos = disco.listar_simbolos()
    conocidos = {item["simbolo"] for item in grupos["oro"] + grupos["divisas"]}
    if simbolo not in conocidos:
        raise HTTPException(status_code=404, detail="Ese símbolo no está guardado en local.")
    velas_guardadas = disco.leer_velas(simbolo, temporalidad)
    resultado = analizar(
        velas_guardadas,
        incluir_fibonacci=(temporalidad == "1H"),
        incluir_soporte_resistencia=(temporalidad == "1D"),
    )
    resultado["simbolo"] = simbolo
    resultado["temporalidad"] = temporalidad
    resultado["velas"] = len(velas_guardadas)
    return resultado


@app.post("/api/chat")
async def chat(request: Request):
    """Da el contexto del gráfico. El SÍ o el NO llega después. No envía órdenes."""
    datos = await request.json()
    pregunta = str(datos.get("pregunta") or "").strip()
    simbolo = str(datos.get("simbolo") or "").strip() or None
    if not pregunta:
        raise HTTPException(status_code=400, detail="Escribe una pregunta.")
    try:
        return CHARLA.responder(pregunta, simbolo)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/estrategia")
def estrategia():
    """Devuelve la versión aprobada. No pide otra aprobación y no propone trades."""
    return CONOCIMIENTO.resumen()


@app.get("/api/estrategia/documentos")
def documentos_estrategia():
    return {"documentos": CONOCIMIENTO.listar_subidas(), "cambia_reglas_aprobadas": False}


@app.post("/api/estrategia/documentos")
async def subir_documento(archivo: UploadFile = File(...)):
    """Guarda un PDF o un texto. No cambia las reglas aprobadas."""
    contenido = await archivo.read()
    try:
        return CONOCIMIENTO.guardar_subida(archivo.filename or "documento.txt", contenido)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


def main() -> None:
    import uvicorn

    host = os.environ.get("HOST", "127.0.0.1")
    puerto = int(os.environ.get("PORT", "8000"))
    uvicorn.run("app.main:app", host=host, port=puerto, reload=False)


if __name__ == "__main__":
    main()
