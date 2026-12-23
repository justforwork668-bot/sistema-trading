"""El chat da el contexto primero y solo después pregunta SÍ o NO."""

from fastapi.testclient import TestClient

from app.main import CHARLA, app


def _cliente():
    CHARLA.pendiente = None
    return TestClient(app)


def test_chat_explica_por_que_no_hay_trade():
    cliente = _cliente()
    respuesta = cliente.post(
        "/api/chat",
        json={"pregunta": "¿Por qué no ves trade en XAUUSD ahora?", "simbolo": "XAUUSD"},
    )
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["propuesta"] is None
    assert datos["ordenes"] is False
    assert datos["pide_confirmacion"] is False
    assert datos["pide_lotaje"] is True
    texto = datos["respuesta"]
    bajo = texto.lower()
    assert "null" in bajo
    assert "diario" in bajo
    assert "1 hora" in bajo
    assert "5 minutos" in bajo
    assert "fibonacci" in bajo
    assert "no operar" in bajo
    assert texto.index("Contexto de XAUUSD") < texto.index("dime el lotaje")
    assert texto.index("Qué se puede decidir") < texto.index("dime el lotaje")
    assert "responde SÍ o NO" not in texto
    assert "4069" not in texto
    assert "12 horas" in bajo
    assert datos["plazo_horas"] == 12
    assert datos["caduca_en_segundos"] == 12 * 3600


def test_prioridad_desde_el_chat():
    cliente = _cliente()
    respuesta = cliente.post("/api/chat", json={"pregunta": "prioridad EURUSD"})
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["prioridad"] == "EURUSD"
    assert datos["pide_confirmacion"] is False
    assert "prioridad cambiada a eurusd" in datos["respuesta"].lower()
    estado = cliente.get("/api/vigilancia").json()
    assert estado["prioridad"] == "EURUSD"
    assert estado["simbolos"] >= 1
    cliente.post("/api/chat", json={"pregunta": "prioridad XAUUSD"})


def test_lista_vigilada():
    cliente = _cliente()
    respuesta = cliente.post("/api/chat", json={"pregunta": "qué estás vigilando de la lista"})
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["pide_confirmacion"] is False
    texto = datos["respuesta"].lower()
    assert "símbolos de la lista" in texto or "simbolos de la lista" in texto
    assert "prioridad" in texto


def test_si_sin_contexto_no_confirma():
    cliente = _cliente()
    respuesta = cliente.post("/api/chat", json={"pregunta": "SÍ"})
    datos = respuesta.json()
    assert datos["pide_confirmacion"] is False
    assert datos["ordenes"] is False
    assert "todavía no hay un contexto pendiente" in datos["respuesta"].lower()


def test_si_despues_del_contexto_no_envia_orden():
    cliente = _cliente()
    primera = cliente.post(
        "/api/chat",
        json={"pregunta": "Analiza XAUUSD y EURUSD", "simbolo": "XAUUSD"},
    ).json()
    assert primera["pide_confirmacion"] is False
    assert primera["pide_lotaje"] is True
    lotaje = cliente.post("/api/chat", json={"pregunta": "0,10"}).json()
    assert lotaje["pide_confirmacion"] is True
    assert lotaje["lotaje"] == 0.10
    assert "XAUUSD" in primera["simbolos"]
    assert "EURUSD" in primera["simbolos"]
    assert "Contexto de XAUUSD" in primera["respuesta"]
    assert "Contexto de EURUSD" in primera["respuesta"]
    segunda = cliente.post("/api/chat", json={"pregunta": "SÍ"}).json()
    assert segunda["pide_confirmacion"] is False
    assert segunda["ordenes"] is False
    assert segunda["propuesta"] is None
    assert segunda["decision"] == "si"
    assert "no se envió ninguna orden" in segunda["respuesta"].lower()


def test_no_despues_del_contexto():
    cliente = _cliente()
    cliente.post("/api/chat", json={"pregunta": "Analiza XAUUSD"})
    cliente.post("/api/chat", json={"pregunta": "0.10"})
    datos = cliente.post("/api/chat", json={"pregunta": "NO"}).json()
    assert datos["decision"] == "no"
    assert datos["ordenes"] is False
    assert "quedó anotado el no" in datos["respuesta"].lower()


def test_si_antes_del_lotaje_no_confirma():
    cliente = _cliente()
    cliente.post("/api/chat", json={"pregunta": "Analiza XAUUSD"})
    datos = cliente.post("/api/chat", json={"pregunta": "SÍ"}).json()
    assert datos["pide_lotaje"] is True
    assert datos["pide_confirmacion"] is False
    assert datos["decision"] is None
    assert "dime el lotaje" in datos["respuesta"].lower()
    assert CHARLA.pendiente["fase"] == "lotaje"


def test_lotaje_invalido_no_sigue():
    cliente = _cliente()
    cliente.post("/api/chat", json={"pregunta": "Analiza XAUUSD"})
    datos = cliente.post("/api/chat", json={"pregunta": "mucho"}).json()
    assert datos["pide_lotaje"] is True
    assert datos["pide_confirmacion"] is False
    assert CHARLA.pendiente["lotaje"] is None


def test_si_tardio_no_cuenta():
    cliente = _cliente()
    cliente.post("/api/chat", json={"pregunta": "Analiza XAUUSD"})
    CHARLA.pendiente["caduca"] = "2020-01-01T00:00:00Z"
    datos = cliente.post("/api/chat", json={"pregunta": "SÍ"}).json()
    assert datos["decision"] == "caducada"
    assert datos["pide_confirmacion"] is False
    assert datos["ordenes"] is False
    assert "caducó" in datos["respuesta"].lower()
    assert CHARLA.pendiente is None


def test_pagina_del_chat():
    cliente = TestClient(app)
    pagina = cliente.get("/chat")
    assert pagina.status_code == 200
    texto = pagina.text.lower()
    assert "no propone operaciones" in texto
    assert "sí o el no aparece después del lotaje" in texto
    assert 'id="lotaje"' in pagina.text
    assert "12 horas" in texto
    assert 'id="btn-si"' in pagina.text
    assert 'id="btn-no"' in pagina.text
