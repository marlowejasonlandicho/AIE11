"""The four retrievers.  Dense is GIVEN (your baseline); the rest are YOURS.

Session 8 built four ways to search unstructured text, behind one uniform result
type. Here the **dense** baseline is given - it is your Week 2 work, the honest
thing to beat. You build the three that improve on it:

    build_bm25_retriever    ✏️  Session 8 Task 2 - exact-token lexical search
    build_hybrid_retriever  ✏️  Session 8 Task 3 - dense + BM25 via RRF
    build_rerank_retriever  ✏️  Session 8 Task 4 - cross-encoder rerank

Every retriever is a callable ``retrieve(query, k) -> list[RetrievedDocument]``,
so the eval and the agent treat all four the same way.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np
import re

from .corpus import Document
from rank_bm25 import BM25Okapi

# A retriever is just this: give it a query and a k, get back ranked documents.
Retriever = Callable[[str, int], "list[RetrievedDocument]"]


@dataclass
class RetrievedDocument:
    """One retrieval hit, uniform across all four retrievers.  ✅ GIVEN."""

    id: str
    text: str
    score: float
    source: str


# --------------------------------------------------------------------------- #
# ✅ GIVEN - the dense baseline (plain numpy cosine over OpenAI embeddings).    #
# --------------------------------------------------------------------------- #
def build_dense_retriever(corpus: list[Document], embedder) -> Retriever:
    """Embed every chunk once; retrieve by cosine similarity. The baseline.

    This is Session 2's dense retrieval, self-contained (no vector DB needed).
    It is strong and needs no tuning - the honest thing your other retrievers
    must beat on the eval.
    """
    vectors = np.asarray(embedder.embed_documents([d.text for d in corpus]), dtype=float)
    vectors /= (np.linalg.norm(vectors, axis=1, keepdims=True) + 1e-9)

    def retrieve(query: str, k: int = 5) -> list[RetrievedDocument]:
        q = np.asarray(embedder.embed_query(query), dtype=float)
        q /= (np.linalg.norm(q) + 1e-9)
        scores = vectors @ q
        order = np.argsort(-scores)[:k]
        return [
            RetrievedDocument(corpus[i].id, corpus[i].text, float(scores[i]), corpus[i].source)
            for i in order
        ]

    return retrieve


def load_reranker(model_name: str = "BAAI/bge-reranker-v2-m3"):
    """Load the local cross-encoder used by ``build_rerank_retriever``.  ✅ GIVEN.

    Downloads once, then runs on the box - no extra API key. Returns a
    ``sentence_transformers.CrossEncoder`` whose ``.predict([[query, doc], ...])``
    gives a relevance score per pair.
    """
    from sentence_transformers import CrossEncoder

    return CrossEncoder(model_name)


# --------------------------------------------------------------------------- #
# ✏️ YOURS TO WRITE - the three improvements.                                  #
# --------------------------------------------------------------------------- #
def build_bm25_retriever(corpus: list[Document]) -> Retriever:
    """Build a BM25 retriever over the same chunks.  Session 8 Task 2.

    Dense search blurs rare exact tokens (acronyms like DOMS, RHR, TDEE). BM25
    scores by exact term overlap, so it lands the glossary entry dense drifts past.

    Args:
        corpus: the chunks from ``load_corpus``.

    Returns:
        A ``retrieve(query, k) -> list[RetrievedDocument]`` callable, using the
        BM25 score as ``RetrievedDocument.score``.

    Hint:
        ``from rank_bm25 import BM25Okapi``. Tokenize each chunk's text the same
        way you tokenize the query (lowercase word split is fine). ``get_scores``
        returns a score per chunk; take the top k. This is Session 8 Task 2.
    """
    _tok = re.compile(r"[a-z0-9]+")
    def tokenize(text):
        return _tok.findall(text.lower())
        # return text.lower()
    
    _bm25 = BM25Okapi([tokenize(d.text) for d in corpus])
    def bm25_retriever(query, k: int=5):
        scores = _bm25.get_scores(tokenize(query))
        order = sorted(range(len(corpus)), key=lambda i: scores[i], reverse=True)[:k]
        return [
            RetrievedDocument(corpus[i].id, corpus[i].text, float(scores[i]), corpus[i].source)
            for i in order
        ]
    
    return bm25_retriever


def build_hybrid_retriever(dense: Retriever, bm25: Retriever, rrf_k: int = 60) -> Retriever:
    """Fuse the dense and BM25 rankings with Reciprocal Rank Fusion.  Task 3.

    A query is often both a paraphrase and a rare token; let both retrievers
    vote. RRF needs only each list's *rank order*, so the two incompatible score
    scales never have to be reconciled.

    Args:
        dense: the given dense retriever.
        bm25: your BM25 retriever.
        rrf_k: the RRF constant (60 is the usual default).

    Returns:
        A ``retrieve(query, k)`` callable whose score is the summed RRF weight
        ``1 / (rrf_k + rank)`` across the two lists.

    Hint:
        Pull a wider candidate pool from each (e.g. k*2), then for each document
        add ``1 / (rrf_k + rank)`` (rank starting at 1) across the lists it
        appears in; sort by the summed weight and keep the top k. This is Task 3.
    """
    def hybrid_retriever(query, k: int, candidate_k: int = 10):
        dense_retriever_result = dense(query, candidate_k)
        sparse_retriever_result = bm25(query, candidate_k)

        rankings = [dense_retriever_result, sparse_retriever_result]
        fused, best = {}, {}
        
        for ranking in rankings:
            for rank, doc in enumerate(ranking, start=1):
                fused[doc.id] = fused.get(doc.id, 0.0) + 1.0 / (rrf_k + rank)
                best.setdefault(doc.id, doc)
        order = sorted(fused, key=lambda i: fused[i], reverse=True)
        return [RetrievedDocument(best[i].id, best[i].text, fused[i], best[i].source) for i in order]

    return hybrid_retriever

def build_rerank_retriever(base: Retriever, reranker, candidate_k: int = 20) -> Retriever:
    """Retrieve a wide pool, then re-score it with a cross-encoder.  Task 4.

    Fusion ranks each candidate on its own, so it mis-orders near-duplicates (the
    beginner vs advanced exercise guides). A cross-encoder reads each candidate
    *together with* the query and re-scores them, picking the one that actually
    answers.

    Args:
        base: the retriever to pull candidates from (usually your hybrid).
        reranker: the cross-encoder from ``load_reranker``.
        candidate_k: how many candidates to re-score before trimming to k.

    Returns:
        A ``retrieve(query, k)`` callable: pull ``candidate_k`` from ``base``,
        score each ``[query, doc.text]`` pair with ``reranker.predict``, and
        return the top k by that score.

    Hint:
        ``reranker.predict([[query, c.text] for c in pool])`` returns one score
        per candidate; ``numpy.argsort(-scores)[:k]`` gives the winners. The
        reranker is stage two - never run it over the whole corpus. This is Task 4.
    """
    def rerank_retriever(query, k:int=5, candidate_k:int = candidate_k):
        candidates = base(query, k, candidate_k)
        scores = reranker.predict([[query, c.text] for c in candidates])
        top_indices = np.argsort(-np.asarray(scores))[:k]
        return [RetrievedDocument(candidates[i].id, candidates[i].text, float(scores[i]),
                                candidates[i].source) for i in top_indices]
    
    return rerank_retriever
