// Dashboard: lê as tabelas resumidas de outputs/ e desenha os gráficos em SVG, sem bibliotecas externas.
// Princípios (docs/design_principles.md): cinza para contexto, um azul de destaque, laranja só para
// "agosto/2026 incompleto", barras começando no zero, ordem natural para dias e horas, títulos que dizem a conclusão.
(function () {
  "use strict";

  const COLORS = { accent: "#1f5f9e", accentLight: "#c9d9ea", context: "#b0b0b0", dark: "#555555",
    muted: "#666666", warn: "#9a5b00", shade: "#f1f1f1" };
  const METRIC = { o: { idx: 0, name: "pedidos", unit: "pedidos" }, p: { idx: 1, name: "pizzas", unit: "pizzas" },
    r: { idx: 2, name: "faturamento", unit: "R$" } };
  const SVG_NS = "http://www.w3.org/2000/svg";
  const W = 520; // largura de referência do desenho; o SVG se ajusta ao espaço disponível

  const fmtNum = (v, d = 0) => v.toLocaleString("pt-BR", { minimumFractionDigits: d, maximumFractionDigits: d });
  const fmtBRL = (v) => "R$ " + fmtNum(v, 2);
  const fmtShortBRL = (v) => (Math.abs(v) >= 1000 ? "R$ " + fmtNum(v / 1000, 1) + " mil" : fmtBRL(v));
  const fmtMetric = (m, v, short) => (m === "r" ? (short ? fmtShortBRL(v) : fmtBRL(v)) : fmtNum(v, v < 100 ? 1 : 0));
  const $ = (id) => document.getElementById(id);

  // ---------- desenho em SVG ----------
  function svg(height, label, width = W) {
    const el = document.createElementNS(SVG_NS, "svg");
    el.setAttribute("viewBox", `0 0 ${width} ${height}`);
    el.setAttribute("role", "img");
    el.setAttribute("aria-label", label);
    return el;
  }
  function add(parent, tag, attrs, text) {
    const el = document.createElementNS(SVG_NS, tag);
    for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v);
    if (text !== undefined) el.textContent = text;
    parent.appendChild(el);
    return el;
  }
  function mount(id, el) {
    const box = $(id);
    box.replaceChildren(el);
  }
  // Texto de valor com contorno branco, para continuar legível se passar por cima de uma linha ou grade.
  function valueText(parent, attrs, text) {
    return add(parent, "text", { "font-size": 11, "font-weight": 700, fill: COLORS.accent, stroke: "#fff",
      "stroke-width": 3, "stroke-linejoin": "round", "paint-order": "stroke", ...attrs }, text);
  }

  // Barras horizontais: rótulo à esquerda, valor escrito ao lado da barra (sem eixo nem legenda).
  function hbar(id, rows, fmt, label) {
    const rowH = 24, labelW = 190, valueW = 90;
    const el = svg(rows.length * rowH + 6, label);
    const max = Math.max(...rows.map((r) => r.value), 1);
    rows.forEach((r, i) => {
      const y = i * rowH + 3;
      const w = ((W - labelW - valueW) * r.value) / max;
      add(el, "text", { x: labelW - 8, y: y + 15, "text-anchor": "end", "font-size": 13, fill: COLORS.dark }, r.label);
      add(el, "rect", { x: labelW, y: y + 3, width: Math.max(w, 1), height: rowH - 8, rx: 3, fill: r.color || COLORS.context });
      add(el, "text", { x: labelW + w + 6, y: y + 15, "font-size": 12,
        fill: r.color === COLORS.accent ? COLORS.accent : COLORS.muted,
        "font-weight": r.color === COLORS.accent ? 700 : 400 }, fmt(r.value));
    });
    mount(id, el);
  }

  // Barras verticais (horas). O valor aparece só nas barras em destaque, em formato curto (a unidade vai
  // no subtítulo), para caber sobre a própria barra mesmo quando duas barras em destaque são vizinhas.
  function vbar(id, rows, fmt, label) {
    const H = 330, top = 24, bottom = 26;
    const el = svg(H, label);
    const max = Math.max(...rows.map((r) => r.value), 1);
    const step = W / rows.length;
    rows.forEach((r, i) => {
      const h = ((H - top - bottom) * r.value) / max;
      const x = i * step + step * 0.15;
      const y = H - bottom - h;
      add(el, "rect", { x, y, width: step * 0.7, height: Math.max(h, 1), rx: 3, fill: r.color || COLORS.context });
      if (r.color === COLORS.accent) {
        valueText(el, { x: x + step * 0.35, y: y - 6, "text-anchor": "middle", "font-size": 12 }, fmt(r.value));
      }
      add(el, "text", { x: x + step * 0.35, y: H - 8, "text-anchor": "middle", "font-size": 11, fill: COLORS.muted }, r.label);
    });
    add(el, "line", { x1: 0, x2: W, y1: H - bottom, y2: H - bottom, stroke: COLORS.context });
    mount(id, el);
  }

  // Linha com pontos opcionais destacados, faixa de incerteza e área de previsão sombreada.
  function line(id, series, opts) {
    const W = opts.width || 520, H = 250, left = 70, right = 60, top = 24, bottom = 30;
    const el = svg(H, opts.label, W);
    const all = series.flatMap((p) => [p.value, p.low95 ?? p.value, p.high95 ?? p.value]);
    let min = Math.min(...all), max = Math.max(...all);
    const pad = (max - min) * 0.15 || max * 0.1 || 1;
    min = Math.max(0, min - pad); max = max + pad;
    const x = (i) => left + ((W - left - right) * i) / Math.max(series.length - 1, 1);
    const y = (v) => top + (H - top - bottom) * (1 - (v - min) / (max - min));
    const firstFc = series.findIndex((p) => p.forecast);
    if (firstFc >= 0) {
      add(el, "rect", { x: x(firstFc) - 8, y: top - 16, width: W - right - x(firstFc) + 8, height: H - top - bottom + 16, fill: COLORS.shade });
      add(el, "text", { x: x(firstFc) - 2, y: top - 4, "font-size": 11, fill: COLORS.accent, "font-weight": 700 }, "PREVISÃO");
      add(el, "text", { x: left, y: top - 4, "font-size": 11, fill: COLORS.dark, "font-weight": 700 }, "REAL");
      for (const [lowKey, highKey, color, opacity] of [["low95", "high95", COLORS.accentLight, 0.5], ["low80", "high80", COLORS.accentLight, 1]]) {
        const pts = series.map((p, i) => [i, p]).filter(([, p]) => p.forecast);
        const d = pts.map(([i, p]) => `${x(i)},${y(p[highKey])}`).concat(pts.slice().reverse().map(([i, p]) => `${x(i)},${y(p[lowKey])}`));
        add(el, "polygon", { points: d.join(" "), fill: color, "fill-opacity": opacity });
      }
    }
    // eixo vertical discreto: 3 marcas
    for (let k = 0; k <= 2; k++) {
      const v = min + ((max - min) * k) / 2;
      add(el, "text", { x: left - 8, y: y(v) + 4, "text-anchor": "end", "font-size": 11, fill: COLORS.muted }, opts.fmt(v, true));
      add(el, "line", { x1: left, x2: W - right, y1: y(v), y2: y(v), stroke: "#eeeeee" });
    }
    const real = series.map((p, i) => [i, p]).filter(([, p]) => !p.forecast && !p.flag);
    add(el, "polyline", { points: real.map(([i, p]) => `${x(i)},${y(p.value)}`).join(" "), fill: "none", stroke: opts.color || COLORS.accent, "stroke-width": 2.5, "stroke-linejoin": "round", "stroke-linecap": "round" });
    if (firstFc > 0) {
      const fc = series.map((p, i) => [i, p]).filter(([i, p]) => p.forecast || i === firstFc - 1);
      add(el, "polyline", { points: fc.map(([i, p]) => `${x(i)},${y(p.value)}`).join(" "), fill: "none", stroke: COLORS.accent, "stroke-width": 2, "stroke-dasharray": "6 4" });
    }
    // Pontos marcados: o maior leva o valor acima; o menor, abaixo (a linha chega a ele por cima).
    // Nas pontas do gráfico, o texto se alinha para dentro, para não sair da área.
    series.forEach((p, i) => {
      if (p.flag) {
        add(el, "circle", { cx: x(i), cy: y(p.value), r: 5, fill: COLORS.warn, stroke: "#fff", "stroke-width": 1.5 });
        valueText(el, { x: x(i) - 8, y: y(p.value) - 10, "text-anchor": "end", "font-weight": 400, fill: COLORS.warn }, "incompleto");
      }
      if (p.mark) {
        const last = i === series.length - 1;
        const anchor = last ? "end" : i === 0 ? "start" : "middle";
        const dx = last ? 4 : i === 0 ? -4 : 0;
        const ty = p.mark === "low" ? y(p.value) + 19 : y(p.value) - 10;
        add(el, "circle", { cx: x(i), cy: y(p.value), r: 4, fill: COLORS.accent, stroke: "#fff", "stroke-width": 1.5 });
        valueText(el, { x: x(i) + dx, y: ty, "text-anchor": anchor }, opts.fmt(p.value, true));
      }
    });
    // Nomes dos meses no eixo: um a cada "every" meses e sempre o último; pula o que ficaria colado no último.
    const every = Math.ceil(series.length / 8);
    const lastI = series.length - 1;
    series.forEach((p, i) => {
      if ((i % every === 0 && lastI - i >= Math.ceil(every / 2)) || i === lastI) {
        add(el, "text", { x: x(i), y: H - 8, "text-anchor": "middle", "font-size": 11, fill: COLORS.muted }, p.label);
      }
    });
    mount(id, el);
  }

  // ---------- dados e filtros ----------
  let cube, forecast, monthIndex, daysMonthWeekday;

  function fillSelect(id, items, selected) {
    const sel = $(id);
    sel.replaceChildren(...items.map(([value, text]) => new Option(text, value, false, value === selected)));
  }

  function state() {
    return { start: +$("f-start").value, end: +$("f-end").value, cat: $("f-cat").value, size: $("f-size").value,
      metric: $("f-metric").value };
  }

  function inRange(s, month) {
    const i = monthIndex[month];
    return i >= s.start && i <= s.end;
  }

  function render() {
    const s = state();
    if (s.start > s.end) { $("f-end").value = s.start; s.end = s.start; }
    const m = METRIC[s.metric];
    const months = cube.months.slice(s.start, s.end + 1);
    const days = months.reduce((t, x) => t + x.days_with_records, 0);
    $("aug-warning").classList.toggle("hidden", !months.some((x) => x.incomplete));

    // Indicadores
    const rowsMonth = cube.by_month.filter((r) => r[0] === s.cat && r[1] === s.size && inRange(s, r[2]));
    const tot = rowsMonth.reduce((t, r) => [t[0] + r[3], t[1] + r[4], t[2] + r[5]], [0, 0, 0]);
    const kpis = [
      ["Faturamento", fmtBRL(tot[2]), `${fmtShortBRL(days ? tot[2] / days : 0)} por dia com registro`],
      ["Pedidos", fmtNum(tot[0]), `${fmtNum(days ? tot[0] / days : 0, 1)} por dia com registro`],
      ["Pizzas", fmtNum(tot[1]), `${fmtNum(tot[0] ? tot[1] / tot[0] : 0, 2)} por pedido`],
      ["Valor médio por pedido", fmtBRL(tot[0] ? tot[2] / tot[0] : 0), "faturamento ÷ pedidos"],
      ["Dias com registro", fmtNum(days), `${months.length} ${months.length === 1 ? "mês" : "meses"}`],
    ];
    $("kpis").replaceChildren(...kpis.map(([k, v, n]) => {
      const d = document.createElement("div");
      d.className = "kpi";
      d.innerHTML = `<span class="kpi-label">${k}</span><span class="kpi-value">${v}</span><span class="kpi-note">${n}</span>`;
      return d;
    }));
    const filtered = s.cat !== "Todas" || s.size !== "Todos";
    $("kpi-note").textContent = filtered
      ? "Com filtro de categoria ou tamanho: os pedidos são os que têm pelo menos uma pizza do filtro, e o faturamento e o valor médio consideram só essas pizzas."
      : "Período de " + months[0].label + " a " + months[months.length - 1].label + ". Pedidos contados pelo código do pedido.";

    // Evolução mensal: medida por dia com registro
    const monthly = months.map((x) => {
      const r = rowsMonth.find((row) => row[2] === x.month);
      const v = r ? r[3 + m.idx] / x.days_with_records : 0;
      return { label: x.label.replace("/20", "/"), value: v, flag: x.incomplete, full: x.label };
    });
    const complete = monthly.filter((p) => !p.flag);
    if (complete.length) {
      const lo = complete.reduce((a, b) => (b.value < a.value ? b : a));
      const hi = complete.reduce((a, b) => (b.value > a.value ? b : a));
      lo.mark = "low";
      hi.mark = "high";
      $("t-month").textContent = `Por dia com registro, de ${fmtMetric(s.metric, lo.value, true)} (${lo.full}) a ${fmtMetric(s.metric, hi.value, true)} (${hi.full})`;
    } else {
      $("t-month").textContent = "Período só com mês incompleto";
    }
    $("s-month").textContent = `${m.name[0].toUpperCase() + m.name.slice(1)} por dia com registro, em cada mês. O total do mês depende de quantos dias têm registro, por isso não é usado aqui.`;
    line("c-month", monthly, { fmt: (v, short) => fmtMetric(s.metric, v, short), label: "Evolução mensal por dia com registro" });

    // Dia da semana: média por dia com registro
    const wdTot = {}, wdDays = {};
    cube.weekdays.forEach((w) => { wdTot[w] = 0; wdDays[w] = 0; });
    cube.by_weekday.forEach((r) => { if (r[0] === s.cat && r[1] === s.size && inRange(s, r[2])) wdTot[r[3]] += r[4 + m.idx]; });
    daysMonthWeekday.forEach(([month, w, n]) => { if (inRange(s, month)) wdDays[w] += n; });
    const wdRows = cube.weekdays.map((w) => ({ name: w, label: `${w} (${wdDays[w]})`, value: wdDays[w] ? wdTot[w] / wdDays[w] : 0 }));
    const wdMax = wdRows.reduce((a, b) => (b.value > a.value ? b : a));
    const wdMin = wdRows.reduce((a, b) => (b.value < a.value ? b : a));
    wdRows.forEach((r) => { r.color = r === wdMax ? COLORS.accent : COLORS.context; });
    const spread = wdMin.value ? (100 * (wdMax.value / wdMin.value - 1)) : 0;
    $("t-weekday").textContent = `Maior média: ${wdMax.name} (${fmtMetric(s.metric, wdMax.value, true)}); menor: ${wdMin.name}; diferença de ${fmtNum(spread, 1)}%`;
    hbar("c-weekday", wdRows, (v) => fmtMetric(s.metric, v, true), "Média por dia com registro, por dia da semana");

    // Hora: média por dia com registro
    const hourTot = {};
    cube.by_hour.forEach((r) => { if (r[0] === s.cat && r[1] === s.size && inRange(s, r[2])) hourTot[r[3]] = (hourTot[r[3]] || 0) + r[4 + m.idx]; });
    const hours = Object.keys(hourTot).map(Number).sort((a, b) => a - b);
    const hourRows = hours.map((h) => ({ hour: h, label: `${h}h`, value: days ? hourTot[h] / days : 0 }));
    const top4 = hourRows.slice().sort((a, b) => b.value - a.value).slice(0, 4);
    hourRows.forEach((r) => { r.color = top4.includes(r) ? COLORS.accent : COLORS.context; });
    $("t-hour").textContent = `Horas mais movimentadas: ${top4.map((r) => r.label).sort((a, b) => parseInt(a) - parseInt(b)).join(", ")}`;
    const hourUnit = { r: "em R$ mil", o: "em pedidos", p: "em pizzas" }[s.metric];
    $("s-hour").textContent = `Média por dia com registro, ${hourUnit}, pela hora em que o pedido foi registrado.`;
    vbar("c-hour", hourRows, (v) => fmtNum(s.metric === "r" ? v / 1000 : v, 1), "Média por dia com registro, por hora");

    // Sabores: pizzas ou faturamento (não há pedidos por sabor nas tabelas resumidas)
    const fm = s.metric === "r" ? "r" : "p";
    const flTot = {};
    cube.by_flavor.forEach(([month, flavor, size, p, r]) => {
      if (!inRange(s, month)) return;
      if (s.size !== "Todos" && size !== s.size) return;
      if (s.cat !== "Todas" && cube.flavor_category[flavor] !== s.cat) return;
      flTot[flavor] = (flTot[flavor] || 0) + (fm === "r" ? r : p);
    });
    const flRows = Object.entries(flTot).map(([label, value]) => ({ label, value })).sort((a, b) => b.value - a.value);
    const fmtFl = (v) => (fm === "r" ? fmtShortBRL(v) : fmtNum(v));
    if (flRows.length) {
      flRows[0].color = COLORS.accent;
      $("t-flavor").textContent = `Mais vendida em ${fm === "r" ? "faturamento" : "quantidade"}: ${flRows[0].label} (${fmtFl(flRows[0].value)})`;
      hbar("c-flavor-top", flRows.slice(0, 10), fmtFl, "Os 10 sabores que mais vendem");
      hbar("c-flavor-bottom", flRows.slice(-5).map((r) => ({ label: r.label, value: r.value })), fmtFl, "Os 5 sabores que menos vendem");
    } else {
      $("t-flavor").textContent = "Nenhum sabor com venda neste filtro";
      $("c-flavor-top").replaceChildren(); $("c-flavor-bottom").replaceChildren();
    }
    $("s-flavor").textContent = (s.metric === "o" ? "Por sabor não há contagem de pedidos; o gráfico usa pizzas. " : "")
      + `Os 10 sabores que mais vendem em ${fm === "r" ? "faturamento" : "quantidade (pizzas)"}. Brie Carre e Mega Carne só existem em P; Cinco Queijos, só em G.`;
  }

  // ---------- previsão ----------
  function renderForecast(key) {
    const f = forecast[key];
    const isRev = key === "revenue_per_day";
    const fmt = (v, short) => (isRev ? (short ? fmtShortBRL(v) : fmtBRL(v)) : fmtNum(v, 1));
    const series = f.history.map((p) => ({ label: p.label.replace("/20", "/"), value: p.value }))
      .concat(f.forecast.map((p) => ({ label: p.label.replace("/20", "/"), value: p.value, forecast: true,
        low80: p.low80, high80: p.high80, low95: p.low95, high95: p.high95 })));
    $("t-forecast").textContent = `${isRev ? "Faturamento" : "Pedidos"} por dia com registro: previsão em torno de ${fmt(f.forecast_mean)} para ${f.forecast[0].label} a ${f.forecast[f.forecast.length - 1].label}`;
    line("c-forecast", series, { fmt, color: COLORS.dark, width: 900, label: "Previsão por série temporal com faixa de incerteza" });
    const chosen = f.comparison.find((c) => c.model === f.chosen_model);
    const best = f.comparison[0];
    const mean = f.comparison.find((c) => c.model === "historical_mean");
    $("fc-model").innerHTML = `<strong>Modelo escolhido:</strong> ${chosen.label}. ${chosen.description} Ele mistura a média geral com o que aconteceu no mesmo mês um ano antes.`;
    $("fc-test").innerHTML = `<strong>Teste:</strong> os modelos aprenderam com os meses até mar/2026 e previram ${f.test_months.join(", ")}, meses que não tinham visto. O escolhido errou em média ${fmtNum(chosen.mape, 1)}% (a média simples errou ${fmtNum(mean.mape, 1)}%). O "${best.label}" errou menos (${fmtNum(best.mape, 1)}%), mas depende de um único ano de histórico; por segurança, a combinação foi preferida.`;
    $("fc-band").innerHTML = `<strong>Faixa de incerteza:</strong> em 8 de cada 10 meses, o valor real deve ficar a até ${fmt(f.band80_half_width)} da previsão (faixa escura); em 95 de cada 100, a até ${fmt(f.band95_half_width)} (faixa clara). A faixa foi calculada com os erros de ${f.rolling_errors_count} previsões de teste; para os meses mais distantes, a incerteza real tende a ser maior. As diferenças entre os meses previstos são menores que a faixa.`;
    const rows = f.comparison.map((c) => `<tr${c.model === f.chosen_model ? ' style="font-weight:700"' : ""}><td>${c.label}${c.model === f.chosen_model ? " (escolhido)" : ""}</td><td class="num">${fmtNum(c.mape, 1)}%</td><td class="num">${fmtNum(c.rolling_mape, 1)}%</td></tr>`).join("");
    $("fc-table").innerHTML = `<thead><tr><th>Modelo testado</th><th class="num">Erro no teste abr-jul/2026</th><th class="num">Erro no teste mês a mês</th></tr></thead><tbody>${rows}</tbody>`;
    document.querySelectorAll("[data-fc]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.fc === key)));
  }

  // ---------- início ----------
  Promise.all([fetch("../outputs/dashboard_cube.json"), fetch("../outputs/forecast.json")])
    .then((rs) => Promise.all(rs.map((r) => { if (!r.ok) throw new Error(r.status); return r.json(); })))
    .then(([c, f]) => {
      cube = c; forecast = f;
      monthIndex = Object.fromEntries(cube.months.map((m, i) => [m.month, i]));
      daysMonthWeekday = cube.days_by_month_weekday;
      const opts = cube.months.map((m, i) => [String(i), m.label + (m.incomplete ? " (incompleto)" : "")]);
      const lastComplete = cube.months.map((m) => !m.incomplete).lastIndexOf(true);
      const fullDays = cube.months.filter((m) => !m.incomplete).map((m) => m.days_with_records);
      $("fc-days").textContent = `de ${Math.min(...fullDays)} a ${Math.max(...fullDays)} nos meses completos`;
      fillSelect("f-start", opts, "0");
      fillSelect("f-end", opts, String(lastComplete));
      fillSelect("f-cat", ["Todas", ...cube.categories].map((x) => [x, x]), "Todas");
      fillSelect("f-size", ["Todos", ...cube.sizes].map((x) => [x, x]), "Todos");
      ["f-start", "f-end", "f-cat", "f-size", "f-metric"].forEach((id) => $(id).addEventListener("change", render));
      document.querySelectorAll("[data-fc]").forEach((b) => b.addEventListener("click", () => renderForecast(b.dataset.fc)));
      render();
      renderForecast("revenue_per_day");
    })
    .catch(() => $("load-error").classList.remove("hidden"));
})();
