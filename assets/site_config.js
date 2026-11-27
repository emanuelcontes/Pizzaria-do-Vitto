// Configuração do site, igual nas duas versões (GitHub Pages e Vercel).
window.SITE_CONFIG = {
  // Endereço da versão final, na Vercel.
  finalSiteUrl: "https://pizzaria-do-vitto.vercel.app/",
  // Endereços em que o chat consulta a IA de verdade. Em qualquer outro endereço
  // (GitHub Pages ou o próprio computador), o chat fica em modo demonstração e não chama nenhuma IA.
  liveChatHostSuffixes: [".vercel.app"],
};
