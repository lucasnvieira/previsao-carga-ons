// Recorded conversation with an agent: six questions, three bases. Uses the helpers of app.js (svg, num)
// and the data of conversa-dados.js. Nothing is sent anywhere: every answer is already in the file.
// The English page also loads conversa-traducao.js, with the questions and the answers translated.
(function () {
  const root = document.getElementById("conversa");
  const DATA = window.CONVERSA;
  if (!root || !DATA) return;

  const F = DATA.figures;
  const L = EN ? {
    bases: [
      ["A", "ONS files", "The files as ONS publishes them, one row per subsystem. Adding them up is left to the agent."],
      ["B", "Modeled tables", "The tables of this project, with the load of Brazil already added up and a description of each column."],
      ["C", "Ready-made metrics", "The calculation is already defined. The agent picks the metric and the period, without writing SQL."],
    ],
    subsystems: { SE: "Southeast/CW", NE: "Northeast", S: "South", N: "North" },
    question: "Question", answer: "Agent's answer, translated from Portuguese (Claude Code, Sonnet 5.6, 22 Dec 2026)", check: "Check by this report",
    grades: { ok: "Matches the answer key", other: "Used another dataset and said so" }, refused: "Not in this dataset",
    queries: (n) => (n > 1 ? `See the agent's ${n} queries` : "See the agent's query"), query: (i, n) => `Query ${i} of ${n}`,
    incomplete: "This query ends with a dangling SELECT, and the database rejects it. The agent redid it right after.",
    trail: (n, metrics) => `read the list of ${metrics ? "metrics" : "tables"} and ${n ? `ran ${n} ${n > 1 ? "queries" : "query"} on ` : "did not need a query"}`, and: " and ",
    call: { metrics: "metrics", group_by: "by", start: "from", end: "to", order_by: "order", limit: "limit" },
    views: {
      7: { unit: "from January to September", check: "The number changes with the dataset", scale: "mean from January to September, in average MW",
        note: "Both calculations are right. The hourly curve starts from a lower level and grew less in the period, so whoever quotes the number has to name the dataset." },
      1: { unit: "average MW", check: "The whole is larger than its parts", scale: "September 2026, in average MW",
        note: "Across subsystems the calculation is a sum. The mean of the four, TIAGO's first answer, is lower than the Southeast/Central-West alone." },
      13: { unit: "average MW, from the hourly curve", check: "October only exists in the hourly curve", scale: "2026, in average MW",
        note: "Here the dataset changes the answer. With the ONS files, the agent used the hourly curve and said so. With the other two, it said the month had not been published yet." },
      3: { unit: "MW, on 25 Nov at 11:00", check: "The peak is not the peak hour", scale: "November 2026, in MW",
        note: "The highest hour of the month was 11:00 on the 25th. In the November average, the hour with the highest load is 19:00. These are two different questions." },
      5: { unit: "average MW, official projection", check: "The projection fits in the forecast of this report", scale: "2027 mean, in average MW",
        note: "The projection is not in the ONS open files, so the first dataset cannot answer. In the others, it came from the planning PDF. The band covers 8 in 10 scenarios." },
      14: { check: "What this dataset has", note: "None of the three datasets has prices. Saying so is the right answer." },
    },
    growth: { rows: ["Monthly load", "Hourly curve"], label: (n, a, b, p) => `${n}: ${a} in 2025 and ${b} average MW in 2026, up ${p}%` },
    parts: { sum: (v) => `Sum of the four: ${v} average MW`, mean: (v) => `Mean of the four: ${v} average MW`, tiago: "TIAGO's 1st answer" },
    months: { label: (h, p) => `Monthly load published up to September 2026. Hourly curve: ${h} in October. Official projection for October: ${p} average MW.`,
      empty: "no monthly load in Oct and Nov", monthly: "Monthly load", hourly: "Hourly curve", projection: "projection" },
    day: { label: (a, b) => `On 25 Nov the load reached ${a} MW at 11:00. In the November average, the highest value is ${b} MW, at 19:00.`,
      hour: (h) => `${h}:00`, peak: "25 Nov", mean: "month average" },
    forecast: { label: (v, a, b, t) => `Forecast of this report for 2027: ${v} average MW, from ${a} to ${b}. Official projection: ${t} average MW.`, target: "Official projection", main: "Forecast of this report" },
    contents: { monthly: "Monthly load", hourly: "Hourly curve", projection: "Official projection to 2030", price: "Energy price (R$/MWh)",
      where: "at CCEE (short-term market) and ANEEL (tariffs)", missing: "not in the ONS files" },
  } : {
    bases: [
      ["A", "Arquivos do ONS", "Os arquivos como o ONS publica, com uma linha por subsistema. A soma fica por conta do agente."],
      ["B", "Tabelas tratadas", "As tabelas deste projeto, com a carga do Brasil já somada e a descrição de cada coluna."],
      ["C", "Métricas prontas", "A conta já está definida. O agente escolhe a métrica e o período, sem escrever SQL."],
    ],
    subsystems: { SE: "Sudeste/CO", NE: "Nordeste", S: "Sul", N: "Norte" },
    question: "Pergunta", answer: "Resposta do agente (Claude Code, Sonnet 5.6, 22/12/2026)", check: "Conferência deste relatório",
    grades: { ok: "Confere com o gabarito", other: "Usou outra base e avisou" }, refused: "Sem esse dado na base",
    queries: (n) => (n > 1 ? `Ver as ${n} consultas do agente` : "Ver a consulta do agente"), query: (i, n) => `Consulta ${i} de ${n}`,
    incomplete: "Esta consulta termina com um SELECT solto, e o banco a recusa. O agente a refez em seguida.",
    trail: (n, metrics) => `leu a lista de ${metrics ? "métricas" : "tabelas"} e ${n ? `fez ${n} ${n > 1 ? "consultas" : "consulta"} em ` : "não precisou consultar"}`, and: " e ",
    call: { metrics: "métricas", group_by: "por", start: "de", end: "até", order_by: "ordem", limit: "limite" },
    views: {
      7: { unit: "de janeiro a setembro", check: "O número muda com a base", scale: "média de janeiro a setembro, em MWmed",
        note: "As duas contas estão certas. A curva horária parte de um nível menor e cresceu menos no período, então quem cita o número precisa dizer a base." },
      1: { unit: "MWmed", check: "O todo é maior que as partes", scale: "setembro de 2026, em MWmed",
        note: "Entre subsistemas a conta é a soma. A média dos quatro, primeira resposta do TIAGO, dá menos que o Sudeste/Centro-Oeste sozinho." },
      13: { unit: "MWmed, pela curva horária", check: "Outubro só existe na curva horária", scale: "2026, em MWmed",
        note: "Aqui a base muda a resposta. Com os arquivos do ONS, o agente usou a curva horária e avisou. Nas outras duas, disse que o mês ainda não foi publicado." },
      3: { unit: "MW, em 25/11 às 11h", check: "O pico não é o horário de pico", scale: "novembro de 2026, em MW",
        note: "A maior hora do mês foi às 11h do dia 25. Na média de novembro, a hora de maior carga é 19h. São duas perguntas diferentes." },
      5: { unit: "MWmed, projeção oficial", check: "A projeção cabe na previsão deste relatório", scale: "média de 2027, em MWmed",
        note: "A projeção não está nos arquivos abertos do ONS, por isso a primeira base não responde. Nas outras, ela veio do PDF do planejamento. A faixa cobre 8 em cada 10 cenários." },
      14: { check: "O que esta base tem", note: "Nenhuma das três bases tem preço. Dizer isso é a resposta certa." },
    },
    growth: { rows: ["Carga mensal", "Curva horária"], label: (n, a, b, p) => `${n}: ${a} em 2025 e ${b} MWmed em 2026, alta de ${p}%` },
    parts: { sum: (v) => `Soma dos quatro: ${v} MWmed`, mean: (v) => `Média dos quatro: ${v} MWmed`, tiago: "1ª resposta do TIAGO" },
    months: { label: (h, p) => `Carga mensal publicada até setembro de 2026. Curva horária: ${h} em outubro. Projeção oficial para outubro: ${p} MWmed.`,
      empty: "sem carga mensal em out e nov", monthly: "Carga mensal", hourly: "Curva horária", projection: "projeção" },
    day: { label: (a, b) => `Em 25/11 a carga chegou a ${a} MW às 11h. Na média de novembro, o maior valor é ${b} MW, às 19h.`,
      hour: (h) => `${h}h`, peak: "25/11", mean: "média do mês" },
    forecast: { label: (v, a, b, t) => `Previsão deste relatório para 2027: ${v} MWmed, de ${a} a ${b}. Projeção oficial: ${t} MWmed.`, target: "Projeção oficial", main: "Previsão deste relatório" },
    contents: { monthly: "Carga mensal", hourly: "Curva horária", projection: "Projeção oficial até 2030", price: "Preço da energia (R$/MWh)",
      where: "está na CCEE (curto prazo) e na ANEEL (tarifas)", missing: "não está nos arquivos do ONS" },
  };
  const translated = (EN && window.CONVERSA_EN) || {};
  const asked = (q) => (translated[q.id] ? translated[q.id].text : q.text);
  const answered = (q, base) => (translated[q.id] ? translated[q.id][base] : q.answers[base].text);
  const main = D.models.find((m) => m.model === MAIN);
  const range = { p10: 86209, p90: 90991 }; // the low and high scenarios of section 06

  // What each question shows: the headline and the chart of the check (the texts are in L.views).
  const VIEWS = {
    7: { headline: ([v]) => `${num(v, 2)}%`, draw: growth },
    1: { headline: ([v]) => num(v), draw: parts },
    13: { headline: ([v]) => num(v, 1), draw: months },
    3: { headline: ([, , v]) => num(v), draw: day },
    5: { headline: ([v]) => num(v), draw: forecast },
    14: { draw: contents },
  };
  const ICONS = { ok: "M3 8.5l3.2 3L13 4.8", other: "M8 3.5v5.5M8 12v.4" };

  const state = { question: DATA.questions[0].id, base: "B" };
  const el = (tag, cls, text) => {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
  };

  // ---------- text of the answers: paragraphs, lists, one table and bold ----------
  function inline(node, text) {
    text.split(/\*\*(.+?)\*\*/).forEach((part, i) => {
      if (part) node.append(i % 2 ? el("strong", "", part) : part);
    });
    return node;
  }
  function render(text) {
    const box = el("div", "conversa-texto");
    for (const block of text.split(/\n(?=- |\|)|\n\n/).reduce(joinBlocks, [])) {
      if (block[0].startsWith("- ")) {
        const ul = box.appendChild(el("ul"));
        for (const line of block) ul.append(inline(el("li"), line.slice(2)));
      } else if (block[0].startsWith("|")) {
        const wrap = box.appendChild(el("div", "conversa-tabela")), table = wrap.appendChild(el("table"));
        block.filter((line) => !/^\|[-|: ]+\|$/.test(line)).forEach((line, i) => {
          const tr = table.appendChild(el("tr"));
          for (const cell of line.split("|").slice(1, -1)) tr.append(inline(el(i ? "td" : "th"), cell.trim()));
        });
      } else {
        for (const line of block) box.append(inline(el("p"), line));
      }
    }
    return box;
  }
  function joinBlocks(blocks, piece) {
    const kind = (s) => (s.startsWith("- ") ? "list" : s.startsWith("|") ? "table" : "text");
    for (const line of piece.split("\n").filter((s) => s.trim())) {
      const last = blocks[blocks.length - 1];
      if (last && kind(last[0]) === kind(line)) last.push(line);
      else blocks.push([line]);
    }
    return blocks;
  }

  // ---------- charts: drawn at the real width, so the text keeps its size on phones ----------
  const text = (parent, x, y, content, cls = "", anchor = "start") => {
    const t = svg("text", { x, y, class: `conversa-rotulo ${cls}`, "text-anchor": anchor }, parent);
    t.textContent = content;
    return t;
  };
  const canvas = (box, height, label) => {
    const width = box.clientWidth;
    return [svg("svg", { width, height, viewBox: `0 0 ${width} ${height}`, role: "img", "aria-label": label }, box), width];
  };

  function growth(box) {
    const rows = [[L.growth.rows[0], F.growth.monthly, F.growth.pct[0], "azul"], [L.growth.rows[1], F.growth.hourly, F.growth.pct[1], "cinza"]];
    const [g, W] = canvas(box, 134, rows.map(([n, v, p]) => L.growth.label(n, num(v[0]), num(v[1]), num(p, 2))).join(". "));
    const left = 104, right = 62, lo = 79000, hi = 84400;
    const x = (v) => left + 22 + (W - left - right - 44) * (v - lo) / (hi - lo);
    rows.forEach(([name, [a, b], pct, color], i) => {
      const y = 30 + i * 68;
      text(g, 0, y + 4, name, "forte");
      svg("line", { x1: left, x2: W - right, y1: y, y2: y, class: "grade-linha" }, g);
      svg("line", { x1: x(a), x2: x(b), y1: y, y2: y, class: `conversa-haste ${color}` }, g);
      svg("circle", { cx: x(a), cy: y, r: 5, class: `conversa-ponto vazio ${color}` }, g);
      svg("circle", { cx: x(b), cy: y, r: 6, class: `conversa-ponto ${color}` }, g);
      // Close dots: the labels open to the sides instead of meeting in the middle.
      const close = x(b) - x(a) < 60;
      text(g, x(a), y - 13, "2025", "fraco", close ? "end" : "middle");
      text(g, x(b), y - 13, "2026", "fraco", close ? "start" : "middle");
      text(g, x(a), y + 23, num(a), "", close ? "end" : "middle");
      text(g, x(b), y + 23, num(b), "", close ? "start" : "middle");
      text(g, W, y + 5, `+${num(pct, 2)}%`, "valor", "end");
    });
  }

  function parts(box) {
    const list = Object.entries(F.parts), total = Math.round(DATA.questions.find((q) => q.id === 1).answers.B.numbers[0]);
    const mean = total / 4;
    const [g, W] = canvas(box, 146, `${L.parts.sum(num(total))}. ${L.parts.mean(num(mean))}.`);
    const x = (v) => W * v / total;
    text(g, 0, 12, L.parts.sum(num(total)), "forte");
    let from = 0;
    for (const [code, v] of list) {
      const w = x(v) - 2;
      svg("rect", { x: x(from), y: 22, width: w, height: 26, rx: 2, class: "conversa-barra azul" }, g);
      text(g, x(from) + 1, 64, L.subsystems[code].length * 6.6 < w ? L.subsystems[code] : code, "fraco");
      text(g, x(from) + 1, 79, num(v));
      from += v;
    }
    text(g, 0, 109, L.parts.mean(num(mean)), "forte");
    svg("rect", { x: 0, y: 118, width: x(mean), height: 26, rx: 2, class: "conversa-barra cinza" }, g);
    text(g, x(mean) + 8, 136, L.parts.tiago, "fraco");
  }

  function months(box) {
    const { monthly, hourly, projection } = F.months;
    const [g, W] = canvas(box, 200, L.months.label(num(hourly[9]), num(projection)));
    const lo = 71500, hi = 90500, left = 12, right = 14, top = 26, bottom = 24;
    const x = (i) => left + (W - left - right) * i / 10, y = (v) => top + (200 - top - bottom) * (1 - (v - lo) / (hi - lo));
    svg("rect", { x: x(8.5), y: 0, width: W - x(8.5), height: 200 - bottom, class: "conversa-vazio" }, g);
    text(g, x(8.5) - 7, 12, L.months.empty, "fraco", "end");
    svg("line", { x1: 0, x2: W, y1: 200 - bottom, y2: 200 - bottom, class: "linha-zero" }, g);
    T.months.slice(0, 11).forEach((m, i) => { text(g, x(i), 194, W < 320 && i % 2 ? "" : m, "fraco", "middle"); });
    const line = (values, cls) => svg("polyline", { points: values.map((v, i) => (v === null ? null : `${x(i)},${y(v)}`)).filter(Boolean).join(" "), class: `serie ${cls}` }, g);
    line(hourly, "conversa-cinza");
    line(monthly, "escolhida");
    svg("circle", { cx: x(8), cy: y(monthly[8]), r: 4, class: "ponto escolhida" }, g);
    svg("circle", { cx: x(9), cy: y(hourly[9]), r: 5, class: "ponto global" }, g);
    svg("circle", { cx: x(9), cy: y(projection), r: 5, class: "conversa-ponto vazio cinza" }, g);
    text(g, x(1.5), y(monthly[1]) - 9, L.months.monthly, "forte azul", "middle");
    text(g, x(5.5), y(hourly[5]) + 20, L.months.hourly, "forte", "middle");
    text(g, x(9) - 10, y(projection) + 4, `${L.months.projection} ${num(projection)}`, "", "end");
    text(g, x(9) - 12, y(hourly[9]) + 20, num(hourly[9]));
  }

  function day(box) {
    const { peak, mean } = F.day;
    const [g, W] = canvas(box, 200, L.day.label(num(peak[11]), num(mean[19])));
    const lo = 72000, hi = 112000, top = 14, bottom = 24;
    const x = (h) => 8 + (W - 16) * h / 23, y = (v) => top + (200 - top - bottom) * (1 - (v - lo) / (hi - lo));
    svg("line", { x1: 0, x2: W, y1: 200 - bottom, y2: 200 - bottom, class: "linha-zero" }, g);
    for (const h of W < 300 ? [0, 6, 11, 19] : [0, 6, 11, 19, 23]) text(g, x(h), 194, L.day.hour(h), h === 11 || h === 19 ? "" : "fraco", h === 0 ? "start" : h === 23 ? "end" : "middle");
    for (const [values, h, cls] of [[mean, 19, "conversa-cinza"], [peak, 11, "escolhida"]]) {
      svg("line", { x1: x(h), x2: x(h), y1: y(values[h]), y2: 200 - bottom, class: "conversa-guia" }, g);
      svg("polyline", { points: values.map((v, i) => `${x(i)},${y(v)}`).join(" "), class: `serie ${cls}` }, g);
      svg("circle", { cx: x(h), cy: y(values[h]), r: 5, class: `ponto ${cls === "escolhida" ? cls : "global"}` }, g);
    }
    text(g, x(11), y(peak[11]) - 11, `${L.day.peak}: ${num(peak[11])}`, "forte azul", "middle");
    text(g, x(19) - 7, y(mean[17]) + (W < 340 ? 38 : 20), `${L.day.mean}: ${num(mean[19])}`, "forte", "end");
  }

  function forecast(box) {
    const [g, W] = canvas(box, 128, L.forecast.label(num(main.annual), num(range.p10), num(range.p90), num(D.target)));
    const lo = 85600, hi = 91600, x = (v) => W * (v - lo) / (hi - lo), y = 62;
    svg("line", { x1: 0, x2: W, y1: y, y2: y, class: "grade-linha" }, g);
    svg("rect", { x: x(range.p10), y: y - 11, width: x(range.p90) - x(range.p10), height: 22, rx: 3, class: "conversa-faixa" }, g);
    text(g, x(range.p10), y + 30, num(range.p10), "fraco", "middle");
    text(g, x(range.p90), y + 30, num(range.p90), "fraco", "middle");
    svg("line", { x1: x(D.target), x2: x(D.target), y1: y - 26, y2: y + 11, class: "linha-meta" }, g);
    text(g, x(D.target), y - 34, `${L.forecast.target}: ${num(D.target)}`, "forte", "middle");
    svg("line", { x1: x(main.annual), x2: x(main.annual), y1: y, y2: y + 42, class: "conversa-guia" }, g);
    svg("circle", { cx: x(main.annual), cy: y, r: 6, class: "conversa-ponto azul" }, g);
    text(g, x(main.annual), y + 57, `${L.forecast.main}: ${num(main.annual)}`, "forte azul", "middle");
  }

  function contents(box) {
    const list = box.appendChild(el("ul", "conversa-lista"));
    const has = [[L.contents.monthly, true], [L.contents.hourly, true], [L.contents.projection, state.base !== "A"], [L.contents.price, false, L.contents.where]];
    for (const [name, ok, where] of has) {
      const li = list.appendChild(el("li", ok ? "" : "falta"));
      li.append(icon(ok ? ICONS.ok : "M4 4l8 8M12 4l-8 8"), el("strong", "", name), ok ? "" : el("span", "", where || L.contents.missing));
    }
  }

  function icon(d) {
    const i = svg("svg", { viewBox: "0 0 16 16", width: 16, height: 16, "aria-hidden": "true" });
    svg("path", { d, fill: "none", stroke: "currentColor", "stroke-width": 1.8, "stroke-linecap": "round", "stroke-linejoin": "round" }, i);
    return i;
  }

  // ---------- what the agent did ----------
  function trail(answer) {
    const names = new Set();
    for (const q of answer.queries) {
      if (q.sql) for (const [, t] of q.sql.matchAll(/\b(?:ons|gold)\.(\w+)/g)) names.add(t);
      else q.metrics.metrics.forEach((m) => names.add(m));
    }
    const p = el("p", "conversa-trilha");
    p.append(`${num(answer.seconds, 1)} s · ${L.trail(answer.queries.length, state.base === "C")}`);
    [...names].forEach((name, i) => p.append(i ? (i === names.size - 1 ? L.and : ", ") : "", el("code", "", name)));
    return p;
  }
  // One query: a block per line, so a long line wraps under its own indentation. Commands, functions and texts
  // have their own color; tables and columns keep the color of the text. The case is only visual (commands in
  // capitals, functions in small letters): the text keeps the case the agent used.
  const WORDS = new RegExp([
    "(?<text>'[^']*')",
    "\\b(?<command>nulls last|union all|group by|order by|left join|is null|select|from|where|limit|join|using|with|as|and|or|in|null|case|when|then|else|end|distinct|filter|over|desc|all|double)\\b",
    "(?<=::)(?<type>\\w+)",
    "(?<call>\\w+)(?=\\()",
  ].join("|"), "gi");
  const row = (pre, indent) => {
    const line = pre.appendChild(el("span", "sql-linha"));
    line.style.setProperty("--recuo", indent);
    return line;
  };
  function sql(text) {
    const pre = el("pre");
    for (const source of text.split("\n")) {
      const code = source.trimStart(), line = row(pre, source.length - code.length);
      let from = 0;
      for (const m of code.matchAll(WORDS)) {
        line.append(code.slice(from, m.index), el("span", m.groups.text ? "sql-texto" : m.groups.call ? "sql-funcao" : "sql-comando", m[0]));
        from = m.index + m[0].length;
      }
      line.append(code.slice(from));
    }
    return pre;
  }
  function metricCall(call) {
    const pre = el("pre");
    for (const [k, v] of Object.entries(call)) row(pre, 0).append(el("span", "sql-nome", L.call[k] || k), ` ${Array.isArray(v) ? v.join(", ") : v}`);
    return pre;
  }

  // ---------- page ----------
  const bases = root.querySelector(".segmentado"), questions = root.querySelector(".conversa-perguntas"), about = root.querySelector(".conversa-base p"), talk = root.querySelector(".conversa-fala");
  const press = (box, value) => box.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b.value === String(value))));
  const button = (value, label, go) => {
    const b = el("button", "", label);
    b.type = "button";
    b.value = value;
    b.addEventListener("click", go);
    return b;
  };
  for (const [code, name] of L.bases) bases.append(button(code, name, () => { state.base = code; show(); }));
  for (const q of DATA.questions) questions.append(button(q.id, asked(q), () => { state.question = q.id; show(); }));

  let redraw = null, open = false;
  function show() {
    const q = DATA.questions.find((x) => x.id === state.question), a = q.answers[state.base], view = { ...VIEWS[q.id], ...L.views[q.id] };
    press(bases, state.base);
    about.textContent = L.bases.find(([code]) => code === state.base)[2];
    press(questions, q.id);

    const reply = el("div", "conversa-agente");
    const verdict = a.grade === "other reading" ? "other" : "ok";
    const head = el("p", "conversa-manchete");
    head.setAttribute("role", "status");
    if (a.status === "refused") head.append(el("strong", "sem", L.refused));
    else head.append(el("strong", "", view.headline(a.numbers)), " ", el("span", "", view.unit));
    const grade = el("p", `conversa-nota${verdict === "other" ? " outra" : ""}`);
    grade.append(icon(ICONS[verdict]), L.grades[verdict]);
    reply.append(el("p", "conversa-quem", L.question), el("p", "conversa-voce", asked(q)), el("p", "conversa-quem", L.answer), trail(a), head, grade, render(answered(q, state.base)));

    const check = el("figure", "conversa-confere"), box = el("div");
    const title = el("figcaption", "", view.check);
    if (view.scale) title.append(el("span", "", view.scale));
    check.append(el("p", "conversa-quem", L.check), title, box, el("p", "", view.note));
    if (a.queries.length) {
      const more = el("details", "conversa-consultas");
      more.open = open;
      more.addEventListener("toggle", () => { open = more.open; });
      more.append(el("summary", "", L.queries(a.queries.length)));
      a.queries.forEach((x, i) => {
        if (a.queries.length > 1) more.append(el("p", "conversa-quem", L.query(i + 1, a.queries.length)));
        more.append(x.sql ? sql(x.sql) : metricCall(x.metrics));
        if (x.incomplete) more.append(el("p", "conversa-aviso", L.incomplete));
      });
      talk.replaceChildren(reply, check, more);
    } else {
      talk.replaceChildren(reply, check);
    }
    redraw = () => { box.replaceChildren(); view.draw(box); };
    redraw();
  }

  let width = 0;
  new ResizeObserver(([entry]) => {
    const w = Math.round(entry.contentRect.width);
    if (w !== width && width && redraw) redraw();
    width = w;
  }).observe(talk);
  root.hidden = false; // before the first drawing: a hidden box has no width
  show();
})();
