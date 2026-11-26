"""Servidor MCP local da wiki (pasta wiki/).

Permite que o Claude Code (ou outro agente de IA no computador) consulte a base de conhecimento:
- read_index: lê o indice.md (o mapa da wiki);
- list_pages: lista as páginas de conceito existentes;
- read_page: abre uma página de conceito pelo nome (ex.: "grande-ideia");
- search_wiki: procura palavras dentro das páginas (sem diferenciar maiúsculas nem acentos).

Roda pelo terminal (stdio), só no computador do aluno. Não usa internet nem chave.
Registro no Claude Code: arquivo .mcp.json na raiz do projeto.
Uso manual (teste): python wiki_mcp/server.py
"""
import re
import unicodedata
from pathlib import Path

from mcp.server.mcpserver import MCPServer

WIKI_DIR = Path(__file__).resolve().parent.parent / "wiki"
INDEX_FILE = "indice.md"
SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")

server = MCPServer(
    name="wiki",
    title="Wiki Storytelling com Dados",
    instructions="Base de conhecimento em Markdown sobre o livro Storytelling com Dados (Knaflic). "
                 "Comece por read_index para ver os temas; abra páginas com read_page e siga os links "
                 "[[nome-do-conceito]]; use search_wiki para achar termos.",
)


def normalize(text: str) -> str:
    """Minúsculas e sem acentos, para a busca achar 'grafico' em 'Gráfico'."""
    return "".join(c for c in unicodedata.normalize("NFD", text.lower()) if unicodedata.category(c) != "Mn")


def page_path(name: str) -> Path:
    """Caminho seguro de uma página: só aceita nomes simples (letras minúsculas, números e hífens)."""
    name = name.strip().removesuffix(".md")
    if not SLUG.match(name):
        raise ValueError(f"Nome inválido: '{name}'. Use o formato nome-do-conceito (ex.: grande-ideia).")
    return WIKI_DIR / f"{name}.md"


def concept_names() -> list[str]:
    return sorted(p.stem for p in WIKI_DIR.glob("*.md") if p.name != INDEX_FILE)


@server.tool(description="Lê o indice.md, o mapa de todos os temas e conceitos da wiki, organizados por assunto.")
def read_index() -> str:
    return (WIKI_DIR / INDEX_FILE).read_text(encoding="utf-8")


@server.tool(description="Lista os nomes de todas as páginas de conceito da wiki (sem o indice.md).")
def list_pages() -> list[str]:
    return concept_names()


@server.tool(description="Abre e lê uma página de conceito pelo nome, no formato usado nos links "
                         "[[nome-do-conceito]] (ex.: 'grande-ideia', 'atributos-pre-atentivos').")
def read_page(name: str) -> str:
    path = page_path(name)
    if not path.exists():
        options = [n for n in concept_names() if normalize(name.strip()) in n]
        hint = f" Páginas parecidas: {', '.join(options[:8])}." if options else " Use list_pages para ver os nomes."
        return f"A página '{name}' não existe na wiki.{hint}"
    return path.read_text(encoding="utf-8")


@server.tool(description="Procura uma palavra ou expressão em todas as páginas da wiki (sem diferenciar "
                         "maiúsculas nem acentos). Devolve as páginas encontradas e as linhas onde o termo aparece.")
def search_wiki(term: str, max_results: int = 20) -> str:
    query = normalize(term.strip())
    if len(query) < 2:
        return "Escreva pelo menos 2 letras para pesquisar."
    results = []
    for path in sorted(WIKI_DIR.glob("*.md")):
        lines = [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if query in normalize(line)]
        if lines:
            results.append((path.stem, lines))
    if not results:
        return f"Nenhuma página contém '{term}'."
    results.sort(key=lambda r: -len(r[1]))
    out = [f"'{term}' aparece em {len(results)} página(s):"]
    for name, lines in results[:max(1, min(max_results, 50))]:
        out.append(f"\n[[{name}]] ({len(lines)} ocorrência(s))")
        out.extend(f"  - {line[:200]}" for line in lines[:3])
    return "\n".join(out)


if __name__ == "__main__":
    server.run("stdio")
