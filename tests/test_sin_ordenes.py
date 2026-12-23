"""La Fase 1 no debe exponer envío de órdenes ni botones de compra o venta."""

from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app

RAIZ = Path(__file__).resolve().parents[1]


def test_no_hay_rutas_de_ordenes():
    rutas = [getattr(ruta, "path", "") for ruta in app.routes]
    texto = " ".join(rutas).lower()
    for prohibido in ("order", "orden", "buy", "sell", "comprar", "vender", "broker"):
        assert prohibido not in texto


def test_la_pagina_no_tiene_botones_de_operar():
    html = (RAIZ / "src" / "chart" / "static" / "index.html").read_text(encoding="utf-8").lower()
    js = (RAIZ / "src" / "chart" / "static" / "app.js").read_text(encoding="utf-8").lower()
    estrategia = (RAIZ / "src" / "chart" / "static" / "estrategia.html").read_text(encoding="utf-8").lower()
    estrategia_js = (RAIZ / "src" / "chart" / "static" / "estrategia.js").read_text(encoding="utf-8").lower()
    chat = (RAIZ / "src" / "chart" / "static" / "chat.html").read_text(encoding="utf-8").lower()
    chat_js = (RAIZ / "src" / "chart" / "static" / "chat.js").read_text(encoding="utf-8").lower()
    for prohibido in ("comprar", "vender", "buy", "sell", "enviar orden"):
        assert prohibido not in html
        assert prohibido not in js
        assert prohibido not in estrategia
        assert prohibido not in estrategia_js
        assert prohibido not in chat
        assert prohibido not in chat_js


def test_estado_dice_que_no_hay_ordenes():
    cliente = TestClient(app)
    respuesta = cliente.get("/api/estado")
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["ordenes"] is False
    assert datos["senales"] is False
    assert datos["broker"] is False
    assert datos["fase"] == 5
    assert datos["estrategia"]["estado"] == "aprobada"
    assert datos["estrategia"]["propuestas_de_trade"] is False
    assert datos["plazo_confirmacion_horas"] == 12
