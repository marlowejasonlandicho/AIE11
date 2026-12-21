"""
The four retrievers.
    dense_retriever     - Using Vector Store
    bm25_retriever      - exact-token lexical search
    hybrid_retriever    - dense + BM25 via RRF
    rerank_retriever    - cross-encoder rerank
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable
from langchain_core.documents import Document
from rank_bm25 import BM25Okapi
# from fastembed.rerank.cross_encoder import TextCrossEncoder

import numpy as np
import re

Retriever = Callable[[str, int], "list[Passage]"]

@dataclass
class Passage:
    id: str
    kind: str
    file: str
    page: int | None
    label: str
    chapter: str
    text: str
    score: float
    url: str = ""

# def load_reranker(model_name: str = "BAAI/bge-reranker-v2-m3"):
#     """Load the local cross-encoder used by ``build_rerank_retriever``. 
#     Downloads once, then runs on the box - no extra API key. Returns a
#     ``sentence_transformers.CrossEncoder`` whose ``.predict([[query, doc], ...])``
#     gives a relevance score per pair.
#     """
#     from sentence_transformers import CrossEncoder

#     return CrossEncoder(model_name)

def build_dense_retriever(documents: list[Document], embedder) -> Retriever:
    """Embed every chunk once; retrieve by cosine similarity."""
    
    try:
        vectors = np.asarray(embedder.embed_documents([d.page_content for d in documents]), dtype=float)
        vectors /= (np.linalg.norm(vectors, axis=1, keepdims=True) + 1e-9)

        def retrieve(query: str, n: int = 6) -> list[Passage]:
            q = np.asarray(embedder.embed_query(query), dtype=float)
            q /= (np.linalg.norm(q) + 1e-9)
            scores = vectors @ q
            order = np.argsort(-scores)[:n]
        
            passages = []
            for i in order:
                document = documents[i]

                passages.append(
                    Passage(
                        id=str(document.id or document.metadata.get("_id") or i),
                        kind="book",
                        file=document.metadata["file"],
                        page=document.metadata["page"],
                        label=document.metadata.get("label", ""),
                        chapter=document.metadata.get("chapter", ""),
                        text=document.page_content,
                        score=round(float(scores[i]), 3),
                    )
                )

            # for hit in passages:
            #     print(f"\n\nDENSE Text:{hit.text}, DENSE Score: {hit.score}")

            return passages
                
    except Exception as e:
        error_message = str(e)
        print(f"Error type: {type(e).__name__} in dense_retriever")
        print(f"Message: {error_message}")
        return []

    return retrieve


def build_bm25_retriever(documents: list[Document]) -> Retriever:
    """Build a BM25 retriever over LangChain documents."""

    _tok = re.compile(r"[a-z0-9]+")

    def tokenize(text: str) -> list[str]:
        return _tok.findall(text.lower())
    
    bm25 = BM25Okapi([tokenize(document.page_content.strip()) for document in documents])
    
    def bm25_retriever(query: str, n: int = 6) -> list[Passage]:
        try:
            bm25_scores = bm25.get_scores(tokenize(query))

            passages = []
            for document, score in zip(documents, bm25_scores):
                # print(f"In BM25:\n{document}")
                passages.append(Passage(
                        id=str(document.id or document.metadata.get("_id")),
                        kind="book",
                        file=document.metadata["file"],
                        page=document.metadata["page"],
                        label=document.metadata.get("label", ""),
                        chapter=document.metadata.get("chapter", ""),
                        text=document.page_content,
                        score=round(float(score), 3),
                    )
                )
            # Sort descending by BM25 score
            ranked_passages = sorted(passages, key=lambda x: x.score, reverse=True)

            # for hit in ranked_passages:
            #     print(f"\n\nBM25 Text:{hit.text}, BM25 Score: {hit.score}")

            return ranked_passages
        except Exception as e:
            error_message = str(e)
            print(f"Error type: {type(e).__name__} in bm25_retriever")
            print(f"Message: {error_message}")
        
        return []
    
    return bm25_retriever


def build_hybrid_retriever(dense: Retriever, bm25: Retriever, rrf_k: int = 60) -> Retriever:
    """Fuse the dense and BM25 rankings with Reciprocal Rank Fusion."""

    def hybrid_retriever(query, n: int = 6):
        try:
            dense_retriever_result = dense(query, n * 2)
            sparse_retriever_result = bm25(query, n * 2)

            rankings = [dense_retriever_result, sparse_retriever_result]
            fused, best = {}, {}
            
            for ranking in rankings:
                for rank, passage in enumerate(ranking, start=1):
                    fused[passage.id] = fused.get(passage.id, 0.0) + 1.0 / (rrf_k + rank)
                    best.setdefault(passage.id, passage)

            order = sorted(fused, key=lambda i: fused[i], reverse=True)

            # for i in order:
            #     print(f"\n\nHybrid Id:{best[i].id}, Hybrid Text:{best[i].text}, Hybrid Score: {round(fused[i], 3)}")

            return [
                Passage(
                    id=best[i].id,
                    kind=best[i].kind,
                    file=best[i].file,
                    page=best[i].page,
                    label=best[i].label,
                    chapter=best[i].chapter,
                    text=best[i].text,
                    score=round(fused[i], 3),
                )
                for i in order
            ][:n]
        except Exception as e:
            error_message = str(e)
            print(f"Error type: {type(e).__name__} in hybrid_retriever")
            print(f"Message: {error_message}")
        
        return []

    return hybrid_retriever

# def build_rerank_retriever(base: Retriever, candidate_k: int = 20) -> Retriever:
#     """Retrieve a wide pool, then re-score it with a cross-encoder."""

#     reranker = TextCrossEncoder(model_name="Xenova/ms-marco-MiniLM-L-6-v2") 

#     def rerank_retriever(query, n: int = 6):
        
#         try:          
#             candidates = base(query, candidate_k)

#             # Cross-encoder rerank
#             rerank_scores = list(reranker.rerank(query, candidates))
#             ranked = sorted(zip(candidates, rerank_scores), key=lambda x: x[1], reverse=True)[:n]
#             return ranked
        
#         except Exception as e:
#             error_message = str(e)
#             print(f"Error type: {type(e).__name__} in rerank_retriever")
#             print(f"Message: {error_message}")
        
#         return []
    
#     return rerank_retriever

# def build_rerank_retriever(base: Retriever, candidate_k: int = 20) -> Retriever:
#     """Retrieve a wide pool, then re-score it with a cross-encoder."""

#     reranker = load_reranker()

#     def rerank_retriever(query, n: int = 6):      
#         try:
#             candidates = base(query, candidate_k)
#             scores = reranker.predict([[query, c.text] for c in candidates])
#             top_indices = np.argsort(-np.asarray(scores))[:n]
        
#             return [
#                 Passage(
#                     id=candidates[i].id,
#                     kind=candidates[i].kind,
#                     file=candidates[i].file,
#                     page=candidates[i].page,
#                     label=candidates[i].label,
#                     chapter=candidates[i].chapter,
#                     text=candidates[i].text,
#                     score=float(scores[i]),
#                 )
#                 for i in top_indices
#             ]
#         except Exception as e:
#             error_message = str(e)
#             print(f"Error type: {type(e).__name__} in rerank_retriever")
#             print(f"Message: {error_message}")
        
#         return []
    
#     return rerank_retriever
