"""A generic, multi-format corpus loader for the advanced-retrieval lesson.

The lesson is an "add your dataset" experiment: drop any mix of ``.pdf``, ``.md``,
``.txt``, and ``.csv`` files into a folder and this module turns them into a uniform
*parent / child* document model the retrievers and the evaluation harness can share.

Two ideas make the whole notebook hang together:

1.  **Parents vs. children.** A *parent* is a meaningful, human-sized unit of a source
    file (a PDF page, a markdown section, a text block, a CSV row). A *child* is a small
    chunk produced by splitting a parent — small enough to embed precisely. We search
    over children but can *recover* the parent for context.

2.  **Deterministic, stable ids.** Every parent gets an id like ``glossary::s3`` —
    ``{slugified source stem}::{kind}{ordinal}``. The ordinal is the 0-based position of
    the unit *within its file*, in load order. These ids never shift between runs (as long
    as the file's structure is unchanged), so a labelled evaluation set can reference them
    safely. Crucially, parent ids are independent of ``chunk_size`` — re-tuning chunking
    changes child ids, never parent ids, so your labels survive.

The single public entry point is :func:`load_corpus`.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from langchain_community.document_loaders import CSVLoader, PyPDFLoader, TextLoader
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

# Source file extensions we know how to ingest, grouped by the "kind" code that
# appears in every parent id. The kind code keeps ids readable and tells you at a
# glance what unit a piece of evidence came from.
_KIND_PAGE = "p"  # one parent per PDF page
_KIND_SECTION = "s"  # one parent per markdown heading section
_KIND_BLOCK = "b"  # one parent per blank-line-separated text block
_KIND_ROW = "r"  # one parent per CSV row

_MARKDOWN_SUFFIXES = {".md", ".markdown"}
_TEXT_SUFFIXES = {".txt"}
_PDF_SUFFIXES = {".pdf"}
_CSV_SUFFIXES = {".csv"}

SUPPORTED_SUFFIXES = (
    _MARKDOWN_SUFFIXES | _TEXT_SUFFIXES | _PDF_SUFFIXES | _CSV_SUFFIXES
)

# File stems we treat as folder instructions, never as corpus content.
_IGNORED_STEMS = {"readme"}

# Splits markdown on any heading line (``#`` .. ``######``) while keeping the heading
# text, so each section becomes its own parent.
_HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$", re.MULTILINE)


@dataclass(frozen=True, slots=True)
class ParentDoc:
    """One human-sized unit of a source file (page, section, block, or row)."""

    id: str
    text: str
    metadata: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class ChildChunk:
    """A small, embeddable chunk that points back at its parent for context."""

    id: str
    text: str
    parent_id: str
    metadata: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class EvalCase:
    """One reviewed retrieval eval case: a query and the parent ids that answer it."""

    id: str
    query: str
    relevant_evidence_ids: tuple[str, ...]
    tags: tuple[str, ...] = ()
    notes: str = ""


@dataclass(frozen=True, slots=True)
class CorpusIndex:
    """The loaded corpus in a form every retriever and the eval harness can share."""

    parents: tuple[ParentDoc, ...]
    children: tuple[ChildChunk, ...]
    parent_by_id: Mapping[str, ParentDoc]
    child_to_parent: Mapping[str, str]

    def evidence_ids(self) -> frozenset[str]:
        """Every valid parent id — use this to validate an evaluation set."""
        return frozenset(self.parent_by_id)

    def to_child_documents(self) -> list[Document]:
        """Children as LangChain ``Document``s (for the vector store and BM25).

        Each carries ``id`` and ``parent_id`` in metadata so a retrieved child can be
        scored against parent-level evidence or swapped for its parent.
        """
        return [
            Document(
                page_content=child.text,
                metadata={"id": child.id, "parent_id": child.parent_id, **dict(child.metadata)},
            )
            for child in self.children
        ]

    def to_parent_documents(self) -> list[Document]:
        """Parents as LangChain ``Document``s (used after parent recovery)."""
        return [
            Document(page_content=parent.text, metadata={"id": parent.id, **dict(parent.metadata)})
            for parent in self.parents
        ]

    def parent_preview(self, max_chars: int = 90) -> list[dict[str, str]]:
        """``id`` + a short snippet per parent — what you paste into eval labels."""
        rows: list[dict[str, str]] = []
        for parent in self.parents:
            snippet = " ".join(parent.text.split())[:max_chars]
            rows.append({"id": parent.id, "snippet": snippet})
        return rows


def _slug(value: str) -> str:
    """Lowercase, collapse non-alphanumerics to single underscores, trim them."""
    return re.sub(r"_+", "_", re.sub(r"[^a-z0-9]+", "_", value.lower())).strip("_")


def _make_parent_id(stem: str, kind: str, ordinal: int) -> str:
    return f"{_slug(stem)}::{kind}{ordinal}"


def _split_markdown_sections(text: str) -> list[tuple[str, str]]:
    """Split markdown into ``(heading, body-including-heading)`` sections.

    Any text before the first heading becomes a leading "preamble" section so no
    content is silently dropped.
    """
    matches = list(_HEADING_RE.finditer(text))
    if not matches:
        return [("", text.strip())] if text.strip() else []

    sections: list[tuple[str, str]] = []
    preamble = text[: matches[0].start()].strip()
    if preamble:
        sections.append(("(preamble)", preamble))

    for index, match in enumerate(matches):
        start = match.start()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        heading = match.group(2).strip()
        body = text[start:end].strip()
        if body:
            sections.append((heading, body))
    return sections


def _load_pdf(path: Path, stem: str) -> list[ParentDoc]:
    parents: list[ParentDoc] = []
    for ordinal, page in enumerate(PyPDFLoader(str(path)).load()):
        body = page.page_content.strip()
        if not body:
            continue
        parents.append(
            ParentDoc(
                id=_make_parent_id(stem, _KIND_PAGE, ordinal),
                text=body,
                metadata={"source": path.name, "kind": "page", "page": ordinal},
            )
        )
    return parents


def _load_markdown(path: Path, stem: str) -> list[ParentDoc]:
    raw = TextLoader(str(path), encoding="utf-8").load()[0].page_content
    parents: list[ParentDoc] = []
    for ordinal, (heading, body) in enumerate(_split_markdown_sections(raw)):
        parents.append(
            ParentDoc(
                id=_make_parent_id(stem, _KIND_SECTION, ordinal),
                text=body,
                metadata={"source": path.name, "kind": "section", "heading": heading},
            )
        )
    return parents


def _load_text(path: Path, stem: str) -> list[ParentDoc]:
    raw = TextLoader(str(path), encoding="utf-8").load()[0].page_content
    blocks = [block.strip() for block in re.split(r"\n\s*\n", raw) if block.strip()]
    return [
        ParentDoc(
            id=_make_parent_id(stem, _KIND_BLOCK, ordinal),
            text=block,
            metadata={"source": path.name, "kind": "block", "block": ordinal},
        )
        for ordinal, block in enumerate(blocks)
    ]


def _load_csv(path: Path, stem: str) -> list[ParentDoc]:
    parents: list[ParentDoc] = []
    for ordinal, row in enumerate(CSVLoader(str(path)).load()):
        body = row.page_content.strip()
        if not body:
            continue
        parents.append(
            ParentDoc(
                id=_make_parent_id(stem, _KIND_ROW, ordinal),
                text=body,
                metadata={"source": path.name, "kind": "row", "row": ordinal},
            )
        )
    return parents


def _load_source(path: Path) -> list[ParentDoc]:
    """Dispatch one file to the right loader based on its extension."""
    stem = path.stem
    suffix = path.suffix.lower()
    if suffix in _PDF_SUFFIXES:
        return _load_pdf(path, stem)
    if suffix in _MARKDOWN_SUFFIXES:
        return _load_markdown(path, stem)
    if suffix in _TEXT_SUFFIXES:
        return _load_text(path, stem)
    if suffix in _CSV_SUFFIXES:
        return _load_csv(path, stem)
    raise ValueError(f"Unsupported file type {suffix!r} for {path.name!r}.")


def load_corpus(
    corpus_dir: str | Path,
    *,
    chunk_size: int = 800,
    chunk_overlap: int = 120,
) -> CorpusIndex:
    """Load every supported file under ``corpus_dir`` into a parent/child index.

    Files are walked in sorted relative-path order and each file's units are numbered
    in load order, so parent ids are fully deterministic across runs. Children are
    produced with ``RecursiveCharacterTextSplitter`` and tagged ``{parent_id}#c{n}``.
    """
    corpus_path = Path(corpus_dir)
    if not corpus_path.is_dir():
        raise FileNotFoundError(f"Corpus directory not found: {corpus_path}")

    source_paths = sorted(
        (
            path
            for path in corpus_path.rglob("*")
            if path.suffix.lower() in SUPPORTED_SUFFIXES
            and path.stem.lower() not in _IGNORED_STEMS
        ),
        key=lambda path: path.relative_to(corpus_path).as_posix(),
    )
    if not source_paths:
        raise ValueError(
            f"No supported files ({', '.join(sorted(SUPPORTED_SUFFIXES))}) found in {corpus_path}."
        )

    parents: list[ParentDoc] = []
    for path in source_paths:
        parents.extend(_load_source(path))

    parent_ids = [parent.id for parent in parents]
    if len(set(parent_ids)) != len(parent_ids):
        duplicates = sorted({pid for pid in parent_ids if parent_ids.count(pid) > 1})
        raise ValueError(f"Parent ids must be unique; collisions: {duplicates}")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        add_start_index=True,
    )

    children: list[ChildChunk] = []
    for parent in parents:
        pieces = splitter.split_text(parent.text) or [parent.text]
        for child_ordinal, piece in enumerate(pieces):
            children.append(
                ChildChunk(
                    id=f"{parent.id}#c{child_ordinal}",
                    text=piece,
                    parent_id=parent.id,
                    metadata={**dict(parent.metadata), "parent_id": parent.id},
                )
            )

    return CorpusIndex(
        parents=tuple(parents),
        children=tuple(children),
        parent_by_id={parent.id: parent for parent in parents},
        child_to_parent={child.id: child.parent_id for child in children},
    )


def load_eval_cases(path: str | Path) -> list[Any]:
    """Read a JSONL evaluation set into ``EvalCase`` objects.

    Returns an empty list when the file is missing or blank, which the notebook treats
    as "run the qualitative side-by-side instead of scored metrics". Each line is a JSON
    object: ``{id, query, relevant_evidence_ids, tags?, notes?}``. Lists are coerced to
    tuples to satisfy the frozen ``EvalCase`` dataclass.
    """
    import json

    cases_path = Path(path)
    if not cases_path.exists():
        return []

    cases: list[EvalCase] = []
    for line in cases_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        record = json.loads(line)
        cases.append(
            EvalCase(
                id=record["id"],
                query=record["query"],
                relevant_evidence_ids=tuple(record["relevant_evidence_ids"]),
                tags=tuple(record.get("tags", ())),
                notes=record.get("notes", ""),
            )
        )
    return cases


def validate_eval_cases(cases: Sequence[Any], corpus: CorpusIndex) -> list[str]:
    """Return human-readable problems: evidence ids no case can match.

    An empty list means every referenced id exists in the corpus. The notebook prints
    the problems so a dataset swap that forgot to re-label fails loudly, not silently.
    """
    valid = corpus.evidence_ids()
    problems: list[str] = []
    for case in cases:
        missing = [eid for eid in case.relevant_evidence_ids if eid not in valid]
        if missing:
            problems.append(f"case {case.id!r}: unknown evidence ids {missing}")
    return problems
