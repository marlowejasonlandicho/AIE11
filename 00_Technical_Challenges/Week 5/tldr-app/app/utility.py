"""Reusable helpers for retrieval, passage formatting, and answer generation."""

import json
from collections.abc import Mapping, Sequence
from typing import Any

from qdrant_client.models import FieldCondition, Filter, MatchValue, Range

from app.clients import COLLECTION, chat_model, embed, owned_by, qdrant, qdrant_vector_store
from app.retrievers import Passage

def load_user_query_data(query: str, n: int, deadline: float, user: str, file: str | None = None):
    vector = embed([query], deadline)[0]
    
    hits = qdrant().query_points(
        COLLECTION,
        query=vector,
        query_filter=owned_by(user, file),
        limit=n,
    ).points
    
    return hits

def load_documents(query: str, n: int, user: str, file: str | None = None):    
    retriever = qdrant_vector_store().as_retriever(
        search_type="similarity_score_threshold",
        search_kwargs={
            "k": n,
            "filter": owned_by(user, file),
            "score_threshold": 0.2
        },
    )

    return retriever.vectorstore.similarity_search_with_score(
                query,
                score_threshold=0.2,
                k=n
            )

def message_text(message: Any) -> str:
    content = message.content
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for part in content:
            if isinstance(part, str):
                parts.append(part)
            elif isinstance(part, dict) and isinstance(part.get("text"), str):
                parts.append(part["text"])
            else:
                raise TypeError("Chat model returned non-text content")
        return "".join(parts)
    raise TypeError("Chat model returned non-text content")


def ask_json(
    deadline: float | None,
    cap: float,
    system: str,
    messages: list[dict[str, Any]],
    retry: bool = True,
) -> dict[str, Any]:
    res = chat_model(deadline, cap, retry=retry).bind(
        response_format={"type": "json_object"}
    ).invoke([{"role": "system", "content": system}] + messages)
    return json.loads(message_text(res))

def retrieve(
    vector: list[float],
    user: str,
    n: int = 12,
    file: str | None = None,
) -> list[Passage]:
    hits = qdrant().query_points(
        COLLECTION,
        query=vector,
        query_filter=owned_by(user, file),
        limit=n,
    ).points

    return [
        Passage(
            id=hit.id,
            kind="book",
            file=hit.payload["file"],
            page=hit.payload["page"],
            label=hit.payload.get("label", ""),
            chapter=hit.payload.get("chapter", ""),
            text=hit.payload["text"],
            score=round(hit.score, 3),
        )
        for hit in hits
    ]


def read_pages(
    user: str,
    file: str,
    first: int,
    last: int,
    limit: int = 12,
) -> list[Passage]:
    page_range = Range(gte=first, lte=last)
    page_filter = Filter(
        should=[
            Filter(
                must=[
                    FieldCondition(key="owner", match=MatchValue(value=user)),
                    FieldCondition(key="file", match=MatchValue(value=file)),
                    FieldCondition(key="page", range=page_range),
                ],
            ),
            Filter(
                must=[
                    FieldCondition(key="metadata.owner", match=MatchValue(value=user)),
                    FieldCondition(key="metadata.file", match=MatchValue(value=file)),
                    FieldCondition(key="metadata.page", range=page_range),
                ],
            ),
        ],
    )
    points = qdrant().scroll(
        COLLECTION,
        scroll_filter=page_filter,
        limit=limit,
        with_payload=True,
        with_vectors=False,
    )[0]
    passages = [
        Passage(
            id=point.id,            
            kind="book",
            file=(point.payload.get("metadata") or point.payload)["file"],
            page=(point.payload.get("metadata") or point.payload)["page"],
            label=(point.payload.get("metadata") or point.payload).get("label", ""),
            chapter=(point.payload.get("metadata") or point.payload).get("chapter", ""),
            text=point.payload.get("text", point.payload.get("page_content", "")),
            score=0.0,
        )
        for point in points
    ]
    return sorted(passages, key=lambda passage: passage.page or 0)

def page_ref(passage: Passage) -> str:
    """The printed page label when known, else the position in the PDF file."""
    return f"p.{passage.label}" if passage.label else f"PDF page {passage.page}"


def where(passage: Passage) -> str:
    if passage.kind == "web":
        return f"web: {passage.file} ({passage.url})"
    if passage.chapter:
        return f"{passage.file}, {passage.chapter}, {page_ref(passage)}"
    return f"{passage.file}, {page_ref(passage)}"


def _context(sources: Sequence[Passage]) -> str:
    return "\n\n".join(f"[{i + 1}] {source.text}" for i, source in enumerate(sources))


def show_passage(pid: str, passage: Passage, n: int = 700) -> str:
    """How a passage looks to the agent. It's just formatting."""

    if passage.kind == "web":
        return f"[{pid}] web: {passage.file} ({passage.url})\n{passage.text[:n]}"

    head = " · ".join(
        value for value in (passage.file, passage.chapter, page_ref(passage)) if value
    )

    # Ex: [B2] manual.pdf · Chapter 1 · p. 5 (pdf_page 12) Here is the first 700 characters of the PDF...
    return f"[{pid}] {head} (pdf_page {passage.page})\n{passage.text[:n]}"


def add_passages(
    pool: dict[str, Passage],
    passages: Sequence[Passage],
    prefix: str,
) -> list[str]:
    """Adds passages to the pool (deduplicated) and returns their IDs."""

    passages_pool_index = {
        (passage.file, passage.page, passage.text[:80]): pid for pid, passage in pool.items()
    }

    ids = []
    for passage in passages:
        key = (passage.file, passage.page, passage.text[:80])
        if key not in passages_pool_index:
            passage_id = f"{prefix}{sum(1 for pool_id in pool if pool_id.startswith(prefix)) + 1}"
            pool[passage_id] = passage
            passages_pool_index[key] = passage_id
        ids.append(passages_pool_index[key])

    return ids


def finish_research(
    args: Mapping[str, Any],
    state: Mapping[str, Any],
    max_evidence: int,
) -> tuple[str, list[str] | None]:
    ids = [str(evidence).strip() for evidence in args.get("evidence", []) if isinstance(evidence, (str, int))]
    chosen = [passage_id for passage_id in dict.fromkeys(ids) if passage_id in state["pool"]][:max_evidence]
    if ids and not chosen:
        chosen = None
    question = str(args.get("question") or "").strip() or state["history"][-1]["content"]
    return question, chosen


def stop_research(state: Mapping[str, Any], reason: str | None = None) -> dict[str, Any]:
    """Stop research and use the first retrieved passages if the agent did not select any."""

    return {
        "continue_research": False,
        "sources": list(state["pool"].values())[:6],
        "question": state.get("question") or state["history"][-1]["content"],
        "steps": [reason] if reason else [],
    }
