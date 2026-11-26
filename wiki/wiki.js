// Página da wiki no site: lê os mesmos arquivos .md usados pelo servidor MCP e os mostra como páginas.
// O indice.md lista todas as páginas; cada página é baixada uma vez e guardada para a busca.
(function () {
  "use strict";

  const INDEX = "indice";
  const view = document.getElementById("wiki-view");
  const search = document.getElementById("wiki-search");
  const results = document.getElementById("wiki-results");
  const pages = new Map(); // nome -> { title, text }

  function escapeHtml(s) {
    return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  function normalize(s) {
    return s.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "");
  }

  function titleOf(text, name) {
    const m = text.match(/^# (.+)$/m);
    return m ? m[1].trim() : name;
  }

  // Formatação dentro de uma linha: [[links]], **negrito**, *itálico* e `código`.
  function inline(raw) {
    return escapeHtml(raw)
      .replace(/`([^`]+)`/g, "<code>$1</code>")
      .replace(/\[\[([a-z0-9-]+)\]\]/g, (_, name) => {
        const page = pages.get(name);
        return page ? `<a href="#${name}">${escapeHtml(page.title)}</a>`
                    : `<span class="broken" title="Página não encontrada">${name}</span>`;
      })
      .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
      .replace(/\*([^*]+)\*/g, "<em>$1</em>");
  }

  // Conversor de Markdown simples, só com o que a wiki usa: títulos, listas, citações e parágrafos.
  function render(md) {
    const lines = md.replace(/<!--[\s\S]*?-->/g, "").split(/\r?\n/);
    const out = [];
    let list = null;
    let para = [];
    const flushPara = () => { if (para.length) { out.push(`<p>${inline(para.join(" "))}</p>`); para = []; } };
    const closeList = () => { if (list) { out.push(`</${list}>`); list = null; } };

    for (const line of lines) {
      let m;
      if (!line.trim()) { flushPara(); closeList(); continue; }
      if ((m = line.match(/^(#{1,4}) (.+)$/))) {
        flushPara(); closeList();
        const level = m[1].length;
        const cls = m[2].trim() === "Referenciado por" ? ' class="backlinks-title"' : "";
        out.push(`<h${level}${cls}>${inline(m[2])}</h${level}>`);
      } else if ((m = line.match(/^\s*(-|\d+\.) (.+)$/))) {
        flushPara();
        const type = m[1] === "-" ? "ul" : "ol";
        if (list !== type) { closeList(); out.push(`<${type}>`); list = type; }
        out.push(`<li>${inline(m[2])}</li>`);
      } else if ((m = line.match(/^> ?(.*)$/))) {
        flushPara(); closeList();
        out.push(`<blockquote>${inline(m[1])}</blockquote>`);
      } else {
        closeList();
        para.push(line.trim());
      }
    }
    flushPara(); closeList();
    return out.join("\n");
  }

  async function fetchPage(name) {
    const r = await fetch(`${name}.md`);
    if (!r.ok) throw new Error(`${name}.md: ${r.status}`);
    const text = await r.text();
    pages.set(name, { title: titleOf(text, name), text });
  }

  function show() {
    const name = decodeURIComponent(location.hash.slice(1)) || INDEX;
    const page = pages.get(name);
    if (!page) {
      view.innerHTML = `<p>A página "${escapeHtml(name)}" não existe. <a href="#${INDEX}">Voltar ao índice</a>.</p>`;
      return;
    }
    const back = name === INDEX ? "" : `<p class="wiki-back"><a href="#${INDEX}">Voltar ao índice</a></p>`;
    view.innerHTML = back + render(page.text);
    document.title = `${page.title} | Wiki | Pizzaria do Vitto`;
    if (search.value) { search.value = ""; results.innerHTML = ""; }
    view.focus({ preventScroll: true });
    window.scrollTo(0, Math.max(0, view.getBoundingClientRect().top + window.scrollY - 16));
  }

  function snippet(text, query) {
    const plain = text.replace(/<!--[\s\S]*?-->/g, "").replace(/[#>*`]|\[\[|\]\]/g, "").replace(/\s+/g, " ");
    const pos = normalize(plain).indexOf(query);
    const start = Math.max(0, pos - 60);
    return (start ? "..." : "") + plain.slice(start, pos + query.length + 80).trim() + "...";
  }

  function runSearch() {
    const query = normalize(search.value.trim());
    if (query.length < 2) { results.innerHTML = ""; return; }
    const found = [...pages.entries()]
      .filter(([name, p]) => name !== INDEX && normalize(p.text).includes(query))
      .map(([name, p]) => ({ name, p, inTitle: normalize(p.title).includes(query) }))
      .sort((a, b) => (b.inTitle - a.inTitle) || a.p.title.localeCompare(b.p.title, "pt-BR"));
    results.innerHTML = found.length
      ? `<p class="small muted">${found.length} página(s) com "${escapeHtml(search.value.trim())}":</p><ul>` +
        found.map(({ name, p }) =>
          `<li><a href="#${name}">${escapeHtml(p.title)}</a><br><span class="small muted">${escapeHtml(snippet(p.text, query))}</span></li>`
        ).join("") + "</ul>"
      : `<p class="small muted">Nenhuma página contém "${escapeHtml(search.value.trim())}".</p>`;
  }

  async function start() {
    try {
      await fetchPage(INDEX);
      const names = [...new Set([...pages.get(INDEX).text.matchAll(/\[\[([a-z0-9-]+)\]\]/g)].map(m => m[1]))];
      await Promise.all(names.map(fetchPage));
      document.getElementById("wiki-count").textContent = String(names.length);
      show();
    } catch (err) {
      view.innerHTML = `<p class="warning">Não foi possível carregar a wiki. Se abriu o arquivo direto do computador,
        use um servidor local (por exemplo, <code>python -m http.server</code>).</p>`;
      console.error(err);
    }
  }

  window.addEventListener("hashchange", show);
  search.addEventListener("input", runSearch);
  start();
})();
