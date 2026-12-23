"""Chat de Telegram. Solo explica. No propone operaciones y no envía órdenes.

El token y el chat permitido se leen del entorno. No se escriben en el código.
Si faltan, el chat de Telegram no arranca. El chat del programa sigue funcionando.
"""

from __future__ import annotations

import json
import os
import threading
import urllib.parse
import urllib.request


class ChatTelegram:
    def __init__(self, responder):
        self.responder = responder
        self._parar = threading.Event()
        self._hilo: threading.Thread | None = None
        self.estado = {
            "activo": False,
            "mensaje": "Telegram no está conectado. Falta el token o el chat permitido.",
        }

    def arrancar(self) -> None:
        token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
        chat = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
        if not token or not chat:
            return
        self._token = token
        self._chat = chat
        self._parar.clear()
        self._hilo = threading.Thread(target=self._bucle, name="telegram", daemon=True)
        self._hilo.start()
        self.estado = {"activo": True, "mensaje": "Telegram está escuchando el chat permitido."}

    def parar(self) -> None:
        self._parar.set()

    def _llamar(self, metodo: str, datos: dict | None = None) -> dict:
        url = f"https://api.telegram.org/bot{self._token}/{metodo}"
        cuerpo = None
        if datos is not None:
            cuerpo = urllib.parse.urlencode(datos).encode("utf-8")
        pedido = urllib.request.Request(url, data=cuerpo)
        with urllib.request.urlopen(pedido, timeout=40) as respuesta:
            return json.loads(respuesta.read().decode("utf-8"))

    def _bucle(self) -> None:
        offset = 0
        while not self._parar.is_set():
            try:
                datos = self._llamar("getUpdates", {"timeout": 25, "offset": offset})
            except Exception:
                self.estado = {
                    "activo": True,
                    "mensaje": "Telegram no respondió. Se vuelve a intentar.",
                }
                self._parar.wait(5)
                continue
            for update in datos.get("result", []):
                offset = int(update["update_id"]) + 1
                mensaje = update.get("message") or {}
                chat = str((mensaje.get("chat") or {}).get("id", ""))
                texto = (mensaje.get("text") or "").strip()
                if not texto or chat != self._chat:
                    continue
                try:
                    respuesta = self.responder(texto)
                except Exception:
                    respuesta = "No se pudo explicar el gráfico ahora. No se envió ninguna orden."
                self._llamar("sendMessage", {"chat_id": self._chat, "text": respuesta[:3500]})
