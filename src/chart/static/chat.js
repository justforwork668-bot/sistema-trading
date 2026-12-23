/* Chat de contexto. El SÍ o el NO llega después. No envía órdenes. */

const formulario = document.getElementById("pregunta");
const respuesta = document.getElementById("respuesta");
const telegram = document.getElementById("telegram");
const vigilancia = document.getElementById("vigilancia");
const confirmacion = document.getElementById("confirmacion");
let caducidad = null;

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
  respuesta.textContent = http.ok ? datos.respuesta : (datos.detail || "No se pudo responder.");
  if (http.ok && datos.prioridad) {
    document.getElementById("simbolo").value = datos.simbolo || datos.prioridad;
  }
  confirmacion.hidden = !(http.ok && datos.pide_confirmacion);
  if (caducidad) {
    clearTimeout(caducidad);
    caducidad = null;
  }
  if (http.ok && datos.pide_confirmacion && datos.caduca_en_segundos) {
    caducidad = setTimeout(() => {
      confirmacion.hidden = true;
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

document.getElementById("btn-si").addEventListener("click", async () => {
  document.getElementById("texto").value = "SÍ";
  await preguntar("SÍ");
});

document.getElementById("btn-no").addEventListener("click", async () => {
  document.getElementById("texto").value = "NO";
  await preguntar("NO");
});

estadoChat();
