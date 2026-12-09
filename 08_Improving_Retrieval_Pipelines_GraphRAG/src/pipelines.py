"""The two systems under comparison, sharing one answerer so only *retrieval* differs.

  BaselineRAG : semantic-chunk hybrid retrieval (dense+BM25+cross-encoder) -> answer
  GraphRAG    : entity-link -> k-hop subgraph -> facts + source passages    -> answer

Identical question, identical model, identical prompt — the only variable is what
gets put in the context window. That's what makes the comparison fair.
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

_ANSWER_PROMPT = """You are a careful EU AI Act assistant. Answer the QUESTION using ONLY the CONTEXT.
Be specific and cite the Article or Annex you rely on. If the context does not contain the answer, say so plainly.

CONTEXT:
{context}

QUESTION: {question}

ANSWER:"""


class Answerer:
    """One chat-model answerer for both pipelines. Higher timeout to absorb the
    shared server's queue; no max_tokens cap (it's a reasoning model)."""

    def __init__(self, model=None, base=None, key=None, timeout: int = 600, temperature: float = 1.0):
        load_dotenv(Path(__file__).resolve().parents[1] / ".env")
        load_dotenv()
        self.model = model or os.getenv("LLM_MODEL")
        self.base = base or os.getenv("OPENAI_BASE_URL")
        self.key = key or os.getenv("OPENAI_API_KEY") or "EMPTY"
        self.timeout = timeout
        self.temperature = temperature
        self._client = None

    def _client_(self):
        if self._client is None:
            from openai import OpenAI
            self._client = OpenAI(base_url=self.base, api_key=self.key, timeout=self.timeout)
        return self._client

    def answer(self, question: str, context: str) -> str:
        from .llm import chat_retry
        msg = _ANSWER_PROMPT.format(context=context, question=question)
        r = chat_retry(self._client_(), model=self.model,
                       messages=[{"role": "user", "content": msg}],
                       temperature=self.temperature)
        return (r.choices[0].message.content or "").strip()


class BaselineRAG:
    def __init__(self, retriever, answerer: Answerer | None = None):
        self.retriever = retriever
        self.answerer = answerer or Answerer()

    def answer(self, question: str, *, top_n: int = 5):
        hits = self.retriever.retrieve(question, top_n=top_n)
        context = "\n\n".join(f"[{h.section_id}] {h.text}" for h in hits)
        return self.answerer.answer(question, context), {
            "sources": [h.section_id for h in hits], "context": context}


class GraphRAG:
    def __init__(self, kg, answerer: Answerer | None = None):
        self.kg = kg
        self.answerer = answerer or Answerer()

    def answer(self, question: str, *, hops: int = 2):
        context, seeds = self.kg.retrieve_context(question, hops=hops)
        # sources are the section ids cited in the serialized context
        srcs = [ln[1:ln.index("]")] for ln in context.splitlines()
                if ln.startswith("[") and "]" in ln]
        return self.answerer.answer(question, context), {
            "seeds": seeds, "sources": srcs, "context": context}
