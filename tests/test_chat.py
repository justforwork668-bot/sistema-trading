"""El chat explica y no propone operaciones."""

from fastapi.testclient import TestClient

from app.main import app


def test_chat_explica_por_que_no_hay_trade():
    cliente = TestClient(app)
    respuesta = cliente.post(
        "/api/chat",
        json={"pregunta": "¿Por qué no ves trade en XAUUSD ahora?", "simbolo": "XAUUSD"},
    )
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["propuesta"] is None
    assert datos["ordenes"] is False
    texto = datos["respuesta"].lower()
    assert "no propone" in texto
    assert "null" in texto
    assert "diario" in texto
    assert "1 hora" in texto
    assert "5 minutos" in texto
    assert "fibonacci" in texto


def test_pagina_del_chat():
    cliente = TestClient(app)
    pagina = cliente.get("/chat")
    assert pagina.status_code == 200
    assert "no propone operaciones" in pagina.text.lower()
