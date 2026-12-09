"""The quantitative comparison the reference module never had.

A hand-built QA set over the EU AI Act, weighted toward **multi-hop** questions
(answers that live across several Articles) because that is exactly where a graph
should beat flat retrieval. Two metrics:

  - retrieval coverage (structural, no LLM): did the system surface the gold
    source Article(s)? `any_hit` and `coverage` (fraction of gold sources found).
  - answer correctness (LLM judge): is the answer right vs. the reference?

Gold source ids match `corpus.parse_sections` ("Article 16", "Annex III").
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

from dotenv import load_dotenv

# (id, question, type, gold_sources, reference answer)
QA_SET = [
    {"id": "q1", "type": "single", "gold": ["Article 99"],
     "question": "What is the maximum administrative fine for engaging in a prohibited AI practice under the EU AI Act?",
     "reference": "Up to 35 million euros or 7% of total worldwide annual turnover, whichever is higher (Article 99)."},
    {"id": "q2", "type": "single", "gold": ["Article 3"],
     "question": "Under the EU AI Act, what is an 'emotion recognition system'?",
     "reference": "An AI system that identifies or infers the emotions or intentions of natural persons on the basis of their biometric data (Article 3 definitions)."},
    {"id": "q3", "type": "single", "gold": ["Article 9"],
     "question": "What must a provider of a high-risk AI system establish to manage risks across its lifecycle?",
     "reference": "A risk management system — a continuous, iterative process run throughout the system's lifecycle (Article 9)."},
    {"id": "q4", "type": "multi", "gold": ["Article 5"],
     "question": "An AI system infers the emotions of employees in a workplace. Is it permitted, and under which provision?",
     "reference": "Prohibited: Article 5 bans inferring emotions in the workplace and education institutions, except for medical or safety reasons."},
    {"id": "q5", "type": "multi", "gold": ["Article 16", "Article 9", "Article 10"],
     "question": "What obligations must a provider meet before placing a high-risk AI system on the market?",
     "reference": "Per Article 16: a risk management system (Art 9), data governance (Art 10), technical documentation (Art 11), transparency (Art 13), human oversight (Art 14), conformity assessment, CE marking and registration."},
    {"id": "q6", "type": "multi", "gold": ["Article 5"],
     "question": "A public authority wants to score citizens' trustworthiness from their social behaviour and deny them services. Is this allowed?",
     "reference": "Prohibited: Article 5 bans social scoring that leads to unjustified or detrimental treatment."},
    {"id": "q7", "type": "multi", "gold": ["Article 14", "Article 26"],
     "question": "Who must ensure human oversight of a high-risk AI system — the provider, the deployer, or both — and where is each obligation set?",
     "reference": "Both: the provider must design the system to enable oversight (Article 14); the deployer must assign competent persons to actually exercise it (Article 26)."},
    {"id": "q8", "type": "multi", "gold": ["Article 50"],
     "question": "What transparency obligation applies to an AI chatbot interacting with people, and how does it differ from the obligations on a high-risk system?",
     "reference": "Article 50 requires informing people they are interacting with an AI system (and labelling synthetic content) — a lighter, limited-risk transparency duty distinct from the high-risk requirements such as Article 13."},
    {"id": "q9", "type": "multi", "gold": ["Article 5"],
     "question": "Is using real-time remote biometric identification in publicly accessible spaces for law enforcement banned outright?",
     "reference": "Generally prohibited under Article 5, with narrow exceptions where strictly necessary for specific objectives (e.g. targeted search for victims, preventing an imminent threat)."},
    {"id": "q10", "type": "single", "gold": ["Article 10"],
     "question": "What data governance practices must apply to the training data of a high-risk AI system?",
     "reference": "Article 10: training, validation and testing datasets must be relevant, representative, as free of errors as possible and complete, with examination for biases."},
    {"id": "q11", "type": "multi", "gold": ["Annex III", "Article 6"],
     "question": "An AI system evaluates students' learning outcomes and assigns grades. What risk tier is it, and what governs that classification?",
     "reference": "High-risk: Annex III lists education and vocational-training systems that evaluate learning outcomes as high-risk, classified under the Article 6 rules."},
    {"id": "q12", "type": "single", "gold": ["Article 26"],
     "question": "What must a deployer of a high-risk AI system do regarding its use and monitoring?",
     "reference": "Article 26: use it in line with the provider's instructions, assign human oversight, monitor operation, keep logs, and inform the provider/authorities of risks."},
    {"id": "q13", "type": "multi", "gold": ["Article 5"],
     "question": "Does the EU AI Act prohibit biometric categorisation that infers people's political opinions or sexual orientation?",
     "reference": "Yes: Article 5 prohibits biometric categorisation systems that deduce or infer sensitive attributes such as political opinions, religious beliefs or sexual orientation."},
    {"id": "q14", "type": "single", "gold": ["Article 12"],
     "question": "What record-keeping is required for a high-risk AI system, and which article sets it?",
     "reference": "Article 12: automatic recording of events (logs) over the lifetime of the system."},
]


def retrieval_metrics(gold, got) -> dict:
    gs, rs = set(gold), set(got)
    inter = gs & rs
    return {"any_hit": bool(inter), "coverage": (len(inter) / len(gs)) if gs else 0.0}


# --------------------------------------------------------------------------- #
# LLM judge (chat) — deferred until run time
# --------------------------------------------------------------------------- #
_JUDGE = """You are grading an answer about the EU AI Act against a reference answer.
Return ONLY a JSON object: {{"correct": true|false, "reason": "<short>"}}.
Mark correct=true if the answer conveys the same substantive conclusion as the reference
(the right verdict/obligation/article), even if worded differently. Minor omissions are fine;
a wrong verdict or wrong article is incorrect.

QUESTION: {q}
REFERENCE: {ref}
ANSWER: {ans}"""


class Judge:
    def __init__(self, model=None, base=None, key=None, timeout: int = 600):
        load_dotenv(Path(__file__).resolve().parents[1] / ".env")
        load_dotenv()
        self.model = model or os.getenv("RAGAS_MODEL") or os.getenv("LLM_MODEL")
        self.base = base or os.getenv("RAGAS_BASE_URL") or os.getenv("OPENAI_BASE_URL")
        self.key = key or os.getenv("OPENAI_API_KEY") or "EMPTY"
        self.timeout = timeout
        self._client = None

    def _client_(self):
        if self._client is None:
            from openai import OpenAI
            self._client = OpenAI(base_url=self.base, api_key=self.key, timeout=self.timeout)
        return self._client

    def score(self, q, ref, ans) -> bool:
        from .llm import chat_retry
        try:
            r = chat_retry(self._client_(), model=self.model, temperature=1.0,
                           messages=[{"role": "user", "content": _JUDGE.format(q=q, ref=ref, ans=ans)}])
            raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", (r.choices[0].message.content or "").strip())
            return bool(json.loads(raw).get("correct", False))
        except Exception:
            return False


def evaluate_pipeline(pipeline, *, judge: Judge | None = None, qa=QA_SET, num_threads: int = 6) -> dict:
    """Answer every QA item; return retrieval + correctness aggregates, split by type."""
    import concurrent.futures as cf

    def _one(item):
        ans, meta = pipeline.answer(item["question"])
        rm = retrieval_metrics(item["gold"], meta.get("sources", []))
        correct = judge.score(item["question"], item["reference"], ans) if judge else None
        return {"id": item["id"], "type": item["type"], **rm,
                "correct": correct, "answer": ans, "sources": meta.get("sources", [])}

    with cf.ThreadPoolExecutor(max_workers=num_threads) as pool:
        rows = list(pool.map(_one, qa))

    def agg(subset):
        n = len(subset) or 1
        out = {"n": len(subset),
               "any_hit": sum(r["any_hit"] for r in subset) / n,
               "coverage": sum(r["coverage"] for r in subset) / n}
        if all(r["correct"] is not None for r in subset) and subset:
            out["correct"] = sum(r["correct"] for r in subset) / n
        return out

    return {"overall": agg(rows),
            "multi": agg([r for r in rows if r["type"] == "multi"]),
            "single": agg([r for r in rows if r["type"] == "single"]),
            "rows": rows}
