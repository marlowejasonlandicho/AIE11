"""Opt-in live LLM behavior tests over the synthetic golden set.

Run from the tldr-app directory:
    RUN_LIVE_AGENT_EVALS=1 uv run --project . --group evals python -m pytest -q app/evals/test_agent_behavior_llm.py

This makes real agent and grader LLM calls. Retrieval is stubbed with each
golden case's context so no Qdrant data is accessed.
"""

from collections.abc import Callable
import os
from pathlib import Path
from unittest.mock import Mock

from deepeval.metrics import GEval
from deepeval.test_case import LLMTestCase, SingleTurnParams
from langchain_core.documents import Document
import pytest

from app import agent
from app import tools as agent_tools
from app.evals.golden_cases import load_golden_cases
from app.retrievers import Passage


pytestmark = pytest.mark.skipif(
    os.getenv("RUN_LIVE_AGENT_EVALS") != "1",
    reason="Set RUN_LIVE_AGENT_EVALS=1 to make live LLM calls.",
)
GOLDEN_CASES = load_golden_cases()


def _case_id(case: dict[str, object]) -> str:
    return str(case["input"])[:70]


@pytest.mark.parametrize("case", GOLDEN_CASES, ids=_case_id)
def test_agent_answer_matches_synthetic_golden_reference(
    monkeypatch: pytest.MonkeyPatch,
    case: dict[str, object],
) -> None:
    if not os.getenv("OPENAI_API_KEY"):
        pytest.fail("Set OPENAI_API_KEY in the environment or project .env file.")

    question = str(case["input"])
    expected_output = str(case["expected_output"])
    filename = Path(str(case["source_file"])).name
    contexts = [str(context) for context in case["context"]]
    passages = [
        Passage(
            id=f"synthetic-{index}",
            kind="book",
            file=filename,
            page=index + 1,
            label=str(index + 1),
            chapter="",
            text=context,
            score=1.0,
        )
        for index, context in enumerate(contexts)
    ]
    documents = [
        (Document(page_content=passage.text, metadata={"file": filename}), 1.0)
        for passage in passages
    ]
    user = "agent-harness@example.invalid"

    load_documents = Mock(return_value=documents)
    monkeypatch.setattr(agent_tools, "load_documents", load_documents)
    monkeypatch.setattr(
        agent_tools,
        "library",
        lambda _user: [{"file": filename, "passages": len(passages)}],
    )
    monkeypatch.setattr(agent_tools, "read_book_pages", lambda *args, **kwargs: passages)
    monkeypatch.setattr(agent_tools, "embedding_model", lambda *args, **kwargs: object())

    def fixed_retriever(
        _documents: list[Document], _embedder: object
    ) -> Callable[[str, int], list[Passage]]:
        return lambda _query, n=6: passages

    monkeypatch.setattr(agent_tools, "build_dense_retriever", fixed_retriever)
    monkeypatch.setattr(
        agent_tools,
        "build_bm25_retriever",
        lambda _documents: lambda _query, n=6: passages,
    )
    monkeypatch.setattr(
        agent_tools,
        "build_hybrid_retriever",
        lambda *_args, **_kwargs: lambda _query, n=6: passages,
    )

    result = agent.answer_question(
        [{"role": "user", "content": question}],
        user,
        deadline=None,
    )
    if result["type"] == "web_approval":
        answer_data = result["preview"]
    else:
        assert result["type"] == "answer", (
            f"Expected an answer for golden input {question!r}, "
            f"received {result['type']!r}"
        )
        answer_data = result

    assert result["check"]["mode"] == "books"
    assert answer_data["sources"]
    actual_output = answer_data["text"]
    assert any(
        step.startswith("Searched your books")
        for step in result["check"]["steps"]
    )
    load_documents.assert_called()
    assert load_documents.call_args.args[2] == user

    grader = GEval(
        name="Golden answer correctness",
        criteria=(
            "Judge whether the actual answer correctly and sufficiently answers "
            "the input using the expected output as the reference. Accept accurate "
            "paraphrases. Penalize contradictions and omission of the reference's "
            "main points."
        ),
        evaluation_params=[
            SingleTurnParams.INPUT,
            SingleTurnParams.ACTUAL_OUTPUT,
            SingleTurnParams.EXPECTED_OUTPUT,
        ],
        threshold=0.6,
        async_mode=False,
    )
    grader.measure(
        LLMTestCase(
            input=question,
            actual_output=actual_output,
            expected_output=expected_output,
        )
    )
    assert grader.score is not None and grader.score >= 0.6, (
        f"Golden answer score {grader.score}: {grader.reason}"
    )
