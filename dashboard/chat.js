// Chat do dashboard. O mesmo código serve para as duas versões:
// - versão final (endereços em SITE_CONFIG.liveChatHostSuffixes, ex.: Vercel): envia a pergunta para ../api/chat,
//   que consulta a IA com a chave guardada no servidor;
// - versão demonstrativa (GitHub Pages ou computador local): só mostra perguntas e respostas de exemplo já
//   calculadas. Nessa versão não existe campo de chave e nenhuma IA é chamada.
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const config = window.SITE_CONFIG || {};
  const live = (config.liveChatHostSuffixes || []).some((suffix) => location.hostname.endsWith(suffix));
  const history = [];
  const MAX = 500;

  function show(role, text) {
    const div = document.createElement("div");
    div.className = "msg " + role;
    div.textContent = text;
    $("chat-log").appendChild(div);
    $("chat-log").scrollTop = $("chat-log").scrollHeight;
    return div;
  }

  // Modo demonstração: aviso com o link da versão final.
  if (!live) {
    const note = $("chat-demo-note");
    const link = config.finalSiteUrl
      ? `<a href="${config.finalSiteUrl}dashboard/index.html#chat">${config.finalSiteUrl}</a>`
      : "o endereço será informado aqui depois da publicação na Vercel";
    note.innerHTML = "<strong>Modo demonstração.</strong> Nesta versão (GitHub Pages) o chat não usa IA: ele mostra "
      + "respostas de exemplo já calculadas a partir dos dados. Para conversar com a IA de verdade, use a versão final: "
      + link + ".";
    note.classList.remove("hidden");
  } else {
    $("chat-live-note").classList.remove("hidden");
    $("chat-form").classList.remove("hidden");
  }

  // Perguntas de exemplo (as mesmas nas duas versões).
  fetch("../outputs/chat_examples.json")
    .then((r) => r.json())
    .then((examples) => {
      $("chat-examples").replaceChildren(...examples.map((ex) => {
        const b = document.createElement("button");
        b.type = "button";
        b.textContent = ex.q;
        b.addEventListener("click", () => {
          show("user", ex.q);
          show("model", ex.a + "\n(resposta de exemplo, calculada a partir dos dados)");
        });
        return b;
      }));
    })
    .catch(() => show("error", "Não foi possível carregar as perguntas de exemplo."));

  if (!live) return;

  const input = $("chat-input");
  input.addEventListener("input", () => { $("chat-counter").textContent = `${input.value.length}/${MAX}`; });
  $("chat-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const text = input.value.trim().slice(0, MAX);
    if (!text) return;
    input.value = "";
    $("chat-counter").textContent = `0/${MAX}`;
    show("user", text);
    history.push({ role: "user", text });
    const waiting = show("model", "Pensando...");
    $("chat-send").disabled = true;
    try {
      const r = await fetch("../api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ messages: history.slice(-6) }),
      });
      const data = await r.json().catch(() => ({}));
      if (r.ok && data.reply) {
        waiting.textContent = data.reply;
        history.push({ role: "model", text: data.reply });
      } else {
        waiting.className = "msg error";
        waiting.textContent = data.error || "O chat não respondeu agora. Tente de novo em instantes.";
        history.pop();
      }
    } catch {
      waiting.className = "msg error";
      waiting.textContent = "Sem conexão com o servidor do chat. Tente de novo em instantes.";
      history.pop();
    } finally {
      $("chat-send").disabled = false;
    }
  });
})();
