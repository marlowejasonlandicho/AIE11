"""The traditional-RAG baseline, built from scratch so it's a real steelman:

    semantic chunks  ->  dense (cosine) + BM25  ->  cross-encoder rerank  ->  top-n

This is the "best combination" the comparison measures GraphRAG against — not a
toy top-k lookup. The reranker is a local sentence-transformers cross-encoder
(BAAI/bge-reranker-v2-m3), the strongest one we can run on the box; no Cohere,
no LLM-as-reranker.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

import numpy as np

from .embed import embed_one, embed_texts, corpus_key

_WORD = re.compile(r"[a-z0-9]+")


def _tok(text: str):
    return _WORD.findall(text.lower())


@dataclass
class Hit:
    chunk_id: str
    section_id: str
    text: str
    score: float


class DenseIndex:
    """Brute-force cosine over normalized embeddings — the corpus is small enough."""

    def __init__(self, chunks):
        self.chunks = chunks
        self.vecs = embed_texts([c.text for c in chunks],
                                cache_key=corpus_key("chunk", [c.text for c in chunks]))

    def search(self, query: str, k: int = 10):
        q = embed_one(query)
        sims = self.vecs @ q
        idx = np.argsort(-sims)[:k]
        return [(int(i), float(sims[i])) for i in idx]


class BM25Index:
    def __init__(self, chunks):
        from rank_bm25 import BM25Okapi
        self.chunks = chunks
        self.bm25 = BM25Okapi([_tok(c.text) for c in chunks])

    def search(self, query: str, k: int = 10):
        scores = self.bm25.get_scores(_tok(query))
        idx = np.argsort(-scores)[:k]
        return [(int(i), float(scores[i])) for i in idx]


class CrossEncoderReranker:
    """Lazy-loaded BAAI/bge-reranker-v2-m3 (downloads on first use)."""

    def __init__(self, model_name: str = "BAAI/bge-reranker-v2-m3"):
        self.model_name = model_name
        self._ce = None

    def _model(self):
        if self._ce is None:
            try:
                from sentence_transformers import CrossEncoder
            except ImportError as e:
                import sys
                raise ImportError(
                    "This notebook kernel has no sentence-transformers "
                    f"(python={sys.executable}).\n"
                    "The terminal venv is not the kernel. In the notebook UI: "
                    "kernel picker (top right) → Titanium 12 (GraphRAG), then Restart.\n"
                    "You should see: .../13_GraphRAG/.venv/bin/python"
                ) from e
            self._ce = CrossEncoder(self.model_name)
        return self._ce

    def rerank(self, query: str, candidates, top_n: int = 5):
        pairs = [[query, c.text] for c in candidates]
        scores = self._model().predict(pairs)
        order = np.argsort(-np.asarray(scores))[:top_n]
        return [Hit(candidates[i].id, candidates[i].section_id,
                    candidates[i].text, float(scores[i])) for i in order]


class HybridRetriever:
    """Dense ∪ BM25 candidate pool, then cross-encoder rerank to top-n."""

    def __init__(self, chunks, reranker: CrossEncoderReranker | None = None):
        self.chunks = chunks
        self.dense = DenseIndex(chunks)
        self.bm25 = BM25Index(chunks)
        self.reranker = reranker or CrossEncoderReranker()

    def retrieve(self, query: str, *, k_dense: int = 10, k_bm25: int = 10, top_n: int = 5):
        pool = {}
        for i, _ in self.dense.search(query, k_dense):
            pool[i] = self.chunks[i]
        for i, _ in self.bm25.search(query, k_bm25):
            pool[i] = self.chunks[i]
        return self.reranker.rerank(query, list(pool.values()), top_n=top_n)
