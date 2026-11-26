"""Testa o servidor MCP da wiki como um cliente de verdade faria: inicia o servidor pelo terminal (stdio),
lista as ferramentas e chama cada uma.
Uso: python wiki_mcp/test_server.py
"""
import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER = Path(__file__).resolve().parent / "server.py"


def text_of(result) -> str:
    return "\n".join(getattr(c, "text", "") for c in result.content)


async def main() -> None:
    params = StdioServerParameters(command=sys.executable, args=[str(SERVER)])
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
    print("Todos os testes do servidor MCP passaram.")


if __name__ == "__main__":
    asyncio.run(main())
