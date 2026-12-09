"""Embeddings client for the self-hosted, OpenAI-compatible embeddings server.

Used by both sides of the comparison - the traditional-RAG baseline's dense index
and the graph's entity linking - so it lives in one place and caches to disk.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
from dotenv import load_dotenv
from openai import OpenAI

_REPO_ROOT = Path(__file__).resolve().parents[1]  # the session folder (holds .env)
_CACHE = Path(__file__).resolve().parent.parent / "data" / "emb_cache"
_CACHE.mkdir(parents=True, exist_ok=True)

_client = None
_model = None


def _lazy():
    global _client, _model
    if _client is None:
        import os

        load_dotenv(_REPO_ROOT / ".env")
        load_dotenv()
        _client = OpenAI(
            base_url=os.getenv("OPENAI_BASE_URL"),
            api_key=os.getenv("OPENAI_API_KEY") or "EMPTY",
        )
        _model = os.getenv("EMBED_MODEL", "text-embedding-3-small")
    return _client, _model


def _normalize(v: np.ndarray) -> np.ndarray:
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.clip(n, 1e-12, None)


def embed_texts(texts, *, batch: int = 64, cache_key=None) -> np.ndarray:
    """Embed a list of texts -> (n, d) float32, L2-normalized. If cache_key is given,
    the whole array is memoized to disk (embedding the corpus is the slow part)."""
    if cache_key:
        f = _CACHE / f"{cache_key}.npy"
        if f.exists():
            return np.load(f)

    client, model = _lazy()
    out = []
    for i in range(0, len(texts), batch):
        chunk = texts[i:i + batch]
        resp = client.embeddings.create(model=model, input=chunk)
        out.extend(d.embedding for d in resp.data)
    arr = _normalize(np.asarray(out, dtype=np.float32))

    if cache_key:
        np.save(_CACHE / f"{cache_key}.npy", arr)
    return arr


def embed_one(text: str) -> np.ndarray:
    return embed_texts([text])[0]


def corpus_key(prefix: str, texts) -> str:
    """A stable cache key from the corpus content, so re-chunking invalidates it."""
    h = hashlib.sha1(" ".join(texts).encode()).hexdigest()[:12]
    return f"{prefix}_{h}"
