"""Servidor MCP local da wiki (pasta wiki/).

Permite que o Claude Code (ou outro agente de IA no computador) consulte a base de conhecimento:
- read_index: lê o indice.md (o mapa da wiki);
- list_pages: lista as páginas de conceito existentes;
- read_page: abre uma página de conceito pelo nome (ex.: "grande-ideia");
- search_wiki: procura palavras dentro das páginas (sem diferenciar maiúsculas nem acentos);
- adicionar_nota_conceito: acrescenta um exemplo, uma atualização ou uma nota de aula no fim de uma página,
  sem apagar o conteúdo original;
- criar_conceito: cria uma página nova no padrão da wiki e a registra no indice.md.

As duas últimas ferramentas escrevem na wiki. Depois de cada escrita, a seção "## Referenciado por" das
páginas e a lista de conceitos centrais do índice são recalculadas (funções de scripts/build_wiki_links.py).

Roda pelo terminal (stdio), só no computador do aluno. Não usa internet nem chave.
Registro no Claude Code: arquivo .mcp.json na raiz do projeto.
Uso manual (teste): python wiki_mcp/server.py
"""
import os
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_DIR / "scripts"))
import build_wiki_links as links  # noqa: E402  (precisa do caminho acima)

# A variável de ambiente WIKI_DIR só é usada nos testes, para não alterar a wiki de verdade.
WIKI_DIR = Path(os.environ.get("WIKI_DIR", PROJECT_DIR / "wiki")).resolve()
INDEX_FILE = "indice.md"
SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
NOTES_HEADER = "## Notas e exemplos adicionados"
NOTE_KINDS = {"exemplo": "Exemplo prático", "atualizacao": "Atualização", "nota-de-aula": "Nota de aula"}
ADDED_SECTION = "## Conceitos adicionados depois"
TRAIL_HEADER = "## Trilha de Estudo Recomendada"
MAX_TEXT = 3000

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
        raise ToolError(f"Nome inválido: '{name}'. Use o formato nome-do-conceito (ex.: grande-ideia).")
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


def clean_text(text: str, field: str, limit: int = MAX_TEXT, one_line: bool = False) -> str:
    text = text.replace("\r\n", "\n").strip()
    if one_line:
        text = " ".join(text.split())
    if not text:
        raise ToolError(f"O campo '{field}' está vazio.")
    if len(text) > limit:
        raise ToolError(f"O campo '{field}' tem {len(text)} caracteres; o máximo é {limit}.")
    if re.search(r"^#{1,2} ", text, flags=re.M):
        raise ToolError(f"O campo '{field}' não pode ter títulos com # ou ##; use ### se precisar.")
    return text


def check_links(text: str) -> None:
    """Recusa links [[...]] para páginas que não existem, para a wiki não ganhar links quebrados."""
    missing = sorted(set(links.LINK.findall(text)) - set(links.concept_pages(WIKI_DIR)))
    if missing:
        raise ToolError(f"Estas páginas não existem na wiki: {', '.join(missing)}. "
                         "Crie-as antes com criar_conceito ou tire os links.")


def refresh_links() -> None:
    pages = links.concept_pages(WIKI_DIR)
    links.update_backlinks(pages)
    links.update_index_central(pages, WIKI_DIR)


@server.tool(description="Acrescenta um exemplo prático, uma atualização ou uma nota de aula no fim de uma página "
                         "de conceito existente, sem apagar nada. A nota entra na seção 'Notas e exemplos "
                         "adicionados', antes de 'Referenciado por', com a data. Parâmetros: name (ex.: "
                         "'grande-ideia'); title (título curto da nota); text (conteúdo em Markdown, até 3.000 "
                         "caracteres; links [[...]] só para páginas que existem); kind ('exemplo', 'atualizacao' ou "
                         "'nota-de-aula'); outside_book (true quando o conteúdo não vem do livro: a nota é marcada "
                         "'fora do livro').")
def adicionar_nota_conceito(name: str, title: str, text: str, kind: str = "exemplo",
                            outside_book: bool = True) -> str:
    path = page_path(name)
    if not path.exists():
        return f"A página '{name}' não existe. Use list_pages para ver os nomes ou criar_conceito para criar."
    if kind not in NOTE_KINDS:
        raise ToolError(f"Tipo inválido: '{kind}'. Use um destes: {', '.join(NOTE_KINDS)}.")
    title = clean_text(title, "title", 120, one_line=True)
    text = clean_text(text, "text")
    check_links(text)

    body = links.page_body(path.read_text(encoding="utf-8"))
    label = NOTE_KINDS[kind] + (", fora do livro" if outside_book else "")
    if NOTES_HEADER not in body:
        body += f"\n{NOTES_HEADER}\n"
    note = f"### {title}\n*{label}. Adicionado em {date.today():%d/%m/%Y}.*\n\n{text}\n"
    path.write_text(f"{body}\n{note}", encoding="utf-8")
    refresh_links()
    return f"Nota '{title}' adicionada ao fim de [[{path.stem}]] ({label}). O conteúdo original foi mantido."


@server.tool(description="Cria uma página de conceito nova no padrão da wiki (fonte, O que é, Por que importa, "
                         "Exemplo prático, Como aplicar, Conceitos relacionados e Referenciado por) e a registra no "
                         "indice.md. Parâmetros: name (nome-do-conceito: letras minúsculas sem acento, números e "
                         "hífens); title; source (de onde vem o conteúdo, ex.: 'capítulo 4' ou 'fora do livro'); "
                         "what_it_is; why_it_matters; example; how_to_apply (lista de passos); related (lista de "
                         "nomes de páginas existentes); summary (descrição curta para o índice); index_section "
                         "(parte do título de uma seção do índice, ex.: 'Focar a atenção'; se vazio ou não "
                         "encontrado, a página entra em 'Conceitos adicionados depois').")
def criar_conceito(name: str, title: str, source: str, what_it_is: str, why_it_matters: str, example: str,
                   how_to_apply: list[str], related: list[str], summary: str, index_section: str = "") -> str:
    path = page_path(name)
    if path.exists():
        return f"A página '{path.stem}' já existe. Use adicionar_nota_conceito para acrescentar conteúdo."
    title = clean_text(title, "title", 120, one_line=True)
    source = clean_text(source, "source", 200, one_line=True)
    summary = clean_text(summary, "summary", 200, one_line=True)
    what_it_is = clean_text(what_it_is, "what_it_is")
    why_it_matters = clean_text(why_it_matters, "why_it_matters")
    example = clean_text(example, "example")
    steps = [clean_text(s, "how_to_apply", 400, one_line=True) for s in how_to_apply]
    related = [r.strip().removesuffix(".md") for r in related if r.strip()]
    if not steps or not related:
        raise ToolError("Informe pelo menos um passo em how_to_apply e uma página em related.")
    check_links(" ".join([what_it_is, why_it_matters, example, *steps, *(f"[[{r}]]" for r in related)]))

    if "fora do livro" in source.lower():
        source_line = f"> **Fonte:** {source}. Página criada depois, com a ferramenta criar_conceito."
    else:
        source_line = (f"> **Fonte:** Cole Nussbaumer Knaflic, *Storytelling com Dados* (Alta Books), {source}. "
                       "Texto em palavras próprias.")
    page = "\n".join([
        f"# {title}", "", source_line, "",
        "## O que é", what_it_is, "",
        "## Por que importa", why_it_matters, "",
        "## Exemplo prático", example, "",
        "## Como aplicar", *(f"- {s}" for s in steps), "",
        "## Conceitos relacionados", *(f"- [[{r}]]" for r in related), "",
    ])
    path.write_text(page, encoding="utf-8")
    section = register_in_index(path.stem, summary, index_section)
    refresh_links()
    return f"Página [[{path.stem}]] criada e registrada no indice.md, na seção '{section}'."


def register_in_index(name: str, summary: str, index_section: str) -> str:
    """Põe '- [[name]]: summary' no fim da seção pedida do índice ou numa seção própria, antes da trilha."""
    index = WIKI_DIR / INDEX_FILE
    lines = index.read_text(encoding="utf-8").splitlines()
    wanted = normalize(index_section.strip())
    fixed = {"## Conceitos centrais", TRAIL_HEADER, "## Fonte"}
    start = next((i for i, line in enumerate(lines) if wanted and line.startswith("## ")
                  and line not in fixed and wanted in normalize(line)), None)
    if start is None:
        if ADDED_SECTION not in lines:
            trail = lines.index(TRAIL_HEADER) if TRAIL_HEADER in lines else len(lines)
            lines[trail:trail] = [ADDED_SECTION, ""]
        start = lines.index(ADDED_SECTION)
    # A seção termina no próximo título (## ou ###), para não entrar numa subseção como "O que evitar".
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("#")), len(lines))
    items = [i for i in range(start, end) if lines[i].startswith("- ")]
    lines.insert(items[-1] + 1 if items else start + 1, f"- [[{name}]]: {summary}")
    index.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return lines[start].removeprefix("## ")


if __name__ == "__main__":
    server.run("stdio")
