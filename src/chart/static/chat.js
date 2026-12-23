/* Chat de explicación. No propone operaciones y no envía órdenes. */

const formulario = document.getElementById("pregunta");
const respuesta = document.getElementById("respuesta");
const telegram = document.getElementById("telegram");

async function estadoTelegram() {
  const datos = await fetch("/api/estado").then((r) => r.json());
  telegram.textContent = (datos.telegram && datos.telegram.mensaje) || "";
}

formulario.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  respuesta.textContent = "Leyendo el gráfico...";
  const cuerpo = {
    pregunta: document.getElementById("texto").value,
    simbolo: document.getElementById("simbolo").value,
  };
  const http = await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(cuerpo),
  });
  const datos = await http.json();
  respuesta.textContent = http.ok ? datos.respuesta : (datos.detail || "No se pudo responder.");
});

estadoTelegram();
