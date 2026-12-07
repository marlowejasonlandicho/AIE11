"""The shared wellness corpus, loaded into chunks.  ✅ GIVEN.

Each ``.md`` file in ``data/corpus/`` is one source document (sleep, nutrition,
a glossary, two exercise guides, stress). We split each into overlapping chunks
and key every chunk by its ``source`` (the filename stem) - that ``source`` is
the unit the eval set labels as relevant, so it survives re-chunking.

This is the Session 8 parent/child idea, trimmed: search the small chunks, score
by the ``source`` they came from. You should not need to edit this file.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass
class Document:
    """One retrievable chunk."""

    id: str          # e.g. "sleep#2"
    text: str
    source: str      # the filename stem, e.g. "sleep"


def _chunk(text: str, size: int = 700, overlap: int = 120) -> list[str]:
    """Greedy paragraph packing into ~size-char chunks with a little overlap."""
    paras = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks, buf = [], ""
    for p in paras:
        if buf and len(buf) + len(p) > size:
            chunks.append(buf)
            buf = buf[-overlap:] + "\n\n" + p
        else:
            buf = f"{buf}\n\n{p}" if buf else p
    if buf:
        chunks.append(buf)
    return chunks


def load_corpus(data_dir: str | Path = "data/corpus") -> list[Document]:
    """Load every ``.md`` file in ``data_dir`` into a flat list of chunks.

    Returns one ``Document`` per chunk, with ``source`` set to the file stem.
    """
    root = Path(data_dir)
    files = sorted(root.glob("*.md"))
    if not files:
        raise FileNotFoundError(f"No .md files found in {root.absolute()}")
    docs: list[Document] = []
    for f in files:
        for i, chunk in enumerate(_chunk(f.read_text(encoding="utf-8"))):
            docs.append(Document(id=f"{f.stem}#{i}", text=chunk, source=f.stem))
    return docs
