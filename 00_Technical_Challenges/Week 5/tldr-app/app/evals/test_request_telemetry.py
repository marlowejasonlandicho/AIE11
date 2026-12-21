import json
import logging
from collections.abc import Callable, Iterable

import pytest
from fastapi.testclient import TestClient
from langchain_openai import OpenAIEmbeddings

from app import main
from app.clients import RequestTrackedOpenAIEmbeddings
from app.telemetry import (
    RequestUsage,
    estimate_openai_cost_usd,
    record_embedding_usage,
    record_tavily_request,
    request_usage_context,
)


def test_cost_estimate_includes_cached_chat_and_embedding_tokens() -> None:
    usage = RequestUsage(embedding_tokens={"text-embedding-3-small": 1_000})
    llm_usage = {
        "gpt-5.4-mini": {
            "input_tokens": 100,
            "output_tokens": 20,
            "input_token_details": {"cache_read": 40},
        }
    }

    assert estimate_openai_cost_usd(llm_usage, usage) == pytest.approx(0.000158)


def test_unknown_model_rate_does_not_report_a_zero_cost() -> None:
    llm_usage = {"unlisted-model": {"input_tokens": 100, "output_tokens": 20}}

    assert estimate_openai_cost_usd(llm_usage, RequestUsage()) is None


def test_usage_is_recorded_only_inside_request_context() -> None:
    usage = RequestUsage()
    record_embedding_usage("text-embedding-3-small", 5)
    record_tavily_request()

    with request_usage_context(usage):
        record_embedding_usage("text-embedding-3-small", 12)
        record_tavily_request()

    assert usage.embedding_tokens == {"text-embedding-3-small": 12}
    assert usage.embedding_operations == {"text-embedding-3-small": 1}
    assert usage.tavily_requests == 1


def test_embedding_wrapper_records_tokenizer_counts(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_tokenize(
        self: OpenAIEmbeddings,
        texts: list[str],
        chunk_size: int,
    ) -> tuple[Iterable[int], list[list[int] | str], list[int], list[int]]:
        return (), [], [], [2, 3]

    monkeypatch.setattr(OpenAIEmbeddings, "_tokenize", fake_tokenize)
    embeddings = RequestTrackedOpenAIEmbeddings(
        model="text-embedding-3-small",
        api_key="test-key",
    )
    usage = RequestUsage()

    with request_usage_context(usage):
        embeddings._tokenize(["one", "two"], 100)

    assert usage.embedding_tokens == {"text-embedding-3-small": 5}
    assert usage.embedding_operations == {"text-embedding-3-small": 1}


def test_chat_logs_metrics_without_logging_question_content(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    def fake_answer(
        history: list[dict[str, str]],
        user: str,
        *,
        deadline: float,
        on_step: Callable[[str], None],
    ) -> dict[str, object]:
        assert len(history) == 1
        record_embedding_usage("text-embedding-3-small", 1_000)
        record_tavily_request()
        return {"answer": "test answer", "contexts": []}

    monkeypatch.setattr(main, "answer_question", fake_answer)
    monkeypatch.setitem(main.app.dependency_overrides, main.current_user, lambda: "test-user")

    with caplog.at_level(logging.INFO, logger="app.main"):
        response = TestClient(main.app).post(
            "/api/chat",
            json={"messages": [{"role": "user", "content": "private test question"}]},
        )

    metric_lines = [
        record.getMessage().removeprefix("chat_request_metrics ")
        for record in caplog.records
        if record.name == "app.main" and "chat_request_metrics " in record.getMessage()
    ]
    assert response.status_code == 200
    assert response.headers["X-Request-ID"]
    assert metric_lines
    metrics = json.loads(metric_lines[-1])
    assert metrics["outcome"] == "success"
    assert metrics["duration_ms"] >= 0
    assert metrics["embedding_usage"]["text-embedding-3-small"]["tokens"] == 1_000
    assert metrics["tavily_requests"] == 1
    assert metrics["estimated_openai_cost_usd"] == pytest.approx(0.00002)
    assert "private test question" not in metric_lines[-1]
