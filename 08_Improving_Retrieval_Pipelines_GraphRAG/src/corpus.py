"""Load the EU AI Act and turn it into the two unit types the demo needs:

  - `parse_sections` → one unit per Article / Annex (the structural backbone the
    knowledge-graph extractors work over).
  - `semantic_chunks` → embedding-based semantic chunks (the *best-practice*
    chunking the traditional-RAG baseline retrieves over). Sentences are merged
    until the topic shifts — a similarity drop past a percentile breakpoint — and
    never across an Article boundary.

Both read the same shared corpus at ../data/eu_ai_act.md, so the two systems are
compared on identical source text.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .embed import embed_texts, corpus_key

_CORPUS = Path(__file__).resolve().parents[1] / "data" / "eu_ai_act.md"


@dataclass
class Section:
    id: str        # "Article 5", "Annex III"
    title: str
    text: str
    kind: str      # "article" | "annex" | "other"


@dataclass
class Chunk:
    id: str
    text: str
    section_id: str


def load_corpus() -> str:
    return _CORPUS.read_text(encoding="utf-8")


_HEADER = re.compile(r"^(#{1,3})\s+(.*)$")


def parse_sections(text: str | None = None) -> list[Section]:
    """Split into Article / Annex units by markdown header."""
    text = text or load_corpus()
    lines = text.splitlines()
    sections: list[Section] = []
    cur_id, cur_title, cur_kind, buf = None, "", "other", []

    def flush():
        if cur_id and buf:
            sections.append(Section(cur_id, cur_title, "\n".join(buf).strip(), cur_kind))

    for line in lines:
        m = _HEADER.match(line)
        head = m.group(2).strip() if m else ""
        if m and (head.startswith("Article ") or head.startswith("Annex ")):
            flush()
            buf = []
            if head.startswith("Article "):
                cur_id = "Article " + head.split()[1].rstrip("—-").strip()
                cur_kind = "article"
            else:
                cur_id = "Annex " + head.split()[1].rstrip("—-").strip()
                cur_kind = "annex"
            cur_title = head
        else:
            buf.append(line)
    flush()
    return sections


# --------------------------------------------------------------------------- #
# Semantic chunking
# --------------------------------------------------------------------------- #
_SENT = re.compile(r"(?<=[.;:])\s+(?=[A-Z0-9('\"])|\n+")


def _sentences(text: str) -> list[str]:
    parts = [s.strip() for s in _SENT.split(text) if s and s.strip()]
    # drop pure punctuation / very short fragments, but keep list markers attached
    return [p for p in parts if len(p) >= 3]


def semantic_chunks(sections: list[Section] | None = None, *,
                    percentile: int = 25, max_chars: int = 1200,
                    min_chars: int = 200) -> list[Chunk]:
    """Sentence-level semantic chunking, kept within Article boundaries.

    A new chunk starts when consecutive-sentence similarity drops below the given
    percentile of all such similarities (a topic shift), or the chunk would exceed
    max_chars. Tiny trailing chunks are merged forward to respect min_chars.
    """
    sections = sections or parse_sections()
    # Flatten to (sentence, section_id), remembering boundaries.
    sents, owners = [], []
    for s in sections:
        for sent in _sentences(s.text):
            sents.append(sent)
            owners.append(s.id)
    if not sents:
        return []

    vecs = embed_texts(sents, cache_key=corpus_key("sent", sents))
    sims = np.sum(vecs[:-1] * vecs[1:], axis=1)              # cosine of consecutive (normalized)
    thresh = float(np.percentile(sims, percentile)) if len(sims) else 0.0

    chunks: list[Chunk] = []
    cur, cur_owner, n = [], owners[0], 0
    for i, sent in enumerate(sents):
        boundary = (owners[i] != cur_owner)
        too_big = (sum(len(x) for x in cur) + len(sent) > max_chars)
        topic_shift = (i > 0 and sims[i - 1] < thresh)
        if cur and (boundary or too_big or topic_shift):
            chunks.append(Chunk(f"c{n}", " ".join(cur), cur_owner)); n += 1
            cur, cur_owner = [], owners[i]
        cur.append(sent)
        cur_owner = owners[i] if not cur[:-1] else cur_owner
    if cur:
        chunks.append(Chunk(f"c{n}", " ".join(cur), cur_owner))

    # Merge sub-min chunks forward where they share a section.
    merged: list[Chunk] = []
    for ch in chunks:
        if merged and len(merged[-1].text) < min_chars and merged[-1].section_id == ch.section_id:
            merged[-1] = Chunk(merged[-1].id, merged[-1].text + " " + ch.text, ch.section_id)
        else:
            merged.append(ch)
    for k, ch in enumerate(merged):
        ch.id = f"c{k}"
    return merged
