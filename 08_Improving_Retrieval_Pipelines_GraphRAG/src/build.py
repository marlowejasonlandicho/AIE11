"""Cached builders so the notebook reloads instead of recomputing.

The LLM graph (one model call per Article) and the answer/judge evaluations are
the slow parts — they cache to data/ and reload on re-run (the 06/08 pattern).
"""
from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from .corpus import parse_sections
from .extractors import EXTRACTORS, Triple
from .graph import KnowledgeGraph

_DATA = Path(__file__).resolve().parent.parent / "data"
_DATA.mkdir(exist_ok=True)


def _save(name, obj):
    (_DATA / name).write_text(json.dumps(obj, indent=1, default=str))


def _load(name):
    p = _DATA / name
    return json.loads(p.read_text()) if p.exists() else None


def build_graph(extractor_name: str, sections=None, *, force: bool = False) -> KnowledgeGraph:
    """Extract triples with the named extractor (cached) and return a KnowledgeGraph."""
    sections = sections or parse_sections()
    cache = f"graph_{extractor_name}.json"
    cached = None if force else _load(cache)
    if cached is not None:
        triples = [Triple(**t) for t in cached]
    else:
        extractor = EXTRACTORS[extractor_name]()
        triples = extractor.extract(sections)
        _save(cache, [asdict(t) for t in triples])
    return KnowledgeGraph(triples, sections)


def run_eval(name: str, pipeline, judge=None, *, force: bool = False) -> dict:
    """Evaluate a pipeline over the QA set (cached)."""
    from .eval import evaluate_pipeline
    cache = f"eval_{name}.json"
    cached = None if force else _load(cache)
    if cached is not None:
        return cached
    result = evaluate_pipeline(pipeline, judge=judge)
    _save(cache, result)
    return result
