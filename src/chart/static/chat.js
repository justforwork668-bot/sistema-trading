/* Chat de contexto. El SÍ o el NO llega después. No envía órdenes. */

const formulario = document.getElementById("pregunta");
const respuesta = document.getElementById("respuesta");
const telegram = document.getElementById("telegram");
const vigilancia = document.getElementById("vigilancia");
const confirmacion = document.getElementById("confirmacion");
const capital = document.getElementById("capital");
const lotaje = document.getElementById("lotaje");
let caducidad = null;
let contexto = "";

async function estadoChat() {
  const datos = await fetch("/api/estado").then((r) => r.json());
  telegram.textContent = (datos.telegram && datos.telegram.mensaje) || "";
  const lista = datos.vigilancia || {};
  if (lista.simbolos) {
    vigilancia.textContent =
      `Vigilando ${lista.simbolos} símbolos. Prioridad ${lista.prioridad}.`;
  }
}

async function preguntar(texto) {
  respuesta.textContent = "Leyendo el gráfico...";
  confirmacion.hidden = true;
  capital.hidden = true;
  lotaje.hidden = true;
  const cuerpo = {
    pregunta: texto,
    simbolo: document.getElementById("simbolo").value,
  };
  const http = await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(cuerpo),
  });
  const datos = await http.json();
  if (!http.ok) {
    respuesta.textContent = datos.detail || "No se pudo responder.";
  } else if (datos.pide_capital) {
    contexto = datos.respuesta;
    respuesta.textContent = datos.respuesta;
  } else if (datos.pide_lotaje) {
    if (datos.respuesta.includes("Contexto de ") || !contexto) {
      contexto = datos.respuesta;
    } else {
      contexto = contexto + "\n\n" + datos.respuesta;
    }
    respuesta.textContent = contexto;
  } else if (datos.pide_confirmacion && contexto) {
    respuesta.textContent = contexto + "\n\n" + datos.respuesta;
  } else {
    respuesta.textContent = datos.respuesta;
    contexto = "";
  }
  if (http.ok && datos.prioridad) {
    document.getElementById("simbolo").value = datos.simbolo || datos.prioridad;
  }
  confirmacion.hidden = !(http.ok && datos.pide_confirmacion);
  capital.hidden = !(http.ok && datos.pide_capital);
  lotaje.hidden = !(http.ok && datos.pide_lotaje);
  if (caducidad) {
    clearTimeout(caducidad);
    caducidad = null;
  }
  if (http.ok && (datos.pide_confirmacion || datos.pide_capital || datos.pide_lotaje) && datos.caduca_en_segundos) {
    caducidad = setTimeout(() => {
      confirmacion.hidden = true;
      capital.hidden = true;
      lotaje.hidden = true;
      respuesta.textContent =
        datos.respuesta +
        "\n\nLa pregunta caducó. Pasaron 12 horas sin respuesta. No se envió ninguna orden.";
    }, datos.caduca_en_segundos * 1000);
  }
  await estadoChat();
}

formulario.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  await preguntar(document.getElementById("texto").value);
});

capital.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const valor = document.getElementById("valor-capital").value;
  document.getElementById("texto").value = valor;
  await preguntar(valor);
});

lotaje.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const valor = document.getElementById("valor-lotaje").value;
  document.getElementById("texto").value = valor;
  await preguntar(valor);
});

document.getElementById("btn-si").addEventListener("click", async () => {
  document.getElementById("texto").value = "SÍ";
  await preguntar("SÍ");
});

document.getElementById("btn-no").addEventListener("click", async () => {
  document.getElementById("texto").value = "NO";
  await preguntar("NO");
});

estadoChat();
