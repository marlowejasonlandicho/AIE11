"""Three commands to run from the repository root:

    # score one retriever on the reviewed eval set
    uv run python -m app.evals.evaluate_retrievers eval --retriever hybrid --k 5

    # recall@k for all four retrievers, side by side
    uv run python -m app.evals.evaluate_retrievers compare --k 5

Run from the repository root.

    uv run python -m app.evals.evaluate_retrievers
"""

from __future__ import annotations

import argparse
import os
import sys
import json
from pathlib import Path
from typing import Any
from app.clients import embedding_model
from deepeval.metrics import ContextualRelevancyMetric
from deepeval.test_case import LLMTestCase
import numpy as np
from dataclasses import dataclass
from langchain_core.documents import Document

from dotenv import load_dotenv

from ..retrievers import (
    build_dense_retriever,
    build_bm25_retriever,
    build_hybrid_retriever,
)
from app.utility import  load_documents

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")
GOLDEN_SET_PATH = ROOT / "data" / "rag_golden_set.json"

# RETRIEVER_NAMES = ["dense", "bm25", "hybrid", "rerank"]
RETRIEVER_NAMES = ["dense", "bm25", "hybrid"]
JUDGE_MODEL = "gpt-5.4-mini"

_cases = None

def _build_retrievers(names: list[str], documents: list[Document]) -> dict:
    """Build only the retrievers asked for (reranker load is slow, so skipping it)."""
    
    dense = build_dense_retriever(documents, embedding_model(300, 30))
    
    built = {"dense": dense}
    if {"bm25", "hybrid", "rerank"} & set(names):
        bm25 = build_bm25_retriever(documents)
        built["bm25"] = bm25
    if {"hybrid", "rerank"} & set(names):
        built["hybrid"] = build_hybrid_retriever(dense, built["bm25"])
    # if "rerank" in names:
    #     built["rerank"] = build_rerank_retriever(built["hybrid"])

    return built

def cmd_eval(args) -> None:

    global _cases
    if _cases is None:
        _cases = load_eval_cases()

    scored_cases = [case for case in _cases if case.verdict is None]
    if not scored_cases:
        return 0.0
    
    # Initialize metrics
    recall_k_per_retriever = 0
    metric_scores = []

    for case in scored_cases:
        documents = load_documents(case.query, args.k, args.email, "Marcus-Aurelius-Meditations.pdf")
        scores = [score for _, score in documents]
        corpus = [doc for doc, _, in documents] 


        retriever = _build_retrievers([args.retriever], corpus)[args.retriever]
        recall_k_per_retriever += recall_at_k(retriever, case, k=args.k)

        if not args.no_judge:
            metric_scores.append(contextual_relevancy(retriever, case, JUDGE_MODEL, k=args.k))
            
    recall_k = recall_k_per_retriever / len(scored_cases)
    relevancy = float(np.mean(metric_scores)) if metric_scores else 0.0
    
    print(f"{args.retriever:>7}  recall@{args.k}: {recall_k:.0%}")
    print(f"{args.retriever:>7}  contextual relevancy: {relevancy:.2f}")

def cmd_compare(args) -> None:

    global _cases
    if _cases is None:
        _cases = load_eval_cases()
    
    scored_cases = [case for case in _cases if case.verdict is None]
    if not scored_cases:
        return 0.0

    # Initialize metrics
    recall_k_per_retriever = {}
    for name in RETRIEVER_NAMES:
        recall_k_per_retriever[name] = 0.0

    print(f"recall@{args.k} on {len(scored_cases)} reviewed cases:\n")

    for case in scored_cases:
        documents = load_documents(case.query, args.k, args.email, "Marcus-Aurelius-Meditations.pdf")
        scores = [score for _, score in documents]
        corpus = [doc for doc, _, in documents] 

        built = _build_retrievers(RETRIEVER_NAMES, corpus)

        for name in RETRIEVER_NAMES:
            case_per_retriever_hit = recall_at_k(built[name], case, k=args.k)
            recall_k_per_retriever[name] += case_per_retriever_hit
    
    for name in RETRIEVER_NAMES:
        recall_k = recall_k_per_retriever[name] / len(scored_cases)
        print(f"  {name:>7}  {recall_k:.0%}")

    print("\n(which retriever does this corpus want? that is your Build/improve answer.)")


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_eval = sub.add_parser("eval", help="score one retriever on the eval set")
    p_eval.add_argument("--retriever", choices=RETRIEVER_NAMES, default="hybrid")
    p_eval.add_argument("--k", type=int, default=5)
    p_eval.add_argument("--no-judge", action="store_true", help="recall only, skip the judge calls")
    p_eval.add_argument("--email", type=str, default="you@example.com")

    p_eval.set_defaults(func=cmd_eval)

    p_cmp = sub.add_parser("compare", help="recall@k for all four retrievers")
    p_cmp.add_argument("--k", type=int, default=5)
    p_cmp.set_defaults(func=cmd_compare)
    p_cmp.add_argument("--email", type=str, default="you@example.com")

    args = parser.parse_args()
    args.func(args)

@dataclass
class EvalCase:
    """One reviewed retrieval case."""

    query: str
    relevant: set
    page: set
    verdict: str

def load_eval_cases(path: str | Path = "data/eval_cases.jsonl") -> list[EvalCase]:
    """Load the reviewed eval set (one JSON object per line)."""
    cases = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        row = json.loads(line)
        cases.append(
            EvalCase(
                query=row["query"],
                relevant=set(row.get("relevant", [])),
                page=tuple(row.get("page", [])),
                verdict=row.get("verdict", None) 
            )
        )
    return cases

def recall_at_k(retriever, case: EvalCase, k: int = 5) -> float:
    """Fraction of cases whose relevant source appeared in the top k."""

    contains_word = any(
        target in r.text 
        for r in retriever(case.query, k) 
        for target in case.relevant
    )

    return 1.0 if contains_word else 0.0

def contextual_relevancy(retriever, case: EvalCase, judge: str, k: int = 5) -> float:
    """Average DeepEval contextual-relevancy over the cases."""

    metric = ContextualRelevancyMetric(
        model=judge,
        include_reason=False,
        async_mode=False,
    )

    hits = retriever(case.query, k)
    if not hits:
        return 0
        # continue

    tc = LLMTestCase(
        input=case.query,
        actual_output="(retrieval only)",
        retrieval_context=[hit.text for hit in hits],
    )

    metric.measure(tc)

    return metric.score if metric.score is not None else 0.0


if __name__ == "__main__":
    main()
