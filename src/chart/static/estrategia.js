/* Muestra la estrategia ya aprobada. No pide otra aprobación y no propone operaciones. */

const estado = document.getElementById("estado-estrategia");
const ficha = document.getElementById("ficha");
const formulario = document.getElementById("subida");
const textoSubido = document.getElementById("texto-subido");

function valorVisible(valor) {
  if (valor === null || valor === undefined) return "null — no definido";
  if (typeof valor === "object") return JSON.stringify(valor, null, 2);
  return String(valor);
}

function bloque(titulo, valor) {
  const caja = document.createElement("article");
  const h = document.createElement("h2");
  h.textContent = titulo;
  const pre = document.createElement("pre");
  pre.className = "documento";
  pre.textContent = valorVisible(valor);
  caja.appendChild(h);
  caja.appendChild(pre);
  return caja;
}

async function cargar() {
  const respuesta = await fetch("/api/estrategia");
  if (!respuesta.ok) {
    estado.textContent = "No se pudo leer la versión aprobada.";
    return;
  }
  const datos = await respuesta.json();
  estado.textContent =
    "Versión aprobada " + datos.version_aprobada +
    " · " + datos.aprobada_por +
    " · " + datos.fecha_aprobacion +
    " · estilo day trading. " + datos.aviso;
  ficha.replaceChildren(
    bloque("Fibonacci en day trading", datos.fibonacci),
    bloque("Puntos que siguen en null", datos.nulos),
    bloque("Reglas aprobadas", datos.reglas)
  );
}

formulario.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const archivo = document.getElementById("archivo").files[0];
  if (!archivo) return;
  const cuerpo = new FormData();
  cuerpo.append("archivo", archivo);
  const respuesta = await fetch("/api/estrategia/documentos", { method: "POST", body: cuerpo });
  const datos = await respuesta.json();
  if (!respuesta.ok) {
    textoSubido.textContent = datos.detail || "No se pudo guardar el documento.";
    return;
  }
  textoSubido.textContent = datos.aviso + "\n\n" + (datos.texto || "(el archivo no trajo texto)");
});

cargar();
