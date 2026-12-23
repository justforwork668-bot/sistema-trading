/* Gráfico: elegir lista, símbolo y temporalidad. Las velas se actualizan solas. Sin órdenes. */

const estado = document.getElementById("estado");
const selector = document.getElementById("simbolo");
const caja = document.getElementById("grafico");

let grupo = "oro";
let temporalidad = "1H";
let catalogo = { oro: [], divisas: [] };
let vista = "";

const grafico = LightweightCharts.createChart(caja, {
  layout: { background: { color: "#10141c" }, textColor: "#d5deea" },
  grid: { vertLines: { color: "#1e2838" }, horzLines: { color: "#1e2838" } },
  timeScale: { timeVisible: true, secondsVisible: false },
  rightPriceScale: { borderColor: "#2c384c" },
});
const velas = grafico.addCandlestickSeries({
  upColor: "#2f9e6b",
  downColor: "#c45151",
  borderVisible: false,
  wickUpColor: "#2f9e6b",
  wickDownColor: "#c45151",
});

function utcASegundos(texto) {
  return Math.floor(Date.parse(texto) / 1000);
}

function pintarLista() {
  const items = catalogo[grupo] || [];
  const previo = selector.value;
  selector.innerHTML = "";
  if (!items.length) {
    const opcion = document.createElement("option");
    opcion.textContent = "No hay símbolos guardados en esta lista";
    selector.appendChild(opcion);
    return;
  }
  for (const item of items) {
    const opcion = document.createElement("option");
    opcion.value = item.simbolo;
    opcion.textContent = item.nombre + " — " + item.descripcion;
    selector.appendChild(opcion);
  }
  if (previo && items.some((item) => item.simbolo === previo)) {
    selector.value = previo;
  }
}

async function pedirPrioridad(simbolo) {
  if (!simbolo) return;
  await fetch("/api/actualizacion?simbolo=" + encodeURIComponent(simbolo));
}

async function textoActualizacion() {
  try {
    const respuesta = await fetch("/api/actualizacion");
    if (!respuesta.ok) return "";
    const datos = await respuesta.json();
    return datos.mensaje ? " " + datos.mensaje : "";
  } catch (error) {
    return " No se pudo leer el estado de la actualización.";
  }
}

async function cargarVelas() {
  const simbolo = selector.value;
  if (!simbolo) {
    velas.setData([]);
    estado.textContent = "No hay velas para mostrar.";
    return;
  }
  await pedirPrioridad(simbolo);
  const clave = simbolo + "|" + temporalidad;
  const mismaVista = clave === vista;
  if (!mismaVista) {
    estado.textContent = "Leyendo velas guardadas...";
  }
  const respuesta = await fetch(
    "/api/velas?simbolo=" + encodeURIComponent(simbolo) + "&temporalidad=" + encodeURIComponent(temporalidad)
  );
  if (!respuesta.ok) {
    estado.textContent = "No se pudieron leer las velas.";
    velas.setData([]);
    return;
  }
  const datos = await respuesta.json();
  if (!datos.disponible || !datos.velas.length) {
    velas.setData([]);
    estado.textContent = datos.aviso || "No hay velas guardadas para esta temporalidad.";
    return;
  }
  velas.setData(
    datos.velas.map((vela) => ({
      time: utcASegundos(vela.time_utc),
      open: vela.open,
      high: vela.high,
      low: vela.low,
      close: vela.close,
    }))
  );
  if (!mismaVista) {
    grafico.timeScale().fitContent();
  }
  vista = clave;
  const primera = datos.velas[0].time_utc;
  const ultima = datos.velas[datos.velas.length - 1].time_utc;
  const aviso = await textoActualizacion();
  estado.textContent =
    simbolo + " · " + temporalidad + " · " + datos.velas.length +
    " velas bid · de " + primera + " a " + ultima + " UTC." + aviso;
}

document.getElementById("btn-oro").addEventListener("click", () => {
  grupo = "oro";
  document.getElementById("btn-oro").classList.add("activo");
  document.getElementById("btn-divisas").classList.remove("activo");
  pintarLista();
  cargarVelas();
});

document.getElementById("btn-divisas").addEventListener("click", () => {
  grupo = "divisas";
  document.getElementById("btn-divisas").classList.add("activo");
  document.getElementById("btn-oro").classList.remove("activo");
  pintarLista();
  cargarVelas();
});

selector.addEventListener("change", cargarVelas);

for (const boton of document.querySelectorAll("#temporalidades button")) {
  boton.addEventListener("click", () => {
    temporalidad = boton.dataset.tf;
    for (const otro of document.querySelectorAll("#temporalidades button")) {
      otro.classList.toggle("activo", otro === boton);
    }
    cargarVelas();
  });
}

window.addEventListener("resize", () => {
  grafico.applyOptions({ width: caja.clientWidth, height: caja.clientHeight });
});

async function arrancar() {
  const respuesta = await fetch("/api/simbolos");
  catalogo = await respuesta.json();
  pintarLista();
  grafico.applyOptions({ width: caja.clientWidth, height: caja.clientHeight });
  await cargarVelas();
  setInterval(cargarVelas, 5000);
}

arrancar();
