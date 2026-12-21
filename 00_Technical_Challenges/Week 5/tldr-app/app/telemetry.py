"""Per-request usage collection and OpenAI cost estimates."""

import re
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any


_USD_PER_MILLION_TOKENS: dict[str, tuple[float, float, float]] = {
    # Standard input, output, cached-input rates from OpenAI's pricing page.
    "gpt-5.4-mini": (0.75, 4.50, 0.075),
    "gpt-4o-mini": (0.15, 0.60, 0.075),
    "text-embedding-3-small": (0.02, 0.0, 0.0),
}


@dataclass
class RequestUsage:
    embedding_tokens: dict[str, int] = field(default_factory=dict)
    embedding_operations: dict[str, int] = field(default_factory=dict)
    tavily_requests: int = 0


_active_request_usage: ContextVar[RequestUsage | None] = ContextVar(
    "active_request_usage",
    default=None,
)


@contextmanager
def request_usage_context(usage: RequestUsage) -> Iterator[None]:
    token = _active_request_usage.set(usage)
    try:
        yield
    finally:
        _active_request_usage.reset(token)


def record_embedding_usage(model: str, token_count: int) -> None:
    usage = _active_request_usage.get()
    if usage is None:
        return
    usage.embedding_tokens[model] = usage.embedding_tokens.get(model, 0) + token_count
    usage.embedding_operations[model] = usage.embedding_operations.get(model, 0) + 1


def record_tavily_request() -> None:
    usage = _active_request_usage.get()
    if usage is not None:
        usage.tavily_requests += 1


def _rates_for(model: str) -> tuple[float, float, float] | None:
    model_id = model.rsplit("/", maxsplit=1)[-1]
    for known_model, rates in _USD_PER_MILLION_TOKENS.items():
        version = model_id.removeprefix(f"{known_model}-")
        if model_id == known_model or re.fullmatch(r"\d{4}-\d{2}-\d{2}", version):
            return rates
    return None


def estimate_openai_cost_usd(
    llm_usage: Mapping[str, Mapping[str, Any]],
    request_usage: RequestUsage,
) -> float | None:
    """Estimate standard OpenAI token charges; return None if a model rate is unknown."""

    cost = 0.0
    has_usage = False

    for model, usage in llm_usage.items():
        input_tokens = int(usage.get("input_tokens", 0))
        output_tokens = int(usage.get("output_tokens", 0))
        details = usage.get("input_token_details", {})
        cached_tokens = int(details.get("cache_read", 0)) if isinstance(details, Mapping) else 0
        rates = _rates_for(model)
        if rates is None:
            return None

        input_rate, output_rate, cached_input_rate = rates
        uncached_tokens = max(input_tokens - cached_tokens, 0)
        cost += (
            uncached_tokens * input_rate
            + cached_tokens * cached_input_rate
            + output_tokens * output_rate
        ) / 1_000_000
        has_usage = has_usage or input_tokens > 0 or output_tokens > 0

    for model, token_count in request_usage.embedding_tokens.items():
        rates = _rates_for(model)
        if rates is None:
            return None
        cost += token_count * rates[0] / 1_000_000
        has_usage = has_usage or token_count > 0

    return cost if has_usage else None
