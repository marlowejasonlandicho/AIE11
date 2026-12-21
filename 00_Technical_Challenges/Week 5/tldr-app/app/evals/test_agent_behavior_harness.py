"""Deterministic graph behavior checks over the synthetic golden set.

Run from the tldr-app directory:
    uv run --project . --group evals python -m pytest app/evals/test_agent_behavior_harness.py
"""

from collections.abc import Iterator
from pathlib import Path
from unittest.mock import Mock

from langchain_core.documents import Document
from langchain_core.messages import AIMessage
import pytest

from app import agent
from app import tools as agent_tools
from app.evals.golden_cases import load_golden_cases
from app.retrievers import Passage


USER = "reader@example.com"
GOLDEN_CASES = load_golden_cases()


class FakeChatModel:
    def __init__(self, responses: list[AIMessage]) -> None:
        self._responses: Iterator[AIMessage] = iter(responses)

    def bind_tools(self, *args: object, **kwargs: object) -> "FakeChatModel":
        return self

    def bind(self, *args: object, **kwargs: object) -> "FakeChatModel":
        return self

    def invoke(self, *args: object, **kwargs: object) -> AIMessage:
        try:
            return next(self._responses)
        except StopIteration as exc:
            raise AssertionError("The graph requested an unexpected model response") from exc


def _tool_call(name: str, args: dict[str, object], call_id: str) -> AIMessage:
    return AIMessage(
        content="",
        tool_calls=[
            {"name": name, "args": args, "id": call_id, "type": "tool_call"}
        ],
    )


def _case_id(case: dict[str, object]) -> str:
    return str(case["input"])[:70]


@pytest.mark.parametrize("case", GOLDEN_CASES, ids=_case_id)
def test_research_agent_uses_golden_input_and_returns_expected_answer(
    monkeypatch: pytest.MonkeyPatch,
    case: dict[str, object],
) -> None:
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
    load_documents = Mock(return_value=documents)
    monkeypatch.setattr(agent_tools, "load_documents", load_documents)
    monkeypatch.setattr(agent_tools, "embedding_model", lambda *args, **kwargs: object())
    monkeypatch.setattr(
        agent_tools,
        "build_dense_retriever",
        lambda *args, **kwargs: lambda *inner_args, **inner_kwargs: passages,
    )
    monkeypatch.setattr(
        agent_tools,
        "build_bm25_retriever",
        lambda *args, **kwargs: lambda *inner_args, **inner_kwargs: passages,
    )
    monkeypatch.setattr(
        agent_tools,
        "build_hybrid_retriever",
        lambda *args, **kwargs: lambda *inner_args, **inner_kwargs: passages,
    )
    monkeypatch.setattr(
        agent,
        "ask_json",
        Mock(return_value={"action": "retrieve", "reply": ""}),
    )

    chat_model = FakeChatModel(
        [
            _tool_call(
                "search_books",
                {"query": question, "file": filename},
                "search-1",
            ),
            _tool_call(
                "done",
                {"question": question, "evidence": ["B1"]},
                "done-1",
            ),
            AIMessage(content=expected_output),
            AIMessage(content='{"verdict":"supported","unsupported_claims":[]}'),
        ]
    )
    monkeypatch.setattr(agent, "chat_model", lambda *args, **kwargs: chat_model)

    result = agent.answer_question(
        [{"role": "user", "content": question}],
        USER,
    )

    assert result["type"] == "answer"
    assert result["text"] == expected_output
    assert result["check"]["mode"] == "books"
    assert result["check"]["verdict"] == "supported"
    assert any(
        step.startswith("Searched your books")
        for step in result["check"]["steps"]
    )
    assert result["sources"]
    assert result["sources"][0]["file"] == filename
    load_documents.assert_called_once_with(question, 6, USER, filename)
