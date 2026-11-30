"""Models and the sandboxed workspace - the parts that don't change.  ✅ GIVEN.

Same course proxy as Sessions 3–6:

  - COORDINATOR (``gpt-5.6-sol``)  - max capability; plans and delegates.
  - WORKER      (``gpt-5.4-mini``) - cheaper; staffs subagents and summarization.

Deep Agents defaults to Anthropic models, so we pass ``ChatOpenAI`` instances
explicitly (coordinator AND workers) to keep every call on the OpenAI proxy via
the Responses API. You should not need to edit this file.
"""

from __future__ import annotations

from pathlib import Path

from deepagents.backends import FilesystemBackend
from langchain_openai import ChatOpenAI

COORDINATOR_MODEL = "gpt-5.6-sol"
WORKER_MODEL = "gpt-5.4-mini"


def coordinator_model() -> ChatOpenAI:
    """The max-capability model that reasons, plans, and delegates."""
    return ChatOpenAI(model=COORDINATOR_MODEL, use_responses_api=True)


def worker_model() -> ChatOpenAI:
    """The cheaper model for subagents and summarization (high-volume steps)."""
    return ChatOpenAI(model=WORKER_MODEL, use_responses_api=True)


def make_backend(workspace: str | Path = "workspace") -> FilesystemBackend:
    """A sandboxed filesystem the agent's file tools are confined to.

    ``virtual_mode=True`` restricts every ``ls`` / ``read_file`` / ``write_file``
    call to this folder, so the agent can never touch anything outside it. This
    is Pillar ② (context management): long outputs - the 30-day plan, each daily
    check-in, the weekly report - live on disk instead of clogging the window.
    """
    root = Path(workspace)
    root.mkdir(exist_ok=True)
    return FilesystemBackend(root_dir=str(root.absolute()), virtual_mode=True)
