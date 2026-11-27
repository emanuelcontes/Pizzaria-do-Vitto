# Pizzaria do Vitto: análise de dados com IA

Trabalho de pontos extras da disciplina de uso de IA. A Pizzaria do Vitto é fictícia, e os dados foram fornecidos pelo professor.

O site reúne: relatório estatístico, slides, dashboard com previsão por série temporal e chat com IA, uma wiki (LLM-Wiki) sobre o livro *Storytelling com Dados* e um guia em PDF explicando como tudo foi feito.

## Duas versões do mesmo site

As duas saem deste mesmo repositório.

| | GitHub Pages | Vercel |
|---|---|---|
| Para que serve | versão demonstrativa | versão final |
| Relatório, slides, dashboard e wiki | sim | sim |
| Chat com IA | modo demonstração: perguntas e respostas de exemplo já calculadas, com link para a versão final | funciona de verdade, pela função `api/chat.js` |
| Chave da IA | não existe | só no painel da Vercel, na variável de ambiente `GEMINI_API_KEY` |

- Endereço no GitHub Pages: https://emanuelcontes.github.io/Pizzaria-do-Vitto/
- Endereço na Vercel: (preencher depois da publicação)

O chat decide o modo pelo endereço da página (veja `assets/site_config.js`): só nos endereços `.vercel.app` ele chama a IA.

## Publicação

- **GitHub Pages:** Settings, Pages, branch `main`, pasta raiz (`/`). O arquivo `.nojekyll` faz o GitHub servir os arquivos como estão (necessário para a wiki ler os `.md`).
- **Vercel:** importar o repositório com as opções padrão (sem comando de build). O `vercel.json` inclui `outputs/chat_context.json` na função do chat. Depois, criar a variável de ambiente `GEMINI_API_KEY` e publicar de novo.

## Como refazer os números

Os números de todas as entregas vêm de scripts Python em `scripts/`, que leem `data/dados_do_vitto.csv` e gravam os resultados em `outputs/`. Relatório, slides, dashboard e chat leem os mesmos arquivos de `outputs/`. O diário completo está em `docs/work_log.md`, e os prompts usados, em `prompts.md`.

Testes do chat (com uma IA simulada, sem chave): `npm run test:chat`.

## Direitos autorais

O PDF do livro usado na wiki não está neste repositório (a pasta `source_books/` é ignorada pelo git). As páginas da wiki são explicações em palavras próprias, com indicação do capítulo.
