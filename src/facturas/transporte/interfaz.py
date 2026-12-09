# ruff: noqa: E501
"""Interfaz web de la aplicacion, servida por la propia API en ``/``.

HTML, CSS y JavaScript en un solo modulo, sin build de Node ni
dependencias externas: solo llama a los endpoints de la API con
``fetch``. Permite probar todo lo principal sin saber rutas ni
usar la terminal: ingerir ejemplos, subir ficheros, ver la bandeja,
revisar, exportar, ver el informe mensual y registrar gastos por
mensaje.

Identidad visual (propia de este proyecto, distinta de los demas):
gestoria / libro de cuentas. Papel, tinta y sello.
"""

from __future__ import annotations

PAGINA_HTML = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Libro de facturas — Gestoría</title>
<style>
  /* Identidad: gestoría / libro de cuentas.
     Papel #f4f1e8, tinta #1e2a38, sello rojo #b3261e,
     verde contable #1f6b4a, líneas de cuaderno #d8d2c4.
     Titulares en Palatino (documento), cifras en monoespaciada
     tabular (columnas de libro mayor), cuerpo en sans del sistema.
     Los estados son sellos de tampón: mayúsculas, borde y
     espaciado de letras. Nada de barra lateral: membrete arriba,
     flujo en pasos y la bandeja como libro mayor. */
  * { box-sizing: border-box; }
  body { font-family: system-ui, -apple-system, sans-serif; margin: 0;
    color: #1e2a38; background: #e9e4d6; }
  .hoja { max-width: 1080px; margin: 0 auto; padding: 0 1rem 2rem;
    background: #f4f1e8; min-height: 100vh;
    border-left: 1px solid #d8d2c4; border-right: 1px solid #d8d2c4; }

  /* Membrete de gestoría */
  header.membrete { display: flex; flex-wrap: wrap; gap: 1rem;
    align-items: flex-start; justify-content: space-between;
    padding: 1.4rem 0 1rem; border-bottom: 3px double #1e2a38; }
  header.membrete h1 { font-family: "Iowan Old Style", Palatino,
    "Palatino Linotype", serif; font-size: 2rem; line-height: 1.1;
    margin: 0; font-weight: 600; }
  header.membrete .oficio { font-family: "Iowan Old Style", Palatino,
    "Palatino Linotype", serif; font-style: italic; color: #4a5568;
    margin: .3rem 0 0; }
  .sello { font-family: ui-monospace, "SF Mono", Menlo, monospace;
    color: #b3261e; border: 2px solid #b3261e; border-radius: 4px;
    padding: .25rem .6rem; letter-spacing: .18em; text-transform: uppercase;
    font-size: .8rem; font-weight: 700; transform: rotate(2deg);
    display: inline-block; margin-top: .4rem; }
  .sello small { display: block; letter-spacing: .08em; font-weight: 400;
    font-size: .68rem; margin-top: .15rem; text-transform: none; }
  nav.pasos { margin: 1rem 0 0; padding: 0; }
  nav.pasos ol { list-style: none; margin: 0; padding: 0; display: flex;
    flex-wrap: wrap; gap: .5rem; }
  nav.pasos li { flex: 1 1 200px; }
  nav.pasos a { display: block; text-decoration: none; color: #1e2a38;
    background: #fffdf6; border: 1px solid #d8d2c4; border-top: 3px solid #1e2a38;
    padding: .6rem .7rem; font-size: .92rem; }
  nav.pasos a:hover, nav.pasos a:focus-visible { border-top-color: #b3261e; }
  nav.pasos .num { font-family: ui-monospace, "SF Mono", Menlo, monospace;
    font-weight: 700; color: #b3261e; margin-right: .35rem; }
  :focus-visible { outline: 3px solid #b3261e; outline-offset: 2px; }

  /* Cifras del mes: el libro mayor en cuatro columnas */
  section.resumen { margin-top: 1.2rem; }
  section.resumen h2, section h2 { font-family: "Iowan Old Style", Palatino,
    "Palatino Linotype", serif; font-size: 1.3rem; margin: 0 0 .6rem; }
  .cifras { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    gap: .6rem; }
  .cifra { background: #fffdf6; border: 1px solid #d8d2c4; padding: .7rem .8rem; }
  .cifra .etiqueta { font-size: .82rem; color: #4a5568; }
  .cifra .valor { font-family: ui-monospace, "SF Mono", Menlo, monospace;
    font-size: 1.35rem; font-weight: 700; font-variant-numeric: tabular-nums;
    margin-top: .2rem; }
  .cifra.destacada { border-top: 3px solid #1f6b4a; }
  .cifra.destacada .valor { color: #1f6b4a; }
  .resumen .nota { font-size: .85rem; color: #4a5568; margin: .5rem 0 0; }

  /* Secciones y tarjetas */
  section { margin-top: 1.4rem; }
  .ayuda { color: #4a5568; margin: 0 0 .7rem; max-width: 70ch; }
  .tarjetas { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
    gap: .8rem; }
  .tarjeta { background: #fffdf6; border: 1px solid #d8d2c4; padding: 1rem; }
  .tarjeta h3 { font-family: "Iowan Old Style", Palatino,
    "Palatino Linotype", serif; font-size: 1.1rem; margin: 0 0 .4rem; }
  .tarjeta p { margin: 0 0 .6rem; color: #4a5568; font-size: .93rem; }
  label { display: block; font-size: .9rem; margin: .5rem 0 .15rem; }
  input, select, button { font: inherit; padding: .5rem .6rem;
    border: 1px solid #9a938a; border-radius: 3px; background: #fffdf6; color: #1e2a38; }
  input, select { width: 100%; }
  input[type="file"] { padding: .4rem; }
  .fila { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    gap: .6rem; }
  button { background: #1e2a38; color: #fffdf6; border: none; cursor: pointer;
    margin-top: .6rem; font-weight: 600; }
  button:hover { background: #31445a; }
  button.secundario { background: #fffdf6; color: #1e2a38;
    border: 1px solid #1e2a38; }
  button.secundario:hover { background: #ece7d9; }
  button:disabled { opacity: .5; cursor: wait; }
  details { background: #fffdf6; border: 1px solid #d8d2c4; padding: .8rem 1rem; }
  details summary { cursor: pointer; font-weight: 600; font-size: 1.05rem; }

  /* La bandeja: tabla-libro mayor */
  .bandeja-contenedor { overflow-x: auto; background: #fffdf6;
    border: 1px solid #d8d2c4; }
  table { width: 100%; border-collapse: collapse; font-size: .92rem; }
  th, td { border-bottom: 1px solid #e3ddcc; padding: .5rem .6rem; text-align: left; }
  th { background: #ece7d9; font-size: .82rem; letter-spacing: .03em; }
  td.num, th.num { text-align: right; font-family: ui-monospace, "SF Mono", Menlo, monospace;
    font-variant-numeric: tabular-nums; }
  td.proveedor { font-weight: 600; }
  tbody tr:hover { background: #f7f2e4; }
  .estado { display: inline-block; padding: .12rem .55rem; border-radius: 3px;
    font-size: .78rem; font-weight: 700; letter-spacing: .1em; text-transform: uppercase;
    border: 1.5px solid currentColor; background: transparent; }
  .estado.pendiente { color: #8a5a00; }
  .estado.revisado { color: #1f6b4a; }
  .estado.exportado { color: #1e2a38; }
  .vacio td { text-align: center; color: #4a5568; padding: 1.2rem; }
  .acciones-bandeja { display: flex; flex-wrap: wrap; gap: .5rem; align-items: end; }
  .acciones-bandeja .campo { flex: 1 1 200px; }
  .acciones-bandeja button { margin-top: 0; }

  .mensaje { margin-top: .7rem; padding: .55rem .75rem; border-radius: 3px;
    background: #e6efe7; border: 1px solid #1f6b4a; white-space: pre-wrap; }
  .mensaje.error { background: #fdecea; border-color: #b3261e; color: #7a1a14; }
  .mensaje:empty { display: none; }
  .mensaje.aviso { background: #fdf3d7; border-color: #8a5a00; }

  .dos-columnas { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
    gap: .8rem; align-items: start; }
  .dos-columnas .tarjeta { height: 100%; }
  footer { color: #4a5568; font-size: .85rem; margin-top: 1.6rem;
    border-top: 1px solid #d8d2c4; padding-top: .8rem; }
  code { background: #ece7d9; padding: .05rem .3rem; border-radius: 3px; }
  @media (max-width: 640px) {
    header.membrete h1 { font-size: 1.6rem; }
    .sello { transform: none; }
  }
  @media (prefers-reduced-motion: reduce) {
    * { transition: none !important; }
  }
</style>
</head>
<body>
<div class="hoja">
<header class="membrete">
  <div>
    <h1>Libro de facturas</h1>
    <p class="oficio">Gestoría · registro de facturas recibidas y gastos</p>
  </div>
  <div>
    <span class="sello">Al día<small>Estado del servidor: <span id="salud">comprobando…</span></small></span>
  </div>
</header>

<nav class="pasos" aria-label="Cómo se trabaja aquí">
  <ol>
    <li><a href="#ingerir"><span class="num">1</span> Ingiere las facturas</a></li>
    <li><a href="#bandeja"><span class="num">2</span> Revisa las pendientes</a></li>
    <li><a href="#informe"><span class="num">3</span> Consulta el informe del mes</a></li>
    <li><a href="#bandeja"><span class="num">4</span> Exporta el CSV para el contable</a></li>
  </ol>
</nav>

<section class="resumen" aria-label="Cifras del mes en curso">
  <h2 id="titulo-mes">Este mes</h2>
  <div class="cifras">
    <div class="cifra"><div class="etiqueta">Facturas registradas</div>
      <div class="valor" id="kpi-facturas">—</div></div>
    <div class="cifra"><div class="etiqueta">Base imponible</div>
      <div class="valor" id="kpi-base">—</div></div>
    <div class="cifra"><div class="etiqueta">IVA soportado</div>
      <div class="valor" id="kpi-iva">—</div></div>
    <div class="cifra destacada"><div class="etiqueta">Total del mes</div>
      <div class="valor" id="kpi-total">—</div></div>
  </div>
  <p class="nota" id="nota-mes">Las cifras se actualizan al ingerir o revisar facturas.</p>
</section>

<section id="ingerir">
  <h2>Ingerir facturas</h2>
  <p class="ayuda">Primero entran las facturas; después se revisan en la bandeja.
  Un CSV o un Excel puede traer varias de una vez; un PDF o un TXT, una sola.</p>
  <div class="tarjetas">
    <div class="tarjeta">
      <h3>Facturas de ejemplo</h3>
      <p>Ingiere el CSV de ejemplo (10 facturas inventadas). Si ya estaban,
      se detectan como duplicadas y no se repiten.</p>
      <button id="btn-ejemplos">Ingerir las 10 facturas de ejemplo</button>
      <button id="btn-regenerar" class="secundario">Regenerar PDF y Excel de ejemplo</button>
      <div class="mensaje" id="msg-ejemplos"></div>
    </div>
    <div class="tarjeta">
      <h3>Subir una factura</h3>
      <p>Sube un fichero PDF, CSV, Excel o TXT desde tu equipo.</p>
      <label for="archivo">Fichero de factura</label>
      <input type="file" id="archivo" accept=".pdf,.csv,.xlsx,.xlsm,.txt">
      <button id="btn-subir">Subir e ingerir</button>
      <div class="mensaje" id="msg-subir"></div>
    </div>
  </div>
</section>

<section id="bandeja">
  <h2>Bandeja de entrada</h2>
  <p class="ayuda">Revisa las facturas pendientes antes de exportar: solo las
  revisadas salen en el CSV para el contable. Descargar el CSV las marca
  como exportadas.</p>
  <div class="acciones-bandeja">
    <div class="campo"><label for="filtro-estado">Mostrar</label>
      <select id="filtro-estado">
        <option value="">Todas las facturas</option>
        <option value="pendiente">Solo pendientes</option>
        <option value="revisado">Solo revisadas</option>
        <option value="exportado">Solo exportadas</option>
      </select></div>
    <button id="btn-actualizar" class="secundario">Actualizar bandeja</button>
    <button id="btn-exportar" class="secundario">Descargar CSV de revisadas</button>
  </div>
  <div class="bandeja-contenedor">
    <table id="tabla-bandeja">
      <thead><tr><th>Id</th><th>Fecha</th><th>Proveedor</th><th>Número</th>
        <th>Categoría</th><th class="num">Total</th><th>Estado</th><th></th></tr></thead>
      <tbody></tbody>
    </table>
  </div>
  <div class="mensaje" id="msg-bandeja"></div>
</section>

<section id="nueva">
  <details>
    <summary>Nueva factura a mano</summary>
    <p class="ayuda">Para una factura que no tienes en fichero: escribe sus datos
    y se clasifica sola según el proveedor o el concepto.</p>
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
  </details>
</section>

<div class="dos-columnas">
<section id="informe">
  <div class="tarjeta">
    <h2>Informe mensual</h2>
    <p class="ayuda">Base, IVA soportado y total del mes, con el desglose por
    categoría y los proveedores principales. Es lo que se pasa al contable.</p>
    <div class="fila">
      <div><label for="inf-anyo">Año</label>
        <input id="inf-anyo" type="number" value="2026"></div>
      <div><label for="inf-mes">Mes</label>
        <input id="inf-mes" type="number" min="1" max="12" value="1"></div>
    </div>
    <button id="btn-informe">Ver informe</button>
    <div id="informe"></div>
    <div class="mensaje" id="msg-informe"></div>
  </div>
</section>

<section id="gastos">
  <div class="tarjeta">
    <h2>Gasto por mensaje</h2>
    <p class="ayuda">Escribe un gasto como un mensaje, por ejemplo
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
  </div>
</section>
</div>

<footer>
  Documentación de la API: <a href="/docs">/docs</a> ·
  Todo se guarda en la base de datos de la demo.
</footer>
</div>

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

const MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio",
  "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];

async function cargarResumenMes() {
  const hoy = new Date();
  const anyo = hoy.getFullYear(), mes = hoy.getMonth() + 1;
  $("titulo-mes").textContent = "Este mes · " + MESES[mes - 1] + " " + anyo;
  try {
    const r = await fetch("/informe/" + anyo + "/" + mes);
    if (!r.ok) return;
    const d = await r.json();
    $("kpi-facturas").textContent = d.n_facturas;
    $("kpi-base").textContent = d.total_base + " €";
    $("kpi-iva").textContent = d.total_iva_soportado + " €";
    $("kpi-total").textContent = d.total + " €";
    $("nota-mes").textContent = d.pendientes + " factura(s) pendiente(s) de revisar este mes.";
  } catch (e) {
    $("nota-mes").textContent = "No se pudo cargar el resumen del mes.";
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
    cuerpo.innerHTML = '<tr class="vacio"><td colspan="8">Sin facturas todavía. '
      + "Ingiere las de ejemplo para empezar.</td></tr>";
    return;
  }
  for (const f of facturas) {
    const fila = document.createElement("tr");
    const boton = f.estado === "pendiente"
      ? '<button class="secundario" data-revisar="' + f.id + '">Revisar</button>' : "";
    fila.innerHTML = "<td>" + f.id + "</td><td>" + f.fecha + '</td><td class="proveedor">'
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
      cargarResumenMes();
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
  cargarResumenMes();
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
  cargarResumenMes();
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
  cargarResumenMes();
});

$("btn-actualizar").addEventListener("click", cargarBandeja);
$("filtro-estado").addEventListener("change", cargarBandeja);
$("btn-exportar").addEventListener("click", () => {
  window.location.href = "/exportar";
  setTimeout(cargarBandeja, 1000);
  setTimeout(cargarResumenMes, 1200);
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
cargarResumenMes();
cargarBandeja();
cargarGastos();
</script>
</body>
</html>
"""
