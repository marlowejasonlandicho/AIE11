"""Shared models and settings: LangChain OpenAI, Qdrant, Tavily, and request timeouts."""
import asyncio
import os
import time
from collections.abc import Iterable

from langchain_tavily import TavilySearch
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_qdrant import QdrantVectorStore, RetrievalMode
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance, FieldCondition, Filter, IntegerIndexParams, IntegerIndexType, KeywordIndexParams, KeywordIndexType,
    MatchValue, VectorParams,
)

from app.telemetry import record_embedding_usage, record_tavily_request

COLLECTION = os.getenv("QDRANT_COLLECTION", "books")
EMBED_MODEL = "text-embedding-3-small"  # 1536 dims
CHAT_MODEL = os.getenv("CHAT_MODEL", "gpt-5.4-mini")

_qdrant = None
_web = None
_qdrant_vector_store = None


class RequestTrackedOpenAIEmbeddings(OpenAIEmbeddings):
    def _tokenize(
        self,
        texts: list[str],
        chunk_size: int,
    ) -> tuple[Iterable[int], list[list[int] | str], list[int], list[int]]:
        tokenized = super()._tokenize(texts, chunk_size)
        # Count at the tokenizer hook so each embedding request is tokenized only once.
        record_embedding_usage(self.model, sum(tokenized[3]))
        return tokenized


def left(deadline):
    """Seconds until the deadline; unlimited when there is no deadline."""
    
    return float("inf") if deadline is None else deadline - time.monotonic()


def call_timeout(deadline, cap):
    """Per-request timeout: never longer than `cap`, never past the deadline."""

    return max(1.0, min(cap, left(deadline)))


def chat_model(deadline: float | None, cap: float, retry: bool = True) -> ChatOpenAI:
    """Create a chat model with a timeout and retry policy bounded by the request deadline."""

    t = call_timeout(deadline, cap)
    max_retries = 1 if retry and left(deadline) > 2 * t + 2 else 0
    return ChatOpenAI(model=CHAT_MODEL, 
                        timeout=t, 
                        max_retries=max_retries,  
                        temperature=0,          # works because default reasoning_effort is "none"
                        reasoning_effort="none",
                        verbosity="low")


def embedding_model(deadline: float | None, cap: float, retry: bool = True) -> OpenAIEmbeddings:
    """Create an embedding model with a timeout and retry policy bounded by the request deadline."""

    t = call_timeout(deadline, cap)
    max_retries = 1 if retry and left(deadline) > 2 * t + 2 else 0
    return RequestTrackedOpenAIEmbeddings(model=EMBED_MODEL, timeout=t, max_retries=max_retries)


def qdrant():
    global _qdrant
    if _qdrant is None:
        _qdrant = QdrantClient(url=os.environ["QDRANT_URL"], api_key=os.environ["QDRANT_API_KEY"])

        if not _qdrant.collection_exists(COLLECTION):
            _qdrant.create_collection(COLLECTION, vectors_config=VectorParams(size=1536, distance=Distance.COSINE))
        # Every search filters by owner. A tenant index keeps that fast and is required on Qdrant Cloud.
        schema = _qdrant.get_collection(COLLECTION).payload_schema or {}

        keyword_fields = ("owner", "file", "upload_id", "metadata.owner", "metadata.file", "metadata.upload_id")
        for field in keyword_fields:
            if field not in schema:
                _qdrant.create_payload_index(
                    COLLECTION,
                    field,
                    field_schema=KeywordIndexParams(
                        type=KeywordIndexType.KEYWORD,
                        is_tenant=field == "owner",
                    ),
                )

        for field in ("page", "metadata.page"):
            if field not in schema:
                _qdrant.create_payload_index(
                    COLLECTION,
                    field,
                    field_schema=IntegerIndexParams(
                        type=IntegerIndexType.INTEGER,
                        range=True,
                        lookup=False,
                    ),
                )

    return _qdrant


def qdrant_vector_store():
    global _qdrant_vector_store
    if _qdrant_vector_store is None:
        embeddings = embedding_model(None, 30)

        _qdrant_vector_store = QdrantVectorStore(
            client=qdrant(),
            collection_name=COLLECTION,
            embedding=embeddings,
            retrieval_mode=RetrievalMode.DENSE,
            content_payload_key="text",
            metadata_payload_key="metadata",
        )
    
    return _qdrant_vector_store


def owned_by(user, file=None):
    flat_must = [FieldCondition(key="owner", match=MatchValue(value=user))]
    metadata_must = [FieldCondition(key="metadata.owner", match=MatchValue(value=user))]
    if file:
        flat_must.append(FieldCondition(key="file", match=MatchValue(value=file)))
        metadata_must.append(FieldCondition(key="metadata.file", match=MatchValue(value=file)))
    return Filter(
        should=[
            Filter(must=flat_must),
            Filter(must=metadata_must),
        ],
    )


def library(user):
    """The user's books, A-Z, with passage counts (one facet query, no scan)."""

    counts = {}
    for owner_field, file_field in (("owner", "file"), ("metadata.owner", "metadata.file")):
        hits = qdrant().facet(
            COLLECTION,
            file_field,
            facet_filter=Filter(must=[FieldCondition(key=owner_field, match=MatchValue(value=user))]),
            limit=1000,
            exact=True,
        ).hits
        for hit in hits:
            counts[hit.value] = counts.get(hit.value, 0) + hit.count

    return sorted(
        ({"file": file, "passages": count} for file, count in counts.items()),
        key=lambda book: str(book["file"]).lower(),
    )


def embed(texts, deadline=None):
    return embedding_model(deadline, 30).embed_documents(texts)

def embedder(texts, deadline=None):
    return embedding_model(deadline, 30).embed_documents(texts)

def web_search():
    """LangChain's TavilySearch tool, built once per instance. None when TAVILY_API_KEY is not set."""
    
    global _web
    if _web is None and os.getenv("TAVILY_API_KEY"):
        _web = TavilySearch(max_results=3, search_depth="basic", topic="general")
    
    return _web


def tavily(query, timeout=8, n=3):
    """Top n web results for the query, as [{title, url, snippet, content}] (snippet for display, content for citing).
    Uses the tool's async path under asyncio.wait_for: the sync path has no HTTP timeout, and an
    unbounded call could push the request past Vercel's limit. Runs in LangGraph's worker thread,
    which has no event loop of its own, so asyncio.run is safe here."""

    tool = web_search()
    if tool is None:
        return []
    record_tavily_request()
    out = asyncio.run(asyncio.wait_for(tool.ainvoke({"query": query}), timeout))
    if isinstance(out, str):  # "No search results found ..." (the tool turns that case into a message)
        return []
    if "error" in out:  # the tool returns API/network errors instead of raising them
        raise RuntimeError(f"Tavily search failed: {out['error']}")
    
    return [
        {
            "title": result.get("title") or result["url"], 
            "url": result["url"], 
            "snippet": (result.get("content") or "")[:200],
            "content": (result.get("content") or "")[:1500]
        }   for result in out.get("results", [])[:n]
    ]
