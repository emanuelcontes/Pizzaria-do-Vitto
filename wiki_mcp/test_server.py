"""Testa o servidor MCP da wiki como um cliente de verdade faria: inicia o servidor pelo terminal (stdio),
lista as ferramentas e chama cada uma.
As ferramentas que escrevem são testadas numa cópia temporária da wiki, para não alterar a wiki de verdade.
Uso: python wiki_mcp/test_server.py
"""
import asyncio
import os
import shutil
import sys
import tempfile
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

PROJECT_DIR = Path(__file__).resolve().parent.parent
SERVER = PROJECT_DIR / "wiki_mcp" / "server.py"
sys.path.insert(0, str(PROJECT_DIR / "scripts"))
import build_wiki_links as links  # noqa: E402


def text_of(result) -> str:
    return "\n".join(getattr(c, "text", "") for c in result.content)


async def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        wiki = Path(tmp) / "wiki"
        shutil.copytree(PROJECT_DIR / "wiki", wiki)
        await run_tests(wiki)


async def run_tests(wiki: Path) -> None:
    env = {**os.environ, "WIKI_DIR": str(wiki)}
    params = StdioServerParameters(command=sys.executable, args=[str(SERVER)], env=env)
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = sorted(t.name for t in (await session.list_tools()).tools)
            print("Ferramentas:", tools)

            index = text_of(await session.call_tool("read_index", {}))
            assert index.startswith("# Índice"), "read_index deve devolver o indice.md"
            print("read_index: ok,", len(index), "caracteres")

            pages = text_of(await session.call_tool("list_pages", {}))
            assert "grande-ideia" in pages
            print("list_pages: ok")

            page = text_of(await session.call_tool("read_page", {"name": "grande-ideia"}))
            assert page.startswith("# Grande Ideia")
            print("read_page: ok")

            missing = text_of(await session.call_tool("read_page", {"name": "nao-existe"}))
            assert "não existe" in missing
            unsafe = await session.call_tool("read_page", {"name": "../CLAUDE"})
            assert unsafe.is_error or "inválido" in text_of(unsafe), "nomes com caminho devem ser recusados"
            print("read_page com nome inexistente ou caminho perigoso: recusado")

            found = text_of(await session.call_tool("search_wiki", {"term": "grafico de pizza"}))
            assert "[[graficos-de-pizza-e-rosca]]" in found
            print("search_wiki (sem acento): ok")

            await test_writing_tools(session, wiki)
    print("Todos os testes do servidor MCP passaram.")


async def test_writing_tools(session: ClientSession, wiki: Path) -> None:
    page = wiki / "grande-ideia.md"
    original = links.page_body(page.read_text(encoding="utf-8"))
    note = {"name": "grande-ideia", "title": "Exemplo de teste", "kind": "exemplo",
            "text": "Texto de teste que cita [[publico]]."}
    reply = text_of(await session.call_tool("adicionar_nota_conceito", note))
    assert "adicionada" in reply, reply
    text = page.read_text(encoding="utf-8")
    assert text.startswith(original.rstrip()), "o conteúdo original deve continuar igual"
    assert text.index("## Notas e exemplos adicionados") < text.index("## Referenciado por")
    assert "Exemplo prático, fora do livro." in text
    print("adicionar_nota_conceito: nota no fim, antes de 'Referenciado por', original mantido")

    reply = text_of(await session.call_tool("adicionar_nota_conceito", {**note, "title": "Outra nota"}))
    assert page.read_text(encoding="utf-8").count("## Notas e exemplos adicionados") == 1
    print("adicionar_nota_conceito: segunda nota entra na mesma seção")

    bad = await session.call_tool("adicionar_nota_conceito", {**note, "text": "Cita [[nao-existe]]."})
    assert bad.is_error and "nao-existe" in text_of(bad)
    missing = text_of(await session.call_tool("adicionar_nota_conceito", {**note, "name": "nao-existe"}))
    assert "não existe" in missing
    print("adicionar_nota_conceito: recusa link quebrado e página inexistente")

    concept = {"name": "conceito-de-teste", "title": "Conceito de teste", "source": "fora do livro",
               "what_it_is": "Explicação.", "why_it_matters": "Motivo.", "example": "Exemplo.",
               "how_to_apply": ["Passo um."], "related": ["grande-ideia"], "summary": "um teste",
               "index_section": "Contexto"}
    reply = text_of(await session.call_tool("criar_conceito", concept))
    assert "criada" in reply and "Contexto" in reply, reply
    created = (wiki / "conceito-de-teste.md").read_text(encoding="utf-8")
    for header in ["# Conceito de teste", "## O que é", "## Por que importa", "## Exemplo prático",
                   "## Como aplicar", "## Conceitos relacionados", "## Referenciado por"]:
        assert header in created, header
    index = (wiki / "indice.md").read_text(encoding="utf-8")
    assert index.index("- [[conceito-de-teste]]: um teste") < index.index("## 3. Escolha do visual")
    assert "- [[conceito-de-teste]]" in page.read_text(encoding="utf-8"), "backlink na página citada"
    print("criar_conceito: página no padrão, registrada na seção pedida do índice, backlinks atualizados")

    other = {**concept, "name": "outro-teste", "index_section": "seção que não existe"}
    await session.call_tool("criar_conceito", other)
    index = (wiki / "indice.md").read_text(encoding="utf-8")
    assert index.index("## Conceitos adicionados depois") < index.index("## Trilha de Estudo Recomendada")
    assert "- [[outro-teste]]" in index
    print("criar_conceito: seção não encontrada vai para 'Conceitos adicionados depois'")

    again = text_of(await session.call_tool("criar_conceito", concept))
    assert "já existe" in again
    bad = await session.call_tool("criar_conceito", {**concept, "name": "mais-um", "related": ["nao-existe"]})
    assert bad.is_error and not (wiki / "mais-um.md").exists()
    print("criar_conceito: recusa página repetida e link quebrado")

    pages = links.concept_pages(wiki)
    assert not links.broken_links(pages, wiki), "a wiki de teste não pode ter links quebrados"
    print("Wiki de teste continua sem links quebrados")


if __name__ == "__main__":
    asyncio.run(main())
