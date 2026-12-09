# ruff: noqa: E501
"""Interfaz web de la aplicacion, servida por la propia API en ``/``.

HTML, CSS y JavaScript en un solo modulo, sin build de Node ni
dependencias externas: solo llama a los endpoints de la API con
``fetch``. Permite probar todo lo principal sin saber rutas ni
usar la terminal: ingerir ejemplos, subir ficheros, ver la bandeja,
revisar, exportar, ver el informe mensual y registrar gastos por
mensaje.
"""

from __future__ import annotations

PAGINA_HTML = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Facturas PYME</title>
<style>
  * { box-sizing: border-box; }
  body { font-family: system-ui, sans-serif; margin: 0 auto; max-width: 960px;
    padding: 1rem; color: #1a1a1a; background: #f7f7f5; }
  h1 { font-size: 1.6rem; margin: 0 0 .2rem; }
  h2 { font-size: 1.15rem; margin: 0 0 .6rem; }
  p.sub { color: #555; margin-top: 0; }
  section { background: #fff; border: 1px solid #ddd; border-radius: 8px;
    padding: 1rem; margin: 1rem 0; }
  label { display: block; font-size: .9rem; margin: .4rem 0 .15rem; }
  input, select, button { font: inherit; padding: .45rem .6rem;
    border: 1px solid #bbb; border-radius: 5px; }
  input, select { width: 100%; }
  .fila { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    gap: .6rem; }
  button { background: #1a5fb4; color: #fff; border: none; cursor: pointer;
    margin-top: .6rem; }
  button.secundario { background: #eee; color: #1a1a1a; border: 1px solid #bbb; }
  button:disabled { opacity: .5; cursor: wait; }
  table { width: 100%; border-collapse: collapse; font-size: .9rem; margin-top: .6rem; }
  th, td { border-bottom: 1px solid #e3e3e3; padding: .35rem .4rem; text-align: left; }
  th { background: #f0f0ee; }
  td.num, th.num { text-align: right; }
  .mensaje { margin-top: .6rem; padding: .5rem .7rem; border-radius: 5px;
    background: #e8f3e8; border: 1px solid #9cc79c; white-space: pre-wrap; }
  .mensaje.error { background: #fdecea; border-color: #e0a49e; }
  .mensaje:empty { display: none; }
  .estado { display: inline-block; padding: .1rem .5rem; border-radius: 20px;
    font-size: .8rem; background: #fff3cd; }
  .estado.revisado { background: #d4edda; }
  .estado.exportado { background: #d1ecf1; }
  footer { color: #666; font-size: .85rem; margin: 1.5rem 0; }
  code { background: #eee; padding: .05rem .3rem; border-radius: 3px; }
</style>
</head>
<body>
<h1>Facturas PYME</h1>
<p class="sub">Bandeja de entrada, ingesta, informe mensual y gastos por mensaje.
Todo se guarda en la base de datos de la demo.</p>

<section>
  <h2>1. Ingerir las facturas de ejemplo</h2>
  <p>Ingiere el CSV de ejemplo (10 facturas inventadas). Si ya estaban,
  se detectan como duplicadas y no se repiten.</p>
  <button id="btn-ejemplos">Ingerir las 10 facturas de ejemplo</button>
  <button id="btn-regenerar" class="secundario">Regenerar PDF y Excel de ejemplo</button>
  <div class="mensaje" id="msg-ejemplos"></div>
</section>

<section>
  <h2>2. Subir una factura (PDF, CSV, Excel o TXT)</h2>
  <p>Un CSV o Excel puede traer varias facturas; un PDF o TXT, una sola.</p>
  <input type="file" id="archivo" accept=".pdf,.csv,.xlsx,.xlsm,.txt">
  <button id="btn-subir">Subir e ingerir</button>
  <div class="mensaje" id="msg-subir"></div>
</section>

<section>
  <h2>3. Nueva factura a mano</h2>
  <form id="form-factura">
    <div class="fila">
      <div><label for="f-numero">Número</label>
        <input id="f-numero" required maxlength="60" placeholder="F-2026-011"></div>
      <div><label for="f-proveedor">Proveedor</label>
        <input id="f-proveedor" required maxlength="200" placeholder="Proveedor SA"></div>
      <div><label for="f-fecha">Fecha</label>
        <input id="f-fecha" type="date" required value="2026-01-15"></div>
    </div>
    <div class="fila">
      <div><label for="f-base">Base (€)</label>
        <input id="f-base" type="number" step="0.01" min="0.01" required value="100.00"></div>
      <div><label for="f-iva">Tipo de IVA (%)</label>
        <input id="f-iva" type="number" step="0.01" required value="21"></div>
      <div><label for="f-total">Total (€)</label>
        <input id="f-total" type="number" step="0.01" min="0.01" required value="121.00"></div>
    </div>
    <div><label for="f-concepto">Concepto</label>
      <input id="f-concepto" maxlength="500" placeholder="Suministro eléctrico"></div>
    <button type="submit">Guardar factura</button>
  </form>
  <div class="mensaje" id="msg-factura"></div>
</section>

<section>
  <h2>4. Bandeja de entrada</h2>
  <div class="fila">
    <div><label for="filtro-estado">Estado</label>
      <select id="filtro-estado">
        <option value="">Todas</option>
        <option value="pendiente">Pendiente</option>
        <option value="revisado">Revisado</option>
        <option value="exportado">Exportado</option>
      </select></div>
  </div>
  <button id="btn-actualizar" class="secundario">Actualizar bandeja</button>
  <button id="btn-exportar" class="secundario">Descargar CSV de revisadas</button>
  <p style="font-size:.85rem;color:#555">Descargar el CSV marca las revisadas
  como exportadas.</p>
  <table id="tabla-bandeja">
    <thead><tr><th>Id</th><th>Fecha</th><th>Proveedor</th><th>Número</th>
      <th>Categoría</th><th class="num">Total</th><th>Estado</th><th></th></tr></thead>
    <tbody></tbody>
  </table>
  <div class="mensaje" id="msg-bandeja"></div>
</section>

<section>
  <h2>5. Informe mensual</h2>
  <div class="fila">
    <div><label for="inf-anyo">Año</label>
      <input id="inf-anyo" type="number" value="2026"></div>
    <div><label for="inf-mes">Mes</label>
      <input id="inf-mes" type="number" min="1" max="12" value="1"></div>
  </div>
  <button id="btn-informe">Ver informe</button>
  <div id="informe"></div>
  <div class="mensaje" id="msg-informe"></div>
</section>

<section>
  <h2>6. Gasto por mensaje</h2>
  <p>Escribe un gasto como un mensaje, por ejemplo
  <code>gasto 25,50 comida</code>. Se guarda solo mientras el servidor
  esté arrancado; expórtalo a CSV antes de cerrarlo.</p>
  <div class="fila">
    <div><label for="g-texto">Mensaje</label>
      <input id="g-texto" maxlength="1000" placeholder="gasto 25,50 comida"></div>
    <div><label for="g-remitente">Remitente (opcional)</label>
      <input id="g-remitente" maxlength="200" placeholder="María"></div>
  </div>
  <button id="btn-gasto">Registrar gasto</button>
  <button id="btn-gastos-csv" class="secundario">Descargar gastos en CSV</button>
  <div class="mensaje" id="msg-gasto"></div>
  <table id="tabla-gastos">
    <thead><tr><th>Fecha</th><th>Concepto</th><th>Categoría</th>
      <th class="num">Importe</th><th>Estado</th></tr></thead>
    <tbody></tbody>
  </table>
</section>

<footer>
  Estado del servidor: <span id="salud">comprobando…</span> ·
  Documentación de la API: <a href="/docs">/docs</a>
</footer>

<script>
"use strict";
const $ = (id) => document.getElementById(id);

function mostrar(id, texto, esError) {
  const el = $(id);
  el.textContent = texto || "";
  el.classList.toggle("error", !!esError);
}

async function leerError(respuesta) {
  try {
    const cuerpo = await respuesta.json();
    return cuerpo.detail || JSON.stringify(cuerpo);
  } catch (_) {
    return respuesta.statusText || ("error " + respuesta.status);
  }
}

async function comprobarSalud() {
  try {
    const r = await fetch("/salud");
    $("salud").textContent = r.ok ? "en marcha" : "error " + r.status;
  } catch (e) {
    $("salud").textContent = "sin conexión";
  }
}

async function cargarBandeja() {
  const estado = $("filtro-estado").value;
  const url = estado ? "/facturas?estado=" + estado : "/facturas";
  const r = await fetch(url);
  if (!r.ok) { mostrar("msg-bandeja", await leerError(r), true); return; }
  const facturas = await r.json();
  const cuerpo = $("tabla-bandeja").querySelector("tbody");
  cuerpo.innerHTML = "";
  if (!facturas.length) {
    cuerpo.innerHTML = '<tr><td colspan="8">Sin facturas. Ingiere las de ejemplo.</td></tr>';
    return;
  }
  for (const f of facturas) {
    const fila = document.createElement("tr");
    const boton = f.estado === "pendiente"
      ? '<button class="secundario" data-revisar="' + f.id + '">Revisar</button>' : "";
    fila.innerHTML = "<td>" + f.id + "</td><td>" + f.fecha + "</td><td>"
      + f.proveedor + "</td><td>" + f.numero + "</td><td>" + f.categoria
      + '</td><td class="num">' + f.total + " €</td>"
      + '<td><span class="estado ' + f.estado + '">' + f.estado + "</span></td><td>"
      + boton + "</td>";
    cuerpo.appendChild(fila);
  }
  cuerpo.querySelectorAll("[data-revisar]").forEach((b) => {
    b.addEventListener("click", async () => {
      const r2 = await fetch("/facturas/" + b.dataset.revisar + "/revisar",
        { method: "POST" });
      if (!r2.ok) { mostrar("msg-bandeja", await leerError(r2), true); return; }
      mostrar("msg-bandeja", "Factura " + b.dataset.revisar + " revisada.");
      cargarBandeja();
    });
  });
}

async function cargarGastos() {
  const r = await fetch("/gastos");
  if (!r.ok) return;
  const gastos = await r.json();
  const cuerpo = $("tabla-gastos").querySelector("tbody");
  cuerpo.innerHTML = "";
  for (const g of gastos) {
    const fila = document.createElement("tr");
    fila.innerHTML = "<td>" + g.fecha + "</td><td>" + g.concepto + "</td><td>"
      + g.categoria + '</td><td class="num">' + g.importe + " €</td><td>"
      + g.estado + "</td>";
    cuerpo.appendChild(fila);
  }
}

function resumenIngesta(d) {
  let texto = d.ingeridas + " factura(s) ingestada(s), "
    + d.duplicadas + " duplicada(s).";
  if (d.errores && d.errores.length) texto += "\\nErrores:\\n" + d.errores.join("\\n");
  return texto;
}

$("btn-ejemplos").addEventListener("click", async () => {
  mostrar("msg-ejemplos", "Ingiriendo…");
  const r = await fetch("/ejemplos/ingerir", { method: "POST" });
  if (!r.ok) { mostrar("msg-ejemplos", await leerError(r), true); return; }
  mostrar("msg-ejemplos", resumenIngesta(await r.json()));
  cargarBandeja();
});

$("btn-regenerar").addEventListener("click", async () => {
  mostrar("msg-ejemplos", "Regenerando…");
  const r = await fetch("/ejemplos/regenerar", { method: "POST" });
  if (!r.ok) { mostrar("msg-ejemplos", await leerError(r), true); return; }
  const d = await r.json();
  mostrar("msg-ejemplos", "Ejemplos regenerados: " + d.generados.join(", "));
});

$("btn-subir").addEventListener("click", async () => {
  const fichero = $("archivo").files[0];
  if (!fichero) { mostrar("msg-subir", "Elige primero un fichero.", true); return; }
  const datos = new FormData();
  datos.append("archivo", fichero);
  mostrar("msg-subir", "Subiendo…");
  const r = await fetch("/facturas/archivo", { method: "POST", body: datos });
  if (!r.ok) { mostrar("msg-subir", await leerError(r), true); return; }
  mostrar("msg-subir", resumenIngesta(await r.json()));
  cargarBandeja();
});

$("form-factura").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const cuerpo = {
    numero: $("f-numero").value.trim(),
    proveedor: $("f-proveedor").value.trim(),
    fecha: $("f-fecha").value,
    base: parseFloat($("f-base").value),
    tipo_iva: parseFloat($("f-iva").value),
    total: parseFloat($("f-total").value),
    concepto: $("f-concepto").value.trim(),
  };
  const r = await fetch("/facturas", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify(cuerpo),
  });
  if (!r.ok) { mostrar("msg-factura", await leerError(r), true); return; }
  const f = await r.json();
  mostrar("msg-factura", "Guardada factura " + f.id + " [" + f.categoria + "].");
  cargarBandeja();
});

$("btn-actualizar").addEventListener("click", cargarBandeja);
$("filtro-estado").addEventListener("change", cargarBandeja);
$("btn-exportar").addEventListener("click", () => {
  window.location.href = "/exportar";
  setTimeout(cargarBandeja, 1000);
});

$("btn-informe").addEventListener("click", async () => {
  const anyo = $("inf-anyo").value, mes = $("inf-mes").value;
  const r = await fetch("/informe/" + anyo + "/" + mes);
  if (!r.ok) { mostrar("msg-informe", await leerError(r), true); return; }
  const d = await r.json();
  let html = "<p><strong>" + d.n_facturas + " facturas</strong> · base "
    + d.total_base + " € · IVA soportado " + d.total_iva_soportado
    + " € · total " + d.total + " € · pendientes " + d.pendientes + "</p>";
  html += '<table><thead><tr><th>Categoría</th><th class="num">N.º</th>'
    + '<th class="num">Base</th><th class="num">IVA</th><th class="num">Total</th>'
    + "</tr></thead><tbody>";
  for (const [cat, v] of Object.entries(d.por_categoria)) {
    html += "<tr><td>" + cat + '</td><td class="num">' + v.n
      + '</td><td class="num">' + v.base + '</td><td class="num">' + v.iva
      + '</td><td class="num">' + v.total + "</td></tr>";
  }
  html += "</tbody></table><p>Top proveedores: "
    + (d.top_proveedores.map((p) => p[0] + " (" + p[1] + ")").join(", ") || "—")
    + "</p>";
  $("informe").innerHTML = html;
  mostrar("msg-informe", "");
});

$("btn-gasto").addEventListener("click", async () => {
  const texto = $("g-texto").value.trim();
  if (!texto) { mostrar("msg-gasto", "Escribe el mensaje del gasto.", true); return; }
  const r = await fetch("/gastos", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ texto, remitente: $("g-remitente").value.trim() }),
  });
  if (!r.ok) { mostrar("msg-gasto", await leerError(r), true); return; }
  const g = await r.json();
  mostrar("msg-gasto", "Gasto registrado: " + g.concepto + " "
    + g.importe + " € [" + g.categoria + "].");
  $("g-texto").value = "";
  cargarGastos();
});

$("btn-gastos-csv").addEventListener("click", () => {
  window.location.href = "/gastos/exportar";
});

comprobarSalud();
cargarBandeja();
cargarGastos();
</script>
</body>
</html>
"""
