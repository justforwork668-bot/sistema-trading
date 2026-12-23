/* Gráfico: elegir lista, símbolo y temporalidad. Las velas se actualizan solas. Sin órdenes. */

const estado = document.getElementById("estado");
const analisis = document.getElementById("analisis");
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
  rightPriceScale: { borderColor: "#2c384c", scaleMargins: { top: 0.06, bottom: 0.08 } },
});
const velas = grafico.addCandlestickSeries({
  upColor: "#2f9e6b",
  downColor: "#c45151",
  borderVisible: false,
  wickUpColor: "#2f9e6b",
  wickDownColor: "#c45151",
});
let lineas = [];

function borrarLineas() {
  for (const linea of lineas) {
    velas.removePriceLine(linea);
  }
  lineas = [];
}

function pintarLinea(precio, color, titulo) {
  lineas.push(
    velas.createPriceLine({
      price: precio,
      color: color,
      lineWidth: 1,
      lineStyle: 2,
      axisLabelVisible: titulo.indexOf("rango") === 0 || titulo.indexOf("fibo") === 0 || titulo === "1/3" || titulo === "1/2" || titulo === "0,618" || titulo === "2/3" || titulo === "resistencia" || titulo === "soporte",
      title: titulo,
    })
  );
}

async function pintarAnalisis(simbolo) {
  borrarLineas();
  velas.setMarkers([]);
  const respuesta = await fetch(
    "/api/analisis?simbolo=" + encodeURIComponent(simbolo) + "&temporalidad=" + encodeURIComponent(temporalidad)
  );
  if (!respuesta.ok) {
    analisis.textContent = "No se pudieron leer los niveles.";
    return;
  }
  const datos = await respuesta.json();
  const marcas = [];
  // Solo las marcas recientes, y sin texto en cada una, para que las velas se lean.
  for (const swing of datos.swings.slice(-24)) {
    marcas.push({
      time: utcASegundos(swing.time_utc),
      position: swing.tipo === "maximo" ? "aboveBar" : "belowBar",
      color: swing.tipo === "maximo" ? "#d4a017" : "#6cb6ff",
      shape: swing.tipo === "maximo" ? "arrowDown" : "arrowUp",
    });
  }
  for (const ruptura of datos.rupturas.slice(-8)) {
    marcas.push({
      time: utcASegundos(ruptura.time_utc),
      position: ruptura.tipo === "maximo" ? "aboveBar" : "belowBar",
      color: "#f0f0f0",
      shape: "square",
    });
  }
  for (const pico of datos.picos_volumen.slice(-8)) {
    marcas.push({
      time: utcASegundos(pico.time_utc),
      position: "belowBar",
      color: "#c9a0ff",
      shape: "circle",
    });
  }
  marcas.sort((a, b) => a.time - b.time);
  velas.setMarkers(marcas);
  if (datos.rango && !datos.soporte_resistencia) {
    pintarLinea(datos.rango.maximo, "#d4a017", "rango máx");
    pintarLinea(datos.rango.minimo, "#6cb6ff", "rango mín");
  }
  const ultimo = datos.swings.length ? datos.swings[datos.swings.length - 1].precio : null;
  const cercanos = datos.iguales.filter((par) => {
    if (ultimo == null || datos.atr == null) return false;
    return Math.abs(par.precio - ultimo) <= datos.atr * 8;
  });
  for (const par of cercanos.slice(-4)) {
    pintarLinea(
      par.precio,
      par.tipo === "maximo" ? "#e0b15a" : "#8ec8ff",
      par.tipo === "maximo" ? "máx iguales" : "mín iguales"
    );
  }
  let textoNiveles = "";
  if (datos.soporte_resistencia) {
    const niveles = datos.soporte_resistencia;
    pintarLinea(niveles.resistencia, "#f0d27a", "resistencia");
    pintarLinea(niveles.soporte, "#9fd0ff", "soporte");
    textoNiveles = "Resistencia: máximo más actual. Soporte: mínimo más actual. ";
  }
  let textoFibo = "Fibonacci solo en 1H.";
  if (datos.fibonacci) {
    const fibo = datos.fibonacci;
    pintarLinea(fibo.maximo, "#f0d27a", "fibo máx");
    pintarLinea(fibo.minimo, "#9fd0ff", "fibo mín");
    pintarLinea(fibo.niveles["1/3"], "#d7c4ff", "1/3");
    pintarLinea(fibo.niveles["1/2"], "#d7c4ff", "1/2");
    pintarLinea(fibo.niveles["0.618"], "#d7c4ff", "0,618");
    pintarLinea(fibo.niveles["2/3"], "#d7c4ff", "2/3");
    textoFibo = fibo.sentido === "maximo_a_minimo"
      ? "Fibonacci del máximo al mínimo."
      : "Fibonacci del mínimo al máximo.";
  }
  const atr = datos.atr == null ? "sin ATR todavía" : "ATR " + datos.atr.toFixed(5);
  analisis.textContent =
    atr +
    " · " + datos.swings.length + " swings · " +
    datos.rupturas.length + " rupturas · " +
    datos.iguales.length + " iguales · " +
    datos.picos_volumen.length + " picos de volumen Dukascopy. " +
    textoNiveles + textoFibo + " Esto no es una entrada.";
}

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
    borrarLineas();
    velas.setMarkers([]);
    analisis.textContent = "";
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
  await pintarAnalisis(simbolo);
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
