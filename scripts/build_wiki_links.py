"""Confere e atualiza as conexões da wiki (pasta wiki/).

O que faz:
1. procura links [[nome-do-conceito]] que apontam para páginas inexistentes (links quebrados);
2. reescreve, no fim de cada página de conceito, a seção "## Referenciado por" (backlinks),
   com as outras páginas de conceito que citam aquela página;
3. atualiza, no indice.md, o bloco "Conceitos centrais" (os mais conectados).

Pode ser rodado quantas vezes for preciso: a seção de backlinks e o bloco do índice são sempre
recalculados do zero. Tudo o que vem antes de "## Referenciado por" (inclusive notas adicionadas
pela ferramenta adicionar_nota_conceito) é mantido.

Uso: python scripts/build_wiki_links.py
"""
import re
import sys
from pathlib import Path

WIKI_DIR = Path(__file__).resolve().parent.parent / "wiki"
INDEX_FILE = "indice.md"
BACKLINKS_HEADER = "## Referenciado por"
LINK = re.compile(r"\[\[([^\]]+)\]\]")
CENTRAL_START = "<!-- conceitos-centrais:inicio -->"
CENTRAL_END = "<!-- conceitos-centrais:fim -->"
CENTRAL_COUNT = 10


def concept_pages(wiki_dir: Path = WIKI_DIR) -> dict[str, Path]:
    return {p.stem: p for p in sorted(wiki_dir.glob("*.md")) if p.name != INDEX_FILE}


def page_body(text: str) -> str:
    """Conteúdo da página sem a seção de backlinks (que fica sempre no fim)."""
    pos = text.find("\n" + BACKLINKS_HEADER)
    return (text if pos == -1 else text[:pos]).rstrip() + "\n"


def page_title(text: str, fallback: str) -> str:
    first = text.splitlines()[0] if text else ""
    return first.removeprefix("# ").strip() if first.startswith("# ") else fallback


def outgoing_links(pages: dict[str, Path]) -> dict[str, set[str]]:
    """Para cada página, os conceitos que ela cita (sem contar a própria seção de backlinks)."""
    return {name: set(LINK.findall(page_body(path.read_text(encoding="utf-8")))) - {name}
            for name, path in pages.items()}


def broken_links(pages: dict[str, Path], wiki_dir: Path = WIKI_DIR) -> list[tuple[str, str]]:
    found = []
    for path in [*pages.values(), wiki_dir / INDEX_FILE]:
        for target in sorted(set(LINK.findall(path.read_text(encoding="utf-8")))):
            if target not in pages:
                found.append((path.stem, target))
    return found


def update_backlinks(pages: dict[str, Path]) -> dict[str, set[str]]:
    links = outgoing_links(pages)
    backlinks = {name: {src for src, targets in links.items() if name in targets} for name in pages}
    for name, path in pages.items():
        body = page_body(path.read_text(encoding="utf-8"))
        sources = sorted(backlinks[name])
        lines = [f"- [[{src}]]" for src in sources] or ["- Nenhuma outra página cita este conceito ainda."]
        path.write_text(f"{body}\n{BACKLINKS_HEADER}\n" + "\n".join(lines) + "\n", encoding="utf-8")
    return backlinks


def central_concepts(pages: dict[str, Path]) -> list[tuple[str, int, int]]:
    """Ordena pelo número de páginas que citam o conceito; desempata pelo total de conexões."""
    links = outgoing_links(pages)
    stats = []
    for name in pages:
        incoming = sum(name in targets for targets in links.values())
        stats.append((name, incoming, len(links[name] | {s for s, t in links.items() if name in t})))
    return sorted(stats, key=lambda s: (-s[1], -s[2], s[0]))


def update_index_central(pages: dict[str, Path], wiki_dir: Path = WIKI_DIR) -> list[tuple[str, int, int]]:
    ranking = central_concepts(pages)[:CENTRAL_COUNT]
    rows = [f"{i}. [[{name}]]: citado por {incoming} páginas ({total} conexões no total)"
            for i, (name, incoming, total) in enumerate(ranking, start=1)]
    block = f"{CENTRAL_START}\n" + "\n".join(rows) + f"\n{CENTRAL_END}"
    index = wiki_dir / INDEX_FILE
    text = index.read_text(encoding="utf-8")
    if CENTRAL_START not in text:
        raise ValueError(f"O indice.md não tem o marcador {CENTRAL_START}.")
    text = re.sub(re.escape(CENTRAL_START) + ".*?" + re.escape(CENTRAL_END), lambda _: block, text, flags=re.S)
    index.write_text(text, encoding="utf-8")
    return ranking


def main() -> None:
    pages = concept_pages()
    broken = broken_links(pages)
    if broken:
        for source, target in broken:
            print(f"Link quebrado: [[{target}]] em {source}.md")
        sys.exit(1)
    backlinks = update_backlinks(pages)
    ranking = update_index_central(pages)
    orphans = [n for n, b in backlinks.items() if not b]
    print(f"{len(pages)} páginas de conceito, nenhum link quebrado.")
    print(f"Páginas sem nenhuma citação: {', '.join(orphans) or 'nenhuma'}.")
    print("Conceitos centrais:", ", ".join(f"{n} ({i})" for n, i, _ in ranking))


if __name__ == "__main__":
    main()
