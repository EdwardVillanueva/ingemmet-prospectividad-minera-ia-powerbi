/* Global State */
const DATA = {
  core: null,
  geo: null,
  grilla: null,
  catastro: null,
  depMap: {},
  minMap: {},
};

const MAPS = {};
const LAYERS = {};
const CHARTS = {};

if (typeof ChartDataLabels !== "undefined") {
  Chart.register(ChartDataLabels);
}

const fmtInt = new Intl.NumberFormat("es-PE", { maximumFractionDigits: 0 });
const fmtDec1 = new Intl.NumberFormat("es-PE", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const fmtDec2 = new Intl.NumberFormat("es-PE", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const fmtUSD = (v) => `$${fmtDec1.format(v)}`;
const fmtPct = (v) => `${fmtDec1.format(v * 100)}%`;

function clsPriority(cls) {
  if (cls === "Greenfield Prioritario") return 5;
  if (cls === "Expansión Brownfield") return 4;
  if (cls === "Oportunidad Secundaria") return 3;
  if (cls === "Zona Consolidada / Competida") return 2;
  if (cls === "Restringida (ANP/ANAP)") return 1;
  return 0;
}

function clsColor(cls) {
  switch (cls) {
    case "Greenfield Prioritario": return "#059669";
    case "Expansión Brownfield":
    case "Oportunidad Secundaria": return "#D97706";
    case "Zona Consolidada / Competida": return "#1E40AF";
    case "Restringida (ANP/ANAP)": return "#DC2626";
    default: return "#CBD5E1";
  }
}

function clsBadgeClass(cls) {
  if (cls === "Greenfield Prioritario") return "b-gf";
  if (cls === "Oportunidad Secundaria" || cls === "Expansión Brownfield") return "b-op";
  if (cls === "Zona Consolidada / Competida") return "b-con";
  if (cls === "Restringida (ANP/ANAP)") return "b-anp";
  return "b-no";
}

function populateSelect(id, options, defaultLabel = "Todas") {
  const sel = document.getElementById(id);
  sel.innerHTML = "";
  const optAll = document.createElement("option");
  optAll.value = "__ALL__";
  optAll.textContent = defaultLabel;
  sel.appendChild(optAll);
  for (const item of options) {
    const o = document.createElement("option");
    if (typeof item === "string") {
      o.value = item;
      o.textContent = item;
    } else {
      o.value = item.value;
      o.textContent = item.label;
    }
    sel.appendChild(o);
  }
}

function addTileLayer(map) {
  L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}", {
    attribution: "&copy; Esri &mdash; Esri, DeLorme, NAVTEQ",
    maxZoom: 16,
  }).addTo(map);
  L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Reference/MapServer/tile/{z}/{y}/{x}", {
    maxZoom: 16,
    pane: "overlayPane",
  }).addTo(map);
}

function ensureMap(pageId, elemId) {
  if (MAPS[pageId]) return MAPS[pageId];
  const map = L.map(elemId, {
    preferCanvas: true,
    zoomControl: true,
    attributionControl: true,
  }).setView([-12.5, -74.5], 6);
  addTileLayer(map);
  LAYERS[pageId] = L.layerGroup().addTo(map);
  MAPS[pageId] = map;
  return map;
}

function destroyChart(key) {
  if (CHARTS[key]) {
    CHARTS[key].destroy();
    delete CHARTS[key];
  }
}

/* ---------------- PAGE 01: RESUMEN EJECUTIVO ---------------- */
function renderPage01() {
  const cat = document.getElementById("p1-cat").value;
  const min = document.getElementById("p1-min").value;
  const dep = document.getElementById("p1-dep").value;
  const cls = document.getElementById("p1-cls").value;

  const allowedMins = new Set(
    DATA.core.minerales
      .filter((m) => (cat === "__ALL__" || m.Categoria === cat) && (min === "__ALL__" || m.Mineral_ID === min))
      .map((m) => m.Mineral_ID)
  );

  const rows = DATA.core.prospectividad.filter((r) => {
    if (!allowedMins.has(r.m)) return false;
    const d = DATA.core.distritos[r.u];
    if (!d) return false;
    if (dep !== "__ALL__" && d.dep !== dep) return false;
    if (cls !== "__ALL__" && r.cls !== cls) return false;
    return true;
  });

  let sumP90 = 0;
  let sumLib = 0;
  let maxFav = 0;
  const gfSet = new Set();
  const byDist = {};

  for (const r of rows) {
    sumP90 += r.p90;
    sumLib += r.lib;
    if (r.pmax > maxFav) maxFav = r.pmax;
    if (r.cls === "Greenfield Prioritario") gfSet.add(r.u);

    const prev = byDist[r.u];
    if (!prev) {
      byDist[r.u] = {
        u: r.u,
        p90: r.p90,
        lib: r.lib,
        ioi: r.ioi,
        pmax: r.pmax,
        cls: r.cls,
        bestM: r.m,
      };
    } else {
      prev.p90 += r.p90;
      prev.lib += r.lib;
      if (r.pmax > prev.pmax) prev.pmax = r.pmax;
      if (clsPriority(r.cls) > clsPriority(prev.cls) || (clsPriority(r.cls) === clsPriority(prev.cls) && r.ioi > prev.ioi)) {
        prev.cls = r.cls;
        prev.bestM = r.m;
      }
      if (r.ioi > prev.ioi) prev.ioi = r.ioi;
    }
  }

  const pctLib = sumP90 > 0 ? sumLib / sumP90 : 0;
  document.getElementById("p1-k1").textContent = `${fmtDec1.format(sumP90)} km²`;
  document.getElementById("p1-k2").textContent = `${fmtDec1.format(sumLib)} km²`;
  document.getElementById("p1-k3").textContent = fmtPct(pctLib);
  document.getElementById("p1-k4").textContent = fmtInt.format(gfSet.size);
  document.getElementById("p1-k5").textContent = fmtPct(maxFav);

  // Map 01
  const map = ensureMap("01", "map-01");
  const layer = LAYERS["01"];
  layer.clearLayers();

  const gjLayer = L.geoJSON(DATA.geo, {
    filter: (feat) => {
      const u = feat.properties.UBIGEO;
      if (dep !== "__ALL__" && feat.properties.Departamento !== dep) return false;
      if (cls !== "__ALL__" || min !== "__ALL__" || cat !== "__ALL__") {
        return Boolean(byDist[u]);
      }
      return true;
    },
    style: (feat) => {
      const agg = byDist[feat.properties.UBIGEO];
      const fill = agg ? clsColor(agg.cls) : "#CBD5E1";
      return {
        color: "#475569",
        weight: 0.6,
        fillColor: fill,
        fillOpacity: agg && agg.p90 > 0 ? 0.72 : 0.25,
      };
    },
    onEachFeature: (feat, lyr) => {
      const p = feat.properties;
      const agg = byDist[p.UBIGEO];
      const info = agg
        ? `<br><b>Clasificación:</b> ${agg.cls}<br><b>Área &gt;= P90:</b> ${fmtDec1.format(agg.p90)} km²<br><b>Libre P90:</b> ${fmtDec1.format(agg.lib)} km²<br><b>IOI Máx:</b> ${fmtDec1.format(agg.ioi)}`
        : "<br>Sin cobertura P90 en el filtro";
      lyr.bindPopup(`<b>${p.Distrito}</b> (${p.Provincia}, ${p.Departamento})${info}`);
    },
  }).addTo(layer);

  if (gjLayer.getLayers().length > 0) {
    try {
      map.fitBounds(gjLayer.getBounds(), { padding: [14, 14], animate: false });
    } catch {}
  }

  // Top 12 IOI Bar Chart
  const topIoi = [...rows]
    .filter((r) => r.p90 > 0)
    .sort((a, b) => b.ioi - a.ioi || b.lib - a.lib)
    .slice(0, 12);

  destroyChart("p1_ioi");
  CHARTS["p1_ioi"] = new Chart(document.getElementById("chart-p1-ioi"), {
    type: "bar",
    data: {
      labels: topIoi.map((r) => {
        const d = DATA.core.distritos[r.u];
        const mn = DATA.minMap[r.m]?.Nombre_Corto || r.m;
        return `${d.dist} (${d.dep}) · ${mn}`;
      }),
      datasets: [
        {
          label: "IOI (0–100)",
          data: topIoi.map((r) => r.ioi),
          backgroundColor: "#059669",
          borderRadius: 4,
        },
      ],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        datalabels: {
          anchor: "end",
          align: "end",
          color: "#0F172A",
          font: { size: 10, weight: "700" },
          formatter: (v) => v.toFixed(1),
        },
      },
      layout: { padding: { right: 34 } },
      scales: {
        x: { min: 0, max: 108, grid: { color: "#F1F5F9" }, ticks: { font: { size: 10 } } },
        y: { grid: { display: false }, ticks: { font: { size: 10 } } },
      },
    },
  });

  // Stacked Gap Bar Chart from Fact_Oportunidad_Territorial (>= P90)
  const opMap = {};
  for (const r of DATA.core.oportunidad) {
    if (r.um !== "Muy Alta (>=0.90)") continue;
    if (!allowedMins.has(r.m)) continue;
    if (dep !== "__ALL__" && r.dep !== dep) continue;
    if (!opMap[r.m]) opMap[r.m] = { lib: 0, con: 0, anp: 0, tot: 0 };
    opMap[r.m].lib += r.lib;
    opMap[r.m].con += r.con + r.canp;
    opMap[r.m].anp += r.anp;
    opMap[r.m].tot += r.tot;
  }
  const gapList = Object.entries(opMap)
    .map(([m, v]) => ({ m, name: DATA.minMap[m]?.Nombre_Corto || m, ...v }))
    .sort((a, b) => b.tot - a.tot);

  destroyChart("p1_gap");
  CHARTS["p1_gap"] = new Chart(document.getElementById("chart-p1-gap"), {
    type: "bar",
    data: {
      labels: gapList.map((g) => g.name),
      datasets: [
        { label: "Libre (km²)", data: gapList.map((g) => Number(g.lib.toFixed(1))), backgroundColor: "#059669" },
        { label: "Concesionado (km²)", data: gapList.map((g) => Number(g.con.toFixed(1))), backgroundColor: "#1E40AF" },
        { label: "ANP s/Concesión (km²)", data: gapList.map((g) => Number(g.anp.toFixed(1))), backgroundColor: "#D97706" },
      ],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: "bottom", labels: { boxWidth: 10, font: { size: 10 } } },
        datalabels: { display: false },
      },
      scales: {
        x: { stacked: true, grid: { color: "#F1F5F9" }, ticks: { font: { size: 9.5 } } },
        y: { stacked: true, grid: { display: false }, ticks: { autoSkip: false, font: { size: 9 } } },
      },
    },
  });
}

/* ---------------- PAGE 02: RADAR GREENFIELD ---------------- */
function renderPage02() {
  const mac = document.getElementById("p2-mac").value;
  const dep = document.getElementById("p2-dep").value;
  const min = document.getElementById("p2-min").value;
  const cls = document.getElementById("p2-cls").value;
  const q = document.getElementById("p2-search").value.trim().toLowerCase();
  const sortMode = document.getElementById("p2-sort").value;

  const rows = DATA.core.prospectividad.filter((r) => {
    if (min !== "__ALL__" && r.m !== min) return false;
    if (cls !== "__ALL__" && r.cls !== cls) return false;
    const d = DATA.core.distritos[r.u];
    if (!d) return false;
    const depObj = DATA.depMap[d.dep];
    if (mac !== "__ALL__" && depObj?.Macroregion !== mac) return false;
    if (dep !== "__ALL__" && d.dep !== dep) return false;
    return true;
  });

  let sumP90 = 0;
  let sumLib = 0;
  let sumIoi = 0;
  let cntIoi = 0;
  const gfSet = new Set();
  const byDist = {};

  for (const r of rows) {
    sumP90 += r.p90;
    sumLib += r.lib;
    if (r.p90 > 0) {
      sumIoi += r.ioi;
      cntIoi += 1;
    }
    if (r.cls === "Greenfield Prioritario") gfSet.add(r.u);

    if (!byDist[r.u]) {
      byDist[r.u] = { u: r.u, lib: r.lib, p90: r.p90, ioi: r.ioi, cls: r.cls };
    } else {
      byDist[r.u].lib += r.lib;
      byDist[r.u].p90 += r.p90;
      if (r.ioi > byDist[r.u].ioi) byDist[r.u].ioi = r.ioi;
      if (clsPriority(r.cls) > clsPriority(byDist[r.u].cls)) byDist[r.u].cls = r.cls;
    }
  }

  document.getElementById("p2-k1").textContent = `${fmtDec1.format(sumLib)} km²`;
  document.getElementById("p2-k2").textContent = fmtPct(sumP90 > 0 ? sumLib / sumP90 : 0);
  document.getElementById("p2-k3").textContent = fmtInt.format(gfSet.size);
  document.getElementById("p2-k4").textContent = cntIoi > 0 ? fmtDec1.format(sumIoi / cntIoi) : "0.0";

  // Map 02
  const map = ensureMap("02", "map-02");
  const layer = LAYERS["02"];
  layer.clearLayers();

  const gjLayer = L.geoJSON(DATA.geo, {
    filter: (feat) => {
      const agg = byDist[feat.properties.UBIGEO];
      return agg && agg.lib > 0;
    },
    style: (feat) => {
      const agg = byDist[feat.properties.UBIGEO];
      return {
        color: "#065F46",
        weight: 0.8,
        fillColor: agg.cls === "Greenfield Prioritario" ? "#059669" : "#D97706",
        fillOpacity: Math.min(0.85, 0.25 + agg.lib / 120),
      };
    },
    onEachFeature: (feat, lyr) => {
      const p = feat.properties;
      const agg = byDist[p.UBIGEO];
      lyr.bindPopup(`<b>${p.Distrito}</b> (${p.Departamento})<br><b>Área Libre &gt;= P90:</b> ${fmtDec2.format(agg.lib)} km²<br><b>Clasificación:</b> ${agg.cls}<br><b>IOI Máx:</b> ${fmtDec1.format(agg.ioi)}`);
    },
  }).addTo(layer);

  if (gjLayer.getLayers().length > 0) {
    try {
      map.fitBounds(gjLayer.getBounds(), { padding: [14, 14], animate: false });
    } catch {}
  }

  // Top 12 Free Area Bar Chart
  const distSorted = Object.values(byDist)
    .filter((d) => d.lib > 0)
    .sort((a, b) => b.lib - a.lib)
    .slice(0, 12);

  destroyChart("p2_lib");
  CHARTS["p2_lib"] = new Chart(document.getElementById("chart-p2-lib"), {
    type: "bar",
    data: {
      labels: distSorted.map((x) => {
        const d = DATA.core.distritos[x.u];
        return `${d.dist} (${d.dep})`;
      }),
      datasets: [
        {
          label: "Área Libre P90 (km²)",
          data: distSorted.map((x) => Number(x.lib.toFixed(1))),
          backgroundColor: "#059669",
          borderRadius: 4,
        },
      ],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        datalabels: {
          anchor: "end",
          align: "end",
          color: "#0F172A",
          font: { size: 10, weight: "700" },
          formatter: (v) => `${fmtDec1.format(v)}`,
        },
      },
      layout: { padding: { right: 44 } },
      scales: {
        x: { grid: { color: "#F1F5F9" }, ticks: { font: { size: 10 } } },
        y: { grid: { display: false }, ticks: { font: { size: 10 } } },
      },
    },
  });

  // Table P2
  const tbody = document.querySelector("#tbl-p2 tbody");
  let tableRows = rows.filter((r) => r.p90 > 0);
  if (q) {
    tableRows = tableRows.filter((r) => {
      const d = DATA.core.distritos[r.u];
      const mn = DATA.minMap[r.m]?.Nombre_Mineral || r.m;
      return d.full.toLowerCase().includes(q) || mn.toLowerCase().includes(q);
    });
  }
  tableRows.sort((a, b) => (sortMode === "lib" ? b.lib - a.lib : b.ioi - a.ioi || b.lib - a.lib));

  tbody.innerHTML = tableRows
    .slice(0, 150)
    .map((r) => {
      const d = DATA.core.distritos[r.u];
      const mn = DATA.minMap[r.m]?.Nombre_Corto || r.m;
      return `<tr>
        <td><b>${d.dist}</b> <span style="color:#64748B">(${d.dep})</span></td>
        <td>${mn}</td>
        <td><span class="badge ${clsBadgeClass(r.cls)}">${r.cls}</span></td>
        <td class="num"><b>${fmtDec2.format(r.lib)}</b></td>
        <td class="num">${fmtPct(r.pl)}</td>
        <td class="num">${fmtPct(r.pmax)}</td>
        <td class="num"><b>${fmtDec1.format(r.ioi)}</b></td>
      </tr>`;
    })
    .join("");
}

/* ---------------- PAGE 03: MINERALES CRÍTICOS ---------------- */
function renderPage03() {
  const dep = document.getElementById("p3-dep").value;
  const est = document.getElementById("p3-est").value;
  const conv = document.getElementById("p3-conv").value;
  const gf = document.getElementById("p3-gf").value;

  const G = DATA.grilla;
  const depI = dep === "__ALL__" ? -1 : G.deps.indexOf(dep);
  const estI = est === "__ALL__" ? -1 : G.ests.indexOf(est);
  const convI = conv === "__ALL__" ? -1 : G.convs.indexOf(conv);
  const gfFilter = gf === "__ALL__" ? -1 : gf === "Sí" ? 1 : 0;

  const filtered = [];
  let gfCount = 0;
  let hotspotCount = 0;

  for (const r of G.rows) {
    if (depI !== -1 && r[2] !== depI) continue;
    if (estI !== -1 && r[8] !== estI) continue;
    if (convI !== -1 && r[10] !== convI) continue;
    if (gfFilter !== -1 && r[9] !== gfFilter) continue;
    filtered.push(r);
    if (r[9] === 1) gfCount++;
    if (r[5] >= 3) hotspotCount++;
  }

  const offDiagCorr = DATA.core.correlacion.filter((c) => c.a < c.b);
  const maxCorr = offDiagCorr.reduce((mx, c) => (c.r > mx ? c.r : mx), 0);

  document.getElementById("p3-k1").textContent = fmtInt.format(filtered.length);
  document.getElementById("p3-k2").textContent = fmtInt.format(gfCount);
  document.getElementById("p3-k3").textContent = fmtInt.format(hotspotCount);
  document.getElementById("p3-k4").textContent = maxCorr.toFixed(3);

  // Map 03 (Canvas renderer for fast 13,882 points)
  const map = ensureMap("03", "map-03");
  const layer = LAYERS["03"];
  layer.clearLayers();
  const canvasRenderer = L.canvas({ padding: 0.5 });

  // Draw background cells first, then anomalies on top
  const bgCells = [];
  const fgCells = [];
  for (const r of filtered) {
    if (r[5] === 0 && r[9] === 0) bgCells.push(r);
    else fgCells.push(r);
  }

  const pts = [];
  for (const r of bgCells) {
    pts.push([r[0], r[1]]);
    L.circleMarker([r[0], r[1]], {
      renderer: canvasRenderer,
      radius: 2.2,
      color: "#94A3B8",
      weight: 0,
      fillColor: "#94A3B8",
      fillOpacity: 0.35,
    }).addTo(layer);
  }
  for (const r of fgCells) {
    pts.push([r[0], r[1]]);
    const col = r[5] >= 3 ? "#D97706" : r[5] === 2 ? "#1E40AF" : "#059669";
    const rad = r[5] >= 3 ? 6 : r[5] === 2 ? 4.2 : 3.2;
    const cm = L.circleMarker([r[0], r[1]], {
      renderer: canvasRenderer,
      radius: rad,
      color: "#FFFFFF",
      weight: 0.5,
      fillColor: col,
      fillOpacity: 0.88,
    });
    cm.bindPopup(
      `<b>${r[3]}</b> (${G.deps[r[2]]})<br><b>Convergencia:</b> ${G.convs[r[10]]}<br><b>Estado:</b> ${G.ests[r[8]]}<br><b>Minerales P90:</b> ${r[5]} · <b>Dominante:</b> ${G.mins[r[7]]}<br><b>Greenfield:</b> ${r[9] === 1 ? "Sí" : "No"}`
    );
    cm.addTo(layer);
  }

  if (pts.length > 0) {
    try {
      map.fitBounds(L.latLngBounds(pts), { padding: [14, 14], animate: false });
    } catch {}
  }

  // Render 8x8 Heatmap (only once if empty)
  const hmWrap = document.getElementById("heatmap-03");
  if (!hmWrap.dataset.built) {
    const mins = ["Au_IRD", "Co", "Ni", "TREO", "U", "As", "VMS", "IOCG"];
    const short = { Au_IRD: "Au", Co: "Co", Ni: "Ni", TREO: "TREO", U: "U", As: "As", VMS: "VMS", IOCG: "IOCG" };
    const mat = {};
    for (const c of DATA.core.correlacion) {
      mat[`${c.a}|${c.b}`] = c;
    }

    let html = `<table class="hm-table"><thead><tr><th>Mineral</th>`;
    for (const b of mins) html += `<th>${short[b]}</th>`;
    html += `</tr></thead><tbody>`;
    for (const a of mins) {
      html += `<tr><th>${short[a]}</th>`;
      for (const b of mins) {
        const cell = mat[`${a}|${b}`];
        const val = cell ? cell.r : 0;
        const isDiag = a === b;
        const alpha = isDiag ? 0.12 : Math.max(0.06, Math.min(0.92, Math.abs(val) * 1.45));
        const bg = isDiag
          ? "#E2E8F0"
          : val >= 0
          ? `rgba(30, 64, 175, ${alpha.toFixed(2)})`
          : `rgba(217, 119, 6, ${alpha.toFixed(2)})`;
        const fg = !isDiag && alpha > 0.45 ? "#FFFFFF" : "#0F172A";
        const tip = cell ? `${cell.an} ↔ ${cell.bn} | r=${val.toFixed(3)} | P85 coinc: ${cell.c85}` : "";
        html += `<td style="background:${bg};color:${fg}" title="${tip}">${val.toFixed(2)}</td>`;
      }
      html += `</tr>`;
    }
    html += `</tbody></table>`;
    hmWrap.innerHTML = html;

    const topPairs = [...offDiagCorr].sort((x, y) => y.r - x.r).slice(0, 4);
    document.getElementById("p3-top-pairs").innerHTML =
      `<strong>Top sinergias:</strong> ` +
      topPairs.map((p) => `<span>${short[p.a]} ↔ ${short[p.b]}: <b>r=${p.r.toFixed(3)}</b> (${p.c85} cel. P85)</span>`).join("");

    hmWrap.dataset.built = "1";
  }
}

/* ---------------- PAGE 04: CATASTRO Y COMPETENCIA ---------------- */
function renderPage04() {
  const min = document.getElementById("p4-min").value;
  const dep = document.getElementById("p4-dep").value;
  const est = document.getElementById("p4-est").value;
  const sust = document.getElementById("p4-sust").value;
  const tipo = document.getElementById("p4-tipo").value;
  const q = document.getElementById("p4-search").value.trim().toLowerCase();

  const C = DATA.catastro;
  const minI = min === "__ALL__" ? -1 : C.mins.indexOf(min);
  const depI = dep === "__ALL__" ? -1 : C.deps.indexOf(dep);
  const estI = est === "__ALL__" ? -1 : C.ests.indexOf(est);
  const sustI = sust === "__ALL__" ? -1 : C.susts.indexOf(sust);
  const tipoI = tipo === "__ALL__" ? -1 : C.tipos.indexOf(tipo);
  const entPubI = C.tipos.indexOf("Entidad Pública / Infraestructura");

  const filtered = [];
  const codSet = new Set();
  const corpSet = new Set();
  let sumHa = 0;
  const byTit = {};
  const byEst = {};

  for (const r of C.rows) {
    if (minI !== -1 && r[8] !== minI) continue;
    if (depI !== -1 && r[7] !== depI) continue;
    if (estI !== -1 && r[4] !== estI) continue;
    if (sustI !== -1 && r[5] !== sustI) continue;
    if (tipoI !== -1 && r[3] !== tipoI) continue;

    filtered.push(r);
    codSet.add(r[0]);
    sumHa += r[9];
    if (r[3] !== entPubI) corpSet.add(r[2]);

    // Top titulares excludes Entidad Pública unless explicitly selected
    if (tipoI === entPubI || r[3] !== entPubI) {
      byTit[r[2]] = (byTit[r[2]] || 0) + r[9];
    }

    const estKey = `${C.ests[r[4]]} · ${C.susts[r[5]]}`;
    byEst[estKey] = (byEst[estKey] || 0) + 1;
  }

  document.getElementById("p4-k1").textContent = fmtInt.format(codSet.size);
  document.getElementById("p4-k2").textContent = fmtInt.format(sumHa);
  document.getElementById("p4-k3").textContent = fmtInt.format(tipoI === entPubI ? new Set(filtered.map((r) => r[2])).size : corpSet.size);
  document.getElementById("p4-k4").textContent = `${fmtDec1.format(sumHa / 100)} km²`;

  // Top 12 Titulares Chart
  const topTit = Object.entries(byTit)
    .map(([ti, ha]) => ({ name: C.tits[Number(ti)], ha }))
    .sort((a, b) => b.ha - a.ha)
    .slice(0, 12);

  destroyChart("p4_tit");
  CHARTS["p4_tit"] = new Chart(document.getElementById("chart-p4-tit"), {
    type: "bar",
    data: {
      labels: topTit.map((t) => (t.name.length > 30 ? t.name.slice(0, 28) + "…" : t.name)),
      datasets: [
        {
          label: "Ha en >= P90",
          data: topTit.map((t) => Math.round(t.ha)),
          backgroundColor: "#1E40AF",
          borderRadius: 4,
        },
      ],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        datalabels: {
          anchor: "end",
          align: "end",
          color: "#0F172A",
          font: { size: 9.5, weight: "700" },
          formatter: (v) => fmtInt.format(v),
        },
      },
      layout: { padding: { right: 56 } },
      scales: {
        x: { grid: { color: "#F1F5F9" }, ticks: { font: { size: 9.5 } } },
        y: { grid: { display: false }, ticks: { font: { size: 9.5 } } },
      },
    },
  });

  // Breakdown by Estado + Sustancia
  const estList = Object.entries(byEst)
    .map(([k, v]) => ({ k, v }))
    .sort((a, b) => b.v - a.v)
    .slice(0, 8);

  destroyChart("p4_est");
  CHARTS["p4_est"] = new Chart(document.getElementById("chart-p4-est"), {
    type: "bar",
    data: {
      labels: estList.map((e) => e.k),
      datasets: [
        {
          label: "Registros",
          data: estList.map((e) => e.v),
          backgroundColor: ["#059669", "#1E40AF", "#D97706", "#64748B", "#0EA5E9", "#8B5CF6", "#F59E0B", "#10B981"],
          borderRadius: 4,
        },
      ],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        datalabels: {
          anchor: "end",
          align: "end",
          color: "#0F172A",
          font: { size: 9.5, weight: "700" },
          formatter: (v) => fmtInt.format(v),
        },
      },
      layout: { padding: { right: 48 } },
      scales: {
        x: { grid: { color: "#F1F5F9" }, ticks: { font: { size: 9.5 } } },
        y: { grid: { display: false }, ticks: { font: { size: 9.5 } } },
      },
    },
  });

  // Table P4 (Top 200 matching)
  let tRows = filtered;
  if (q) {
    tRows = filtered.filter(
      (r) =>
        r[0].toLowerCase().includes(q) ||
        r[1].toLowerCase().includes(q) ||
        C.tits[r[2]].toLowerCase().includes(q)
    );
  }
  const sorted = [...tRows].sort((a, b) => b[9] - a[9] || b[10] - a[10]);
  const show = sorted.slice(0, 200);
  document.getElementById("p4-table-info").textContent = `Mostrando ${fmtInt.format(show.length)} de ${fmtInt.format(tRows.length)} registros`;

  document.querySelector("#tbl-p4 tbody").innerHTML = show
    .map((r) => {
      const mName = DATA.minMap[C.mins[r[8]]]?.Nombre_Corto || C.mins[r[8]];
      return `<tr>
        <td>${r[0]}</td>
        <td><b>${r[1]}</b></td>
        <td>${C.tits[r[2]]}</td>
        <td>${C.tipos[r[3]]}</td>
        <td>${C.ests[r[4]]}</td>
        <td>${C.susts[r[5]]}</td>
        <td>${C.deps[r[7]]}</td>
        <td>${mName}</td>
        <td class="num"><b>${fmtDec1.format(r[9])}</b></td>
        <td class="num">${fmtPct(r[10])}</td>
      </tr>`;
    })
    .join("");
}

/* ---------------- PAGE 05: CARTERA MINEM 2026 ---------------- */
function renderPage05() {
  const dep = document.getElementById("p5-dep").value;
  const et = document.getElementById("p5-et").value;
  const p90 = document.getElementById("p5-p90").value;
  const tr = document.getElementById("p5-tr").value;
  const q = document.getElementById("p5-search").value.trim().toLowerCase();

  const rows = DATA.core.proyectos.filter((r) => {
    if (dep !== "__ALL__" && r.dep !== dep) return false;
    if (et !== "__ALL__" && r.et !== et) return false;
    if (p90 !== "__ALL__" && r.p90 !== p90) return false;
    if (tr !== "__ALL__" && r.tr !== tr) return false;
    return true;
  });

  const nTotal = rows.length;
  const nP90 = rows.filter((r) => r.p90 === "Sí").length;
  const sumInv = rows.reduce((s, r) => s + r.inv, 0);
  const sumExp = rows.reduce((s, r) => s + r.exp, 0);

  document.getElementById("p5-k1").textContent = fmtInt.format(nTotal);
  document.getElementById("p5-k2").textContent = fmtInt.format(nP90);
  document.getElementById("p5-k3").textContent = fmtPct(nTotal > 0 ? nP90 / nTotal : 0);
  document.getElementById("p5-k4").textContent = fmtUSD(sumInv);
  document.getElementById("p5-k5").textContent = fmtUSD(sumExp);

  // Map 05
  const map = ensureMap("05", "map-05");
  const layer = LAYERS["05"];
  layer.clearLayers();
  const pts = [];
  for (const r of rows) {
    if (!r.lat || !r.lon) continue;
    pts.push([r.lat, r.lon]);
    const isP90 = r.p90 === "Sí";
    const rad = Math.max(6, Math.min(18, 6 + Math.sqrt(r.inv + r.exp) * 0.25));
    const m = L.circleMarker([r.lat, r.lon], {
      radius: rad,
      color: "#FFFFFF",
      weight: 1.5,
      fillColor: isP90 ? "#059669" : "#64748B",
      fillOpacity: 0.88,
    });
    m.bindPopup(
      `<b>${r.un}</b> (${r.dep})<br><b>Etapa:</b> ${r.et} (${r.est})<br><b>Metales:</b> ${r.met}<br><b>Modelo IA Dominante:</b> ${r.mn} (${fmtPct(r.sc)})<br><b>En P90:</b> ${r.p90}<br><b>Inversión 25–26:</b> ${fmtUSD(r.inv)} M · <b>Expl.:</b> ${fmtUSD(r.exp)} M`
    );
    m.addTo(layer);
  }
  if (pts.length > 0) {
    try {
      map.fitBounds(L.latLngBounds(pts), { padding: [20, 20], animate: false });
    } catch {}
  }

  // Table 05
  let tRows = rows;
  if (q) {
    tRows = rows.filter(
      (r) =>
        r.un.toLowerCase().includes(q) ||
        r.met.toLowerCase().includes(q) ||
        r.dep.toLowerCase().includes(q) ||
        r.mn.toLowerCase().includes(q)
    );
  }
  tRows = [...tRows].sort((a, b) => b.sc - a.sc || b.inv - a.inv);

  document.querySelector("#tbl-p5 tbody").innerHTML = tRows
    .map((r) => {
      const badge = r.p90 === "Sí" ? `<span class="badge b-gf">Sí</span>` : `<span class="badge b-no">No</span>`;
      return `<tr>
        <td><b>${r.un}</b></td>
        <td>${r.et}</td>
        <td>${r.dep}</td>
        <td>${r.met}</td>
        <td>${r.mn}</td>
        <td class="num"><b>${fmtPct(r.sc)}</b></td>
        <td>${badge}</td>
        <td class="num">${fmtUSD(r.inv)}</td>
        <td class="num">${fmtUSD(r.exp)}</td>
      </tr>`;
    })
    .join("");
}

/* ---------------- NAVIGATION & BOOTSTRAP ---------------- */
const RENDERERS = {
  "01": renderPage01,
  "02": renderPage02,
  "03": renderPage03,
  "04": renderPage04,
  "05": renderPage05,
};

function switchPage(pageId, updateHash = true) {
  if (!RENDERERS[pageId]) pageId = "01";
  document.querySelectorAll(".tab-btn").forEach((b) => b.classList.toggle("active", b.dataset.page === pageId));
  document.querySelectorAll(".page").forEach((s) => s.classList.toggle("active", s.id === `page-${pageId}`));
  if (updateHash && window.location.hash !== `#${pageId}`) {
    history.replaceState(null, "", `#${pageId}`);
  }
  RENDERERS[pageId]();
  if (MAPS[pageId]) {
    setTimeout(() => MAPS[pageId].invalidateSize(), 60);
  }
}

function initFilters() {
  const C = DATA.core;
  const cats = [...new Set(C.minerales.map((m) => m.Categoria))];
  const minOpts = C.minerales.map((m) => ({ value: m.Mineral_ID, label: m.Nombre_Mineral }));
  const deps = [...new Set(C.departamentos.map((d) => d.Departamento))].sort((a, b) => a.localeCompare(b, "es"));
  const clss = [
    "Greenfield Prioritario",
    "Expansión Brownfield",
    "Oportunidad Secundaria",
    "Zona Consolidada / Competida",
    "Restringida (ANP/ANAP)",
    "Sin Anomalía P90",
  ];
  const macs = [...new Set(C.departamentos.map((d) => d.Macroregion))].sort();

  // P1
  populateSelect("p1-cat", cats);
  populateSelect("p1-min", minOpts);
  populateSelect("p1-dep", deps);
  populateSelect("p1-cls", clss);
  ["p1-cat", "p1-min", "p1-dep", "p1-cls"].forEach((id) =>
    document.getElementById(id).addEventListener("change", renderPage01)
  );

  // P2
  populateSelect("p2-mac", macs);
  populateSelect("p2-dep", deps);
  populateSelect("p2-min", minOpts);
  populateSelect("p2-cls", clss);
  ["p2-mac", "p2-dep", "p2-min", "p2-cls", "p2-sort"].forEach((id) =>
    document.getElementById(id).addEventListener("change", renderPage02)
  );
  document.getElementById("p2-search").addEventListener("input", renderPage02);

  // P3
  populateSelect("p3-dep", DATA.grilla.deps);
  populateSelect("p3-est", DATA.grilla.ests);
  populateSelect("p3-conv", DATA.grilla.convs);
  populateSelect("p3-gf", ["Sí", "No"]);
  ["p3-dep", "p3-est", "p3-conv", "p3-gf"].forEach((id) =>
    document.getElementById(id).addEventListener("change", renderPage03)
  );

  // P4
  populateSelect("p4-min", minOpts.filter((m) => DATA.catastro.mins.includes(m.value)));
  populateSelect("p4-dep", DATA.catastro.deps);
  populateSelect("p4-est", DATA.catastro.ests);
  populateSelect("p4-sust", DATA.catastro.susts);
  populateSelect("p4-tipo", DATA.catastro.tipos);
  ["p4-min", "p4-dep", "p4-est", "p4-sust", "p4-tipo"].forEach((id) =>
    document.getElementById(id).addEventListener("change", renderPage04)
  );
  document.getElementById("p4-search").addEventListener("input", renderPage04);

  // P5
  populateSelect("p5-dep", [...new Set(C.proyectos.map((r) => r.dep))].sort((a, b) => a.localeCompare(b, "es")));
  populateSelect("p5-et", [...new Set(C.proyectos.map((r) => r.et))].sort());
  populateSelect("p5-p90", ["Sí", "No"]);
  populateSelect("p5-tr", [...new Set(C.proyectos.map((r) => r.tr))].sort());
  ["p5-dep", "p5-et", "p5-p90", "p5-tr"].forEach((id) =>
    document.getElementById(id).addEventListener("change", renderPage05)
  );
  document.getElementById("p5-search").addEventListener("input", renderPage05);

  // Reset buttons
  document.querySelectorAll(".reset-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const p = btn.dataset.reset;
      const sec = document.getElementById(`page-${p}`);
      sec.querySelectorAll("select").forEach((s) => {
        if (s.id === "p2-sort") s.value = "ioi";
        else s.value = "__ALL__";
      });
      sec.querySelectorAll("input[type=text]").forEach((i) => (i.value = ""));
      RENDERERS[p]();
    });
  });

  // Tabs
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => switchPage(btn.dataset.page, true));
  });
  window.addEventListener("hashchange", () => {
    const h = window.location.hash.replace("#", "");
    if (RENDERERS[h]) switchPage(h, false);
  });
}

async function bootstrap() {
  try {
    const [coreResp, geoResp, grillaResp, catResp] = await Promise.all([
      fetch("data/core.json"),
      fetch("data/distritos.geojson"),
      fetch("data/grilla.json"),
      fetch("data/catastro.json"),
    ]);
    DATA.core = await coreResp.json();
    DATA.geo = await geoResp.json();
    DATA.grilla = await grillaResp.json();
    DATA.catastro = await catResp.json();

    for (const d of DATA.core.departamentos) DATA.depMap[d.Departamento] = d;
    for (const m of DATA.core.minerales) DATA.minMap[m.Mineral_ID] = m;

    initFilters();
    const initial = window.location.hash.replace("#", "");
    switchPage(RENDERERS[initial] ? initial : "01", false);
    document.getElementById("loadingOverlay").classList.add("hidden");
  } catch (err) {
    console.error(err);
    document.getElementById("loadingText").textContent = "Error cargando datos: " + err.message;
  }
}

bootstrap();
