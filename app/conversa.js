// Recorded conversation with an agent: six questions, three bases. Uses the helpers of app.js (svg, num)
// and the data of conversa-dados.js. Nothing is sent anywhere: every answer is already in the file.
(function () {
  const root = document.getElementById("conversa");
  const DATA = window.CONVERSA;
  if (!root || !DATA) return;

  const F = DATA.figures;
  const BASES = [
    ["A", "Arquivos do ONS", "Os arquivos como o ONS publica, com uma linha por subsistema. A soma fica por conta do agente."],
    ["B", "Tabelas tratadas", "As tabelas deste projeto, com a carga do Brasil já somada e a descrição de cada coluna."],
    ["C", "Métricas prontas", "A conta já está definida. O agente escolhe a métrica e o período, sem escrever SQL."],
  ];
  const SUBSYSTEMS = { SE: "Sudeste/CO", NE: "Nordeste", S: "Sul", N: "Norte" };
  const MONTHS = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov"];
  const main = D.models.find((m) => m.model === MAIN);
  const range = { p10: 86209, p90: 90991 }; // the low and high scenarios of section 06

  // What each question shows: the headline, the title and unit of the check, its chart and a note of this report.
  const VIEWS = {
    7: {
      headline: ([v]) => `${num(v, 2)}%`, unit: "de janeiro a setembro",
      check: "O número muda com a base", scale: "média de janeiro a setembro, em MWmed", draw: growth,
      note: "As duas contas estão certas. A curva horária parte de um nível menor e cresceu menos no período, então quem cita o número precisa dizer a base.",
    },
    1: {
      headline: ([v]) => num(v), unit: "MWmed",
      check: "O todo é maior que as partes", scale: "setembro de 2026, em MWmed", draw: parts,
      note: "Entre subsistemas a conta é a soma. A média dos quatro, primeira resposta do TIAGO, dá menos que o Sudeste/Centro-Oeste sozinho.",
    },
    13: {
      headline: ([v]) => num(v, 1), unit: "MWmed, pela curva horária",
      check: "Outubro só existe na curva horária", scale: "2026, em MWmed", draw: months,
      note: "Aqui a base muda a resposta. Com os arquivos do ONS, o agente usou a curva horária e avisou. Nas outras duas, disse que o mês ainda não foi publicado.",
    },
    3: {
      headline: ([, , v]) => num(v), unit: "MW, em 25/11 às 11h",
      check: "O pico não é o horário de pico", scale: "novembro de 2026, em MW", draw: day,
      note: "A maior hora do mês foi às 11h do dia 25. Na média de novembro, a hora de maior carga é 19h. São duas perguntas diferentes.",
    },
    5: {
      headline: ([v]) => num(v), unit: "MWmed, projeção oficial",
      check: "A projeção cabe na previsão deste relatório", scale: "média de 2027, em MWmed", draw: forecast,
      note: "A projeção não está nos arquivos abertos do ONS, por isso a primeira base não responde. Nas outras, ela veio do PDF do planejamento. A faixa cobre 8 em cada 10 cenários.",
    },
    14: {
      check: "O que esta base tem", draw: contents,
      note: "Nenhuma das três bases tem preço. Dizer isso é a resposta certa.",
    },
  };
  const GRADES = {
    ok: ["Confere com o gabarito", "M3 8.5l3.2 3L13 4.8"],
    other: ["Usou outra base e avisou", "M8 3.5v5.5M8 12v.4"],
  };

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
    const rows = [["Carga mensal", F.growth.monthly, F.growth.pct[0], "azul"], ["Curva horária", F.growth.hourly, F.growth.pct[1], "cinza"]];
    const [g, W] = canvas(box, 134, rows.map(([n, v, p]) => `${n}: ${num(v[0])} em 2025 e ${num(v[1])} MWmed em 2026, alta de ${num(p, 2)}%`).join(". "));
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
    const [g, W] = canvas(box, 146, `Soma dos quatro subsistemas: ${num(total)} MWmed. Média dos quatro: ${num(mean)} MWmed.`);
    const x = (v) => W * v / total;
    text(g, 0, 12, `Soma dos quatro: ${num(total)} MWmed`, "forte");
    let from = 0;
    for (const [code, v] of list) {
      const w = x(v) - 2;
      svg("rect", { x: x(from), y: 22, width: w, height: 26, rx: 2, class: "conversa-barra azul" }, g);
      text(g, x(from) + 1, 64, SUBSYSTEMS[code].length * 6.6 < w ? SUBSYSTEMS[code] : code, "fraco");
      text(g, x(from) + 1, 79, num(v));
      from += v;
    }
    text(g, 0, 109, `Média dos quatro: ${num(mean)} MWmed`, "forte");
    svg("rect", { x: 0, y: 118, width: x(mean), height: 26, rx: 2, class: "conversa-barra cinza" }, g);
    text(g, x(mean) + 8, 136, "1ª resposta do TIAGO", "fraco");
  }

  function months(box) {
    const { monthly, hourly, projection } = F.months;
    const [g, W] = canvas(box, 200, `Carga mensal publicada até setembro de 2026. Curva horária: ${num(hourly[9])} em outubro. Projeção oficial para outubro: ${num(projection)} MWmed.`);
    const lo = 71500, hi = 90500, left = 12, right = 14, top = 26, bottom = 24;
    const x = (i) => left + (W - left - right) * i / 10, y = (v) => top + (200 - top - bottom) * (1 - (v - lo) / (hi - lo));
    svg("rect", { x: x(8.5), y: 0, width: W - x(8.5), height: 200 - bottom, class: "conversa-vazio" }, g);
    text(g, x(8.5) - 7, 12, "sem carga mensal em out e nov", "fraco", "end");
    svg("line", { x1: 0, x2: W, y1: 200 - bottom, y2: 200 - bottom, class: "linha-zero" }, g);
    MONTHS.forEach((m, i) => { text(g, x(i), 194, W < 320 && i % 2 ? "" : m, "fraco", "middle"); });
    const line = (values, cls) => svg("polyline", { points: values.map((v, i) => (v === null ? null : `${x(i)},${y(v)}`)).filter(Boolean).join(" "), class: `serie ${cls}` }, g);
    line(hourly, "conversa-cinza");
    line(monthly, "escolhida");
    svg("circle", { cx: x(8), cy: y(monthly[8]), r: 4, class: "ponto escolhida" }, g);
    svg("circle", { cx: x(9), cy: y(hourly[9]), r: 5, class: "ponto global" }, g);
    svg("circle", { cx: x(9), cy: y(projection), r: 5, class: "conversa-ponto vazio cinza" }, g);
    text(g, x(1.5), y(monthly[1]) - 9, "Carga mensal", "forte azul", "middle");
    text(g, x(5.5), y(hourly[5]) + 20, "Curva horária", "forte", "middle");
    text(g, x(9) - 10, y(projection) + 4, `projeção ${num(projection)}`, "", "end");
    text(g, x(9) - 12, y(hourly[9]) + 20, num(hourly[9]));
  }

  function day(box) {
    const { peak, mean } = F.day;
    const [g, W] = canvas(box, 200, `Em 25/11 a carga chegou a ${num(peak[11])} MW às 11h. Na média de novembro, o maior valor é ${num(mean[19])} MW, às 19h.`);
    const lo = 72000, hi = 112000, top = 14, bottom = 24;
    const x = (h) => 8 + (W - 16) * h / 23, y = (v) => top + (200 - top - bottom) * (1 - (v - lo) / (hi - lo));
    svg("line", { x1: 0, x2: W, y1: 200 - bottom, y2: 200 - bottom, class: "linha-zero" }, g);
    for (const h of [0, 6, 11, 19, 23]) text(g, x(h), 194, `${h}h`, h === 11 || h === 19 ? "" : "fraco", h === 0 ? "start" : h === 23 ? "end" : "middle");
    for (const [values, h, cls] of [[mean, 19, "conversa-cinza"], [peak, 11, "escolhida"]]) {
      svg("line", { x1: x(h), x2: x(h), y1: y(values[h]), y2: 200 - bottom, class: "conversa-guia" }, g);
      svg("polyline", { points: values.map((v, i) => `${x(i)},${y(v)}`).join(" "), class: `serie ${cls}` }, g);
      svg("circle", { cx: x(h), cy: y(values[h]), r: 5, class: `ponto ${cls === "escolhida" ? cls : "global"}` }, g);
    }
    text(g, x(11), y(peak[11]) - 11, `25/11: ${num(peak[11])}`, "forte azul", "middle");
    text(g, x(19) - 7, y(mean[17]) + (W < 340 ? 38 : 20), `média do mês: ${num(mean[19])}`, "forte", "end");
  }

  function forecast(box) {
    const [g, W] = canvas(box, 128, `Previsão deste relatório para 2027: ${num(main.annual)} MWmed, de ${num(range.p10)} a ${num(range.p90)}. Projeção oficial: ${num(D.target)} MWmed.`);
    const lo = 85600, hi = 91600, x = (v) => W * (v - lo) / (hi - lo), y = 62;
    svg("line", { x1: 0, x2: W, y1: y, y2: y, class: "grade-linha" }, g);
    svg("rect", { x: x(range.p10), y: y - 11, width: x(range.p90) - x(range.p10), height: 22, rx: 3, class: "conversa-faixa" }, g);
    text(g, x(range.p10), y + 30, num(range.p10), "fraco", "middle");
    text(g, x(range.p90), y + 30, num(range.p90), "fraco", "middle");
    svg("line", { x1: x(D.target), x2: x(D.target), y1: y - 26, y2: y + 11, class: "linha-meta" }, g);
    text(g, x(D.target), y - 34, `Projeção oficial: ${num(D.target)}`, "forte", "middle");
    svg("line", { x1: x(main.annual), x2: x(main.annual), y1: y, y2: y + 42, class: "conversa-guia" }, g);
    svg("circle", { cx: x(main.annual), cy: y, r: 6, class: "conversa-ponto azul" }, g);
    text(g, x(main.annual), y + 57, `Previsão deste relatório: ${num(main.annual)}`, "forte azul", "middle");
  }

  function contents(box) {
    const list = box.appendChild(el("ul", "conversa-lista"));
    const has = [["Carga mensal", true], ["Curva horária", true], ["Projeção oficial até 2030", state.base !== "A"], ["Preço da energia (R$/MWh)", false, "está na CCEE (curto prazo) e na ANEEL (tarifas)"]];
    for (const [name, ok, where] of has) {
      const li = list.appendChild(el("li", ok ? "" : "falta"));
      li.append(icon(ok ? GRADES.ok[1] : "M4 4l8 8M12 4l-8 8"), el("strong", "", name), ok ? "" : el("span", "", where || "não está nos arquivos do ONS"));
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
    const n = answer.queries.length, what = state.base === "C" ? "métricas" : "tabelas";
    const p = el("p", "conversa-trilha");
    p.append(`${num(answer.seconds, 1)} s · `, n ? `leu a lista de ${what} e fez ${n} ${n > 1 ? "consultas" : "consulta"} em ` : `leu a lista de ${what} e não precisou consultar`);
    [...names].forEach((name, i) => p.append(i ? (i === names.size - 1 ? " e " : ", ") : "", el("code", "", name)));
    return p;
  }
  // One query: a block per line, so a long line wraps under its own indentation, and the words of SQL in color.
  // The capitals are only visual: the text keeps the case the agent used.
  const WORDS = /('[^']*')|\b(nulls last|select|from|where|group by|order by|having|limit|union all|left join|join|using|with|as|and|or|in|is null|case|when|then|else|end|distinct|filter|over|desc|double)\b/gi;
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
        line.append(code.slice(from, m.index), el("span", m[1] ? "sql-texto" : "sql-chave", m[0]));
        from = m.index + m[0].length;
      }
      line.append(code.slice(from));
    }
    return pre;
  }
  function metricCall(call) {
    const label = { metrics: "métricas", group_by: "por", start: "de", end: "até", order_by: "ordem", limit: "limite" };
    const pre = el("pre");
    for (const [k, v] of Object.entries(call)) row(pre, 0).append(el("span", "sql-nome", label[k] || k), ` ${Array.isArray(v) ? v.join(", ") : v}`);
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
  for (const [code, name] of BASES) bases.append(button(code, name, () => { state.base = code; show(); }));
  for (const q of DATA.questions) questions.append(button(q.id, q.text, () => { state.question = q.id; show(); }));

  let redraw = null, open = false;
  function show() {
    const q = DATA.questions.find((x) => x.id === state.question), a = q.answers[state.base], view = VIEWS[q.id];
    press(bases, state.base);
    about.textContent = BASES.find(([code]) => code === state.base)[2];
    press(questions, q.id);

    const reply = el("div", "conversa-agente");
    const [gradeText, gradeIcon] = GRADES[a.grade === "other reading" ? "other" : "ok"];
    const head = el("p", "conversa-manchete");
    head.setAttribute("role", "status");
    if (a.status === "refused") head.append(el("strong", "sem", "Sem esse dado na base"));
    else head.append(el("strong", "", view.headline(a.numbers)), " ", el("span", "", view.unit));
    const grade = el("p", `conversa-nota${a.grade === "other reading" ? " outra" : ""}`);
    grade.append(icon(gradeIcon), gradeText);
    reply.append(el("p", "conversa-quem", "Pergunta"), el("p", "conversa-voce", q.text), el("p", "conversa-quem", "Resposta do agente (Claude Code, Sonnet 5.6, 22/12/2026)"), trail(a), head, grade, render(a.text));

    const check = el("figure", "conversa-confere"), box = el("div");
    const title = el("figcaption", "", view.check);
    if (view.scale) title.append(el("span", "", view.scale));
    check.append(el("p", "conversa-quem", "Conferência deste relatório"), title, box, el("p", "", view.note));
    if (a.queries.length) {
      const more = el("details", "conversa-consultas");
      more.open = open;
      more.addEventListener("toggle", () => { open = more.open; });
      more.append(el("summary", "", a.queries.length > 1 ? `Ver as ${a.queries.length} consultas do agente` : "Ver a consulta do agente"));
      a.queries.forEach((x, i) => {
        if (a.queries.length > 1) more.append(el("p", "conversa-quem", `Consulta ${i + 1} de ${a.queries.length}`));
        more.append(x.sql ? sql(x.sql) : metricCall(x.metrics));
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
