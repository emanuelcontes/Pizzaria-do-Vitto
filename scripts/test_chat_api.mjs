// Etapa 5: testa a função api/chat.js com uma IA simulada (sem chave real e sem internet).
// Confere o formato da resposta, os erros e os limites. O teste com a IA de verdade só é possível na Etapa 7.
// Uso: node scripts/test_chat_api.mjs

import assert from "node:assert/strict";

process.env.VERCEL_URL = "teste.vercel.app";
process.env.ALLOWED_ORIGINS = "http://localhost:3000";
process.env.GEMINI_API_KEY = "chave-falsa-so-para-teste";

const { default: handler, LIMITS, resetRateLimit } = await import("../api/chat.js");

let lastUpstream = null;
let upstreamMode = "ok";
globalThis.fetch = async (url, options) => {
  lastUpstream = { url, options, body: JSON.parse(options.body) };
  if (upstreamMode === "quota") return { status: 429, ok: false, json: async () => ({}) };
  if (upstreamMode === "error") return { status: 500, ok: false, json: async () => ({}) };
  if (upstreamMode === "throw") throw new Error("rede fora do ar");
  return {
    status: 200,
    ok: true,
    json: async () => ({ candidates: [{ content: { parts: [{ text: "Resposta " }, { text: "simulada." }] } }] }),
  };
};

function call({ method = "POST", origin = "https://teste.vercel.app", body, ip = "1.1.1.1" } = {}) {
  return new Promise((resolve) => {
    const res = {
      headers: {},
      statusCode: 200,
      setHeader(k, v) { this.headers[k] = v; },
      status(code) { this.statusCode = code; return this; },
      json(data) { resolve({ status: this.statusCode, data, headers: this.headers }); return this; },
    };
    handler({ method, headers: { origin, "x-forwarded-for": ip }, body }, res);
  });
}

const ask = (text) => ({ messages: [{ role: "user", text }] });
const results = [];
async function test(name, fn) {
  resetRateLimit();
  upstreamMode = "ok";
  await fn();
  results.push(name);
}

await test("GET é recusado (405)", async () => {
  const r = await call({ method: "GET" });
  assert.equal(r.status, 405);
});

await test("origem de outro site é recusada (403)", async () => {
  const r = await call({ origin: "https://site-estranho.com", body: ask("Oi") });
  assert.equal(r.status, 403);
  const r2 = await call({ origin: "", body: ask("Oi") });
  assert.equal(r2.status, 403);
});

await test("origem extra configurada é aceita", async () => {
  const r = await call({ origin: "http://localhost:3000", body: ask("Qual a pizza mais vendida?") });
  assert.equal(r.status, 200);
});

await test("pergunta vazia ou corpo inválido (400)", async () => {
  assert.equal((await call({ body: ask("   ") })).status, 400);
  assert.equal((await call({ body: "isto não é JSON" })).status, 400);
  assert.equal((await call({ body: { messages: [{ role: "model", text: "Oi" }] } })).status, 400);
});

await test("pergunta longa demais (400)", async () => {
  const r = await call({ body: ask("a".repeat(LIMITS.maxMessageChars + 1)) });
  assert.equal(r.status, 400);
});

await test("resposta normal: formato { reply } e pedido certo à IA", async () => {
  const r = await call({ body: JSON.stringify(ask("Qual o ticket médio?")) });
  assert.equal(r.status, 200);
  assert.deepEqual(r.data, { reply: "Resposta simulada." });
  assert.equal(r.headers["Cache-Control"], "no-store");
  assert.ok(lastUpstream.url.endsWith("/gemini-3.5-flash-lite:generateContent"));
  assert.ok(!lastUpstream.url.includes("chave-falsa"), "a chave não pode ir no endereço");
  assert.equal(lastUpstream.options.headers["x-goog-api-key"], "chave-falsa-so-para-teste");
  assert.equal(lastUpstream.body.generationConfig.maxOutputTokens, LIMITS.maxOutputTokens);
  assert.ok(lastUpstream.body.systemInstruction.parts[0].text.includes('"sabores"'), "o contexto vai junto");
  assert.ok(!JSON.stringify(r.data).includes("chave-falsa"), "a resposta não pode conter a chave");
});

await test("só as últimas mensagens da conversa são enviadas", async () => {
  const messages = Array.from({ length: 10 }, (_, i) => ({ role: i % 2 ? "model" : "user", text: `m${i}` }));
  messages.push({ role: "user", text: "última" });
  await call({ body: { messages } });
  assert.ok(lastUpstream.body.contents.length <= LIMITS.maxHistory);
  assert.equal(lastUpstream.body.contents[0].role, "user", "a conversa enviada começa pelo usuário");
  assert.equal(lastUpstream.body.contents.at(-1).parts[0].text, "última");
});

await test("limite por visitante (429 depois de N perguntas)", async () => {
  for (let i = 0; i < LIMITS.requestsPerWindow; i++) {
    assert.equal((await call({ body: ask("Oi"), ip: "2.2.2.2" })).status, 200);
  }
  assert.equal((await call({ body: ask("Oi"), ip: "2.2.2.2" })).status, 429);
  assert.equal((await call({ body: ask("Oi"), ip: "3.3.3.3" })).status, 200, "outro visitante continua");
});

await test("cota da IA esgotada vira mensagem amigável (429)", async () => {
  upstreamMode = "quota";
  const r = await call({ body: ask("Oi") });
  assert.equal(r.status, 429);
  assert.match(r.data.error, /cota gratuita/);
});

await test("erro ou queda da IA vira 502 amigável", async () => {
  upstreamMode = "error";
  assert.equal((await call({ body: ask("Oi") })).status, 502);
  upstreamMode = "throw";
  assert.equal((await call({ body: ask("Oi") })).status, 502);
});

await test("sem chave configurada (503)", async () => {
  const saved = process.env.GEMINI_API_KEY;
  delete process.env.GEMINI_API_KEY;
  const r = await call({ body: ask("Oi") });
  process.env.GEMINI_API_KEY = saved;
  assert.equal(r.status, 503);
});

console.log(`${results.length} testes passaram:`);
for (const name of results) console.log(`  ok - ${name}`);
