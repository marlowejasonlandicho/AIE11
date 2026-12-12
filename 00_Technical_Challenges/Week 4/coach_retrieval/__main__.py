"""`python -m coach_retrieval` - the terminal front door.  ✅ GIVEN.

Three subcommands:

    # answer a question through the coach, using one retriever
    uv run python -m coach_retrieval ask "how do I sleep better?" --retriever rerank

    # score one retriever on the reviewed eval set
    uv run python -m coach_retrieval eval --retriever hybrid --k 5

    # the deliverable: recall@k for all four retrievers, side by side
    uv run python -m coach_retrieval compare --k 5

This file is plumbing - it loads your key, builds the retriever(s) you implement,
and runs the piece you asked for. It implements no retriever and no metric; when
a stub is still unwritten, it tells you which file to open.
"""

from __future__ import annotations

import argparse
import os
import sys
import uuid

from dotenv import load_dotenv

from .corpus import load_corpus
from .models import coach_model, embedder, judge_model
from .retrievers import (
    build_bm25_retriever,
    build_dense_retriever,
    build_hybrid_retriever,
    build_rerank_retriever,
    load_reranker,
)

from langgraph.types import Command, interrupt
import uuid

RETRIEVER_NAMES = ["dense", "bm25", "hybrid", "rerank"]


def _build_retrievers(names: list[str]) -> dict:
    """Build only the retrievers asked for (reranker load is slow, so skip it unless needed)."""
    corpus = load_corpus()
    dense = build_dense_retriever(corpus, embedder())
    built = {"dense": dense}
    if {"bm25", "hybrid", "rerank"} & set(names):
        bm25 = build_bm25_retriever(corpus)
        built["bm25"] = bm25
    if {"hybrid", "rerank"} & set(names):
        built["hybrid"] = build_hybrid_retriever(dense, built["bm25"])
    if "rerank" in names:
        built["rerank"] = build_rerank_retriever(built["hybrid"], load_reranker())
    return built


def cmd_ask(args) -> None:
    from .agent import build_coach

    retriever = _build_retrievers([args.retriever])[args.retriever]
    coach = build_coach(retriever)
    config = {"configurable": {"thread_id": f'CASE-{uuid.uuid4()}'}}

    result = coach.invoke({"messages": [{"role": "user", "content": args.message}]},
                          config)

    if "__interrupt__" in result:
        review = result["__interrupt__"][0].value
        print("TO USER:", review["holding_message"])
        print("FLAGGED:", review["categories"])
        print("REPLY:", review["draft_reply"])

        choice = input("accept / edit / ignore: ").strip().lower()
        decision = {"type": choice}

        if choice == "edit":
            decision["message"] = input("Replacement reply: ")
            result = coach.invoke(Command(resume=decision), config)
        elif choice == "accept":
            decision["message"] = review["draft_reply"]
            result = coach.invoke(Command(resume=decision), config)
        else:
            result = coach.invoke(Command(resume={"type": "ignore"}), config)

    print(result["messages"][-1].content)

def cmd_eval(args) -> None:
    from .evaluate import contextual_relevancy, load_eval_cases, recall_at_k

    cases = load_eval_cases()
    retriever = _build_retrievers([args.retriever])[args.retriever]
    r = recall_at_k(retriever, cases, k=args.k)
    print(f"{args.retriever:>7}  recall@{args.k}: {r:.0%}")
    if not args.no_judge:
        rel = contextual_relevancy(retriever, cases, judge_model(), k=args.k)
        print(f"{args.retriever:>7}  contextual relevancy: {rel:.2f}")


def cmd_compare(args) -> None:
    from .evaluate import load_eval_cases, recall_at_k

    cases = load_eval_cases()
    built = _build_retrievers(RETRIEVER_NAMES)
    print(f"recall@{args.k} on {len(cases)} reviewed cases:\n")
    for name in RETRIEVER_NAMES:
        print(f"  {name:>7}  {recall_at_k(built[name], cases, k=args.k):.0%}")
    print("\n(which retriever does this corpus want? that is your Build/improve answer.)")


def main() -> None:
    parser = argparse.ArgumentParser(prog="coach_retrieval")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ask = sub.add_parser("ask", help="answer a question through the coach")
    p_ask.add_argument("message")
    p_ask.add_argument("--retriever", choices=RETRIEVER_NAMES, default="rerank")
    p_ask.set_defaults(func=cmd_ask)

    p_eval = sub.add_parser("eval", help="score one retriever on the eval set")
    p_eval.add_argument("--retriever", choices=RETRIEVER_NAMES, default="hybrid")
    p_eval.add_argument("--k", type=int, default=5)
    p_eval.add_argument("--no-judge", action="store_true", help="recall only, skip the judge calls")
    p_eval.set_defaults(func=cmd_eval)

    p_cmp = sub.add_parser("compare", help="recall@k for all four retrievers")
    p_cmp.add_argument("--k", type=int, default=5)
    p_cmp.set_defaults(func=cmd_compare)

    args = parser.parse_args()

    load_dotenv()
    if not os.environ.get("OPENAI_API_KEY"):
        sys.exit("No OPENAI_API_KEY found. Copy .env.example to .env in THIS folder and add your key.")

    try:
        args.func(args)
    except NotImplementedError as e:
        sys.exit(f"\nA piece is still unimplemented:\n  {e}\n\nFill in the stubs, then run again. See the README.")


if __name__ == "__main__":
    main()
