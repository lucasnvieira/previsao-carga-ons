// Draws the report charts as SVG from window.CARGA (app/data.js), using the CSS color tokens
// so the charts follow the light and dark themes.
const D = window.CARGA;
const SVG_NS = "http://www.w3.org/2000/svg";
// The English page (en/index.html) reuses this file: labels and number format come from <html lang>.
const EN = document.documentElement.lang.startsWith("en");
const LOCALE = EN ? "en-US" : "pt-BR";
const T = EN ? {
  series: "Monthly SIN load, actual, forecast and official projection",
  errors: "Error of the next-year mean by backtest year",
  dist: "Distribution of the 2027 mean load and the official projection",
  months: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
  thousands: (v) => `${v}k`,
  target: "official projection",
  above: (p) => `${p}% above`,
  actual: "actual", nowcast: "estimated from hourly curve", forecast: "forecast", official: "official",
  models: { "Ingênuo sazonal": "Seasonal naive", "Ingênuo com crescimento": "Naive with growth", "SARIMA airline": "SARIMA airline",
    "SARIMAX (melhor AIC)": "SARIMAX (best AIC)", "LightGBM": "LightGBM", "Chronos-Bolt": "Chronos-Bolt", "Chronos-2": "Chronos-2",
    "Média de 4 modelos": "Average of 4 models" },
} : {
  series: "Carga mensal do SIN: realizado, previsão e projeção oficial",
  errors: "Erro da média do ano seguinte por ano do backtest",
  dist: "Distribuição da carga média de 2027 e a projeção oficial",
  months: ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"],
  thousands: (v) => `${v} mil`,
  target: "projeção oficial",
  above: (p) => `${p}% acima`,
  actual: "realizado", nowcast: "estimado pela curva horária", forecast: "previsão", official: "oficial",
  models: null,
};
const MAIN = "Média de 4 modelos";

function svg(tag, attrs = {}, parent) {
  const el = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v);
  if (parent) parent.appendChild(el);
  return el;
}
const num = (v, d = 0) => v.toLocaleString(LOCALE, { minimumFractionDigits: d, maximumFractionDigits: d }).replace("-", "−");
const tip = (el, text) => { svg("title", {}, el).textContent = text; };
const label = (name) => (T.models ? T.models[name] : name);
const monthLabel = (m) => { const [y, mm] = m.split("-"); return `${T.months[+mm - 1]}/${y.slice(2)}`; };

function niceTicks(min, max, count) {
  const step0 = (max - min) / count;
  const mag = 10 ** Math.floor(Math.log10(step0));
  const step = [1, 2, 5, 10].map((m) => m * mag).find((s) => s >= step0);
  const ticks = [];
  for (let v = Math.ceil(min / step) * step; v <= max + 1e-9; v += step) ticks.push(Math.round(v * 1e6) / 1e6);
  return ticks;
}

// 1. Monthly series from 2019, forecast band and the official projection.
function series(container) {
  const W = 720, H = 320, m = { t: 16, r: 16, b: 34, l: 56 };
  const root = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": T.series }, container);
  const hist = D.history.filter((d) => d.m >= "2022-01");
  const months = [...hist.map((d) => d.m), ...D.nowcast.map((d) => d.m), ...D.forecast.map((d) => d.m)];
  const idx = Object.fromEntries(months.map((mm, i) => [mm, i]));
  const vals = [...hist.map((d) => d.v), ...D.forecast.map((d) => d.p10), ...D.forecast.map((d) => d.p90), ...D.official.map((d) => d.v)];
  const ticks = niceTicks(Math.min(...vals), Math.max(...vals), 5);
  const y0 = Math.min(ticks[0], ...vals), y1 = Math.max(ticks[ticks.length - 1], ...vals);
  const x = (mm) => m.l + (W - m.l - m.r) * idx[mm] / (months.length - 1);
  const y = (v) => m.t + (H - m.t - m.b) * (1 - (v - y0) / (y1 - y0));
  for (const t of ticks) {
    svg("line", { x1: m.l, x2: W - m.r, y1: y(t), y2: y(t), class: "grade-linha" }, root);
    svg("text", { x: m.l - 8, y: y(t) + 4, "text-anchor": "end", class: "eixo-texto" }, root).textContent = T.thousands(num(t / 1000));
  }
  for (const mm of months.filter((mm) => mm.endsWith("-01"))) {
    svg("text", { x: x(mm), y: H - m.b + 18, "text-anchor": "middle", class: "eixo-texto" }, root).textContent = mm.slice(0, 4);
  }
  // Band and forecast start from the last observed point so the lines join.
  const lastObs = D.nowcast.length ? D.nowcast[D.nowcast.length - 1] : hist[hist.length - 1];
  const f = [{ m: lastObs.m, p10: lastObs.v, p50: lastObs.v, p90: lastObs.v }, ...D.forecast];
  const band = f.map((d) => `${x(d.m)},${y(d.p90)}`).concat(f.slice().reverse().map((d) => `${x(d.m)},${y(d.p10)}`)).join(" ");
  svg("polygon", { points: band, class: "faixa" }, root);
  const off = D.official.filter((d) => idx[d.m] !== undefined);
  svg("polyline", { points: off.map((d) => `${x(d.m)},${y(d.v)}`).join(" "), class: "serie oficial" }, root);
  const real = [...hist, ...D.nowcast];
  svg("polyline", { points: real.map((d) => `${x(d.m)},${y(d.v)}`).join(" "), class: "serie real" }, root);
  svg("polyline", { points: f.map((d) => `${x(d.m)},${y(d.p50)}`).join(" "), class: "serie previsao" }, root);
  for (const d of hist.slice(-12)) tip(svg("circle", { cx: x(d.m), cy: y(d.v), r: 3, class: "ponto real" }, root), `${monthLabel(d.m)}: ${num(d.v)} MWmed (${T.actual})`);
  for (const d of D.nowcast) tip(svg("circle", { cx: x(d.m), cy: y(d.v), r: 4, class: "ponto nowcast" }, root), `${monthLabel(d.m)}: ${num(d.v)} MWmed (${T.nowcast})`);
  for (const d of D.forecast) {
    const o = D.official.find((r) => r.m === d.m);
    tip(svg("circle", { cx: x(d.m), cy: y(d.p50), r: 3, class: "ponto campinas" }, root),
      `${monthLabel(d.m)}: ${T.forecast} ${num(d.p50)} (${num(d.p10)} a ${num(d.p90)})` + (o ? `, ${T.official} ${num(o.v)}` : ""));
  }
}

// 2. Backtest: error of the next-year mean, one bar per year.
function errors(container) {
  const rows = D.backtestYears;
  const W = 720, H = 240, m = { t: 16, r: 12, b: 34, l: 44 };
  const root = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": T.errors }, container);
  const vals = rows.map((r) => r.err);
  const ticks = niceTicks(Math.min(...vals, 0), Math.max(...vals, 0), 5);
  const y0 = Math.min(ticks[0], ...vals), y1 = Math.max(ticks[ticks.length - 1], ...vals);
  const y = (v) => m.t + (H - m.t - m.b) * (1 - (v - y0) / (y1 - y0));
  const bw = (W - m.l - m.r) / rows.length;
  for (const t of ticks) {
    svg("line", { x1: m.l, x2: W - m.r, y1: y(t), y2: y(t), class: t === 0 ? "linha-zero" : "grade-linha" }, root);
    svg("text", { x: m.l - 8, y: y(t) + 4, "text-anchor": "end", class: "eixo-texto" }, root).textContent = `${num(t)}%`;
  }
  rows.forEach((r, i) => {
    const top = y(Math.max(r.err, 0)), bottom = y(Math.min(r.err, 0));
    const bar = svg("rect", { x: m.l + i * bw + 6, y: top, width: bw - 12, height: Math.max(bottom - top, 0.5), rx: 2, class: r.err >= 0 ? "barra-erro" : "barra-erro negativo" }, root);
    tip(bar, `${r.year}: ${num(r.err, 2)}% (${T.forecast} ${num(r.forecast)}, ${T.actual} ${num(r.actual)} MWmed)`);
    svg("text", { x: m.l + i * bw + bw / 2, y: H - m.b + 18, "text-anchor": "middle", class: "eixo-texto" }, root).textContent = r.year;
  });
}

// 3. Distribution of the 2027 mean (log-normal with the backtest error) and the target line.
function distribution(container) {
  const main = D.models.find((r) => r.model === MAIN);
  const sd = Math.log(1 + main.rmse / 100), mu = Math.log(main.annual);
  const W = 720, H = 240, m = { t: 24, r: 16, b: 34, l: 16 };
  const root = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": T.dist }, container);
  const lo = main.annual * Math.exp(-3.2 * sd), hi = main.annual * Math.exp(3.2 * sd);
  const pdf = (v) => Math.exp(-((Math.log(v) - mu) ** 2) / (2 * sd * sd)) / v;
  const pts = Array.from({ length: 161 }, (_, i) => lo + (hi - lo) * i / 160);
  const top = Math.max(...pts.map(pdf));
  const x = (v) => m.l + (W - m.l - m.r) * (v - lo) / (hi - lo);
  const y = (p) => H - m.b - (H - m.t - m.b) * p / top;
  const above = pts.filter((v) => v >= D.target);
  svg("polygon", { points: [`${x(D.target)},${y(0)}`, ...above.map((v) => `${x(v)},${y(pdf(v))}`), `${x(hi)},${y(0)}`].join(" "), class: "area-acima" }, root);
  svg("polyline", { points: pts.map((v) => `${x(v)},${y(pdf(v))}`).join(" "), class: "curva" }, root);
  svg("line", { x1: m.l, x2: W - m.r, y1: y(0), y2: y(0), class: "linha-zero" }, root);
  for (const t of niceTicks(lo, hi, 6)) svg("text", { x: x(t), y: H - m.b + 18, "text-anchor": "middle", class: "eixo-texto" }, root).textContent = T.thousands(num(t / 1000));
  svg("line", { x1: x(D.target), x2: x(D.target), y1: m.t - 8, y2: y(0), class: "linha-meta" }, root);
  const t = svg("text", { x: x(D.target) + 8, y: m.t + 4, class: "rotulo-meta" }, root);
  t.textContent = `${T.target}: ${num(D.target)} MWmed · ${T.above(main.p)}`;
}

function table(tbody, cols) {
  for (const r of D.models) {
    const tr = document.createElement("tr");
    if (r.model === MAIN) tr.className = "destaque";
    for (const v of cols(r)) {
      const td = document.createElement("td");
      td.textContent = v;
      tr.appendChild(td);
    }
    tbody.appendChild(tr);
  }
}

// ---------- theme and start ----------
document.querySelector("button.tema").addEventListener("click", () => {
  const root = document.documentElement;
  const dark = root.dataset.theme ? root.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
  root.dataset.theme = dark ? "light" : "dark";
  try { localStorage.setItem("theme", root.dataset.theme); } catch (e) {}
});

series(document.getElementById("serie"));
errors(document.getElementById("erros-ano"));
distribution(document.getElementById("distribuicao"));
table(document.getElementById("tabela-backtest"), (r) => [label(r.model), `${num(r.mape, 2)}%`, `${num(r.rmse, 2)}%`, `${num(r.bias, 2)}%`]);
table(document.getElementById("tabela-previsao"), (r) => [label(r.model), num(r.annual), `${r.p}%`, `${r.p_cons}%`]);
