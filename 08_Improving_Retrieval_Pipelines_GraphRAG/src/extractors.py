"""Build the knowledge graph THREE ways over the same Article/Annex sections.

Each extractor returns a list of `Triple`s; the graph builder is identical across
all three, so the *extractor* is the only thing that varies — which is the whole
point of the comparison.

  1. SpacyExtractor    - statistical NER + co-occurrence. Cheap, fast, domain-blind
                         (it tags ORGs and LAWs, not "high-risk AI system").
  2. OntologyExtractor - a hand-built EU-AI-Act schema matched by rules. Precise and
                         typed, but only finds what the schema anticipates. No LLM.
  3. LLMExtractor      - the model reads each section and emits typed triples. Flexible,
                         catches nuance, costs calls, can drift. (Runs on the chat model.)
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from functools import lru_cache


@dataclass
class Triple:
    subject: str
    relation: str
    object: str
    source: str = ""          # section id the edge came from
    subj_type: str = ""
    obj_type: str = ""


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip().lower()


# --------------------------------------------------------------------------- #
# 1. spaCy NER + co-occurrence
# --------------------------------------------------------------------------- #
_KEEP = {"ORG", "PERSON", "GPE", "PRODUCT", "WORK_OF_ART", "EVENT", "LAW", "NORP", "FAC", "LOC"}


@lru_cache(maxsize=1)
def _nlp(model: str = "en_core_web_sm"):
    import spacy
    return spacy.load(model, disable=["lemmatizer", "textcat"])


class SpacyExtractor:
    name = "spacy"

    def __init__(self, model: str = "en_core_web_sm", max_chars: int = 8000):
        self.model = model
        self.max_chars = max_chars

    def extract(self, sections) -> list[Triple]:
        from itertools import combinations
        nlp = _nlp(self.model)
        triples, seen = [], set()
        for sec in sections:
            doc = nlp(sec.text[: self.max_chars])
            for sent in doc.sents:
                ents = []
                for e in sent.ents:
                    t = _norm(e.text)
                    if e.label_ in _KEEP and len(t) >= 3 and not t.isdigit():
                        ents.append((t, e.label_))
                uniq = list(dict.fromkeys(ents))
                for (a, la), (b, lb) in combinations(uniq, 2):
                    if a == b:
                        continue
                    key = (min(a, b), max(a, b), sec.id)
                    if key in seen:
                        continue
                    seen.add(key)
                    triples.append(Triple(a, "co_occurs_with", b, sec.id, la, lb))
        return triples


# --------------------------------------------------------------------------- #
# 2. Ontology (rule-based, domain schema) — no LLM
# --------------------------------------------------------------------------- #
# A small EU-AI-Act ontology: entity types and the phrases that signal them.
_ONTOLOGY = {
    "RiskTier": ["unacceptable risk", "high-risk", "high risk", "limited risk",
                 "minimal risk", "prohibited"],
    "Actor": ["provider", "deployer", "importer", "distributor",
              "authorised representative", "operator", "notified body"],
    "Practice": ["social scoring", "emotion recognition", "biometric categorisation",
                 "biometric categorization", "real-time remote biometric identification",
                 "remote biometric identification", "subliminal techniques",
                 "predictive policing", "facial recognition"],
    "Obligation": ["conformity assessment", "risk management system", "data governance",
                   "technical documentation", "human oversight", "transparency",
                   "record-keeping", "ce marking", "registration",
                   "quality management system", "post-market monitoring",
                   "fundamental rights impact assessment"],
}
# How the section's Article relates to each entity type.
_REL = {"RiskTier": "ASSIGNS_TIER", "Actor": "BINDS_ACTOR",
        "Practice": "ADDRESSES_PRACTICE", "Obligation": "REQUIRES"}

_REF = re.compile(r"\b(Article\s+\d+[a-z]?|Annex\s+[IVX]+)\b")


class OntologyExtractor:
    name = "ontology"

    def extract(self, sections) -> list[Triple]:
        triples, seen = [], set()

        def add(s, r, o, src, st, ot):
            key = (s, r, o, src)
            if key not in seen:
                seen.add(key)
                triples.append(Triple(s, r, o, src, st, ot))

        for sec in sections:
            low = sec.text.lower()
            art = sec.id  # "Article 5" / "Annex III"
            found_by_type: dict[str, list[str]] = {}
            for etype, phrases in _ONTOLOGY.items():
                hits = [p for p in phrases if p in low]
                # de-dup near-duplicates ("high-risk"/"high risk")
                norm_hits = list(dict.fromkeys(_norm(h) for h in hits))
                found_by_type[etype] = norm_hits
                for ent in norm_hits:
                    add(art, _REL[etype], ent, sec.id, "Article" if sec.kind == "article" else "Annex", etype)

            # Typed co-mention edges inside the section.
            for actor in found_by_type.get("Actor", []):
                for obl in found_by_type.get("Obligation", []):
                    add(actor, "SUBJECT_TO", obl, sec.id, "Actor", "Obligation")
            for prac in found_by_type.get("Practice", []):
                for tier in found_by_type.get("RiskTier", []):
                    add(prac, "CLASSIFIED_AS", tier, sec.id, "Practice", "RiskTier")

            # Cross-references to other Articles / Annexes.
            for ref in _REF.findall(sec.text):
                ref = re.sub(r"\s+", " ", ref).strip()
                if ref != art:
                    add(art, "REFERENCES", ref, sec.id, "Article", "Reference")
        return triples


# --------------------------------------------------------------------------- #
# 3. LLM triple extraction (runs on the chat model)
# --------------------------------------------------------------------------- #
_LLM_PROMPT = """You are a knowledge-graph extractor for EU AI Act legal text.
From the passage below, extract the key factual relationships as triples.

Return ONLY a JSON list of objects with keys "subject", "relation", "object".
- relation is a short UPPER_SNAKE_CASE verb phrase (e.g. CLASSIFIED_AS, REQUIRES, PROHIBITS, APPLIES_TO).
- Prefer domain entities (AI systems, actors like provider/deployer, risk tiers, obligations, articles) over generic words.
- 3 to 8 triples. No commentary, no code fences.

Passage (from {sid}):
{passage}"""


class LLMExtractor:
    name = "llm"

    def __init__(self, model=None, base=None, key=None, timeout: int = 600):
        import os
        from dotenv import load_dotenv
        from pathlib import Path
        load_dotenv(Path(__file__).resolve().parents[1] / ".env")
        load_dotenv()
        self.model = model or os.getenv("SDG_MODEL") or os.getenv("LLM_MODEL")
        self.base = base or os.getenv("OPENAI_BASE_URL")
        self.key = key or os.getenv("OPENAI_API_KEY") or "EMPTY"
        self.timeout = timeout
        self._client = None

    def _client_(self):
        if self._client is None:
            from openai import OpenAI
            self._client = OpenAI(base_url=self.base, api_key=self.key, timeout=self.timeout)
        return self._client

    def _one(self, sec) -> list[Triple]:
        from .llm import chat_retry
        msg = _LLM_PROMPT.format(sid=sec.id, passage=sec.text[:4000])
        try:
            r = chat_retry(self._client_(), model=self.model,
                           messages=[{"role": "user", "content": msg}],
                           temperature=1.0)  # no max_tokens cap
            raw = (r.choices[0].message.content or "").strip()
            raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw).strip()
            data = json.loads(raw)
        except Exception:
            return []
        out = []
        for d in data if isinstance(data, list) else []:
            if isinstance(d, dict) and all(k in d for k in ("subject", "relation", "object")):
                out.append(Triple(_norm(str(d["subject"])), str(d["relation"]).strip(),
                                  _norm(str(d["object"])), sec.id))
        return out

    def extract(self, sections, *, num_threads: int = 8) -> list[Triple]:
        import concurrent.futures as cf
        triples = []
        with cf.ThreadPoolExecutor(max_workers=num_threads) as pool:
            for res in pool.map(self._one, sections):
                triples.extend(res)
        return triples


EXTRACTORS = {"spacy": SpacyExtractor, "ontology": OntologyExtractor, "llm": LLMExtractor}
