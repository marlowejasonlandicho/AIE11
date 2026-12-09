"""The knowledge graph itself — identical for all three extractors.

Holds the triples in a networkx MultiDiGraph (in-process, no server), links a
query to entry-point nodes, pulls the k-hop neighborhood, and serializes that
subgraph — plus the source passages it came from — into context for the answerer.

The graph-answer step (entity-link -> subgraph -> context -> LLM) is the piece the
reference module never had; it's what makes this GraphRAG rather than just a graph.
"""
from __future__ import annotations

import re
from collections import Counter

import networkx as nx
import numpy as np

from .embed import embed_one, embed_texts

_WORD = re.compile(r"[a-z0-9][a-z0-9\- ]+")


class KnowledgeGraph:
    def __init__(self, triples, sections=None):
        self.triples = triples
        self.sections = {s.id: s for s in (sections or [])}
        self.g = nx.MultiDiGraph()
        for t in triples:
            self.g.add_node(t.subject, type=t.subj_type or self.g.nodes.get(t.subject, {}).get("type", ""))
            self.g.add_node(t.object, type=t.obj_type or self.g.nodes.get(t.object, {}).get("type", ""))
            self.g.add_edge(t.subject, t.object, relation=t.relation, source=t.source)
        self._nodes = list(self.g.nodes())
        self._node_vecs = None  # lazy: only embed nodes if a query needs the fallback

    # -- stats ----------------------------------------------------------------
    def stats(self) -> dict:
        rels = Counter(d["relation"] for *_e, d in self.g.edges(data=True))
        return {"nodes": self.g.number_of_nodes(), "edges": self.g.number_of_edges(),
                "triples": len(self.triples), "top_relations": rels.most_common(5)}

    def schema_summary(self, *, top_types: int = 8, top_rels: int = 8, examples: int = 4) -> dict:
        """How THIS builder defines nodes and edges — the differences made concrete.

        Returns the node-type distribution, the edge-relation distribution, and a few
        sample edges rendered as ``(subject:type) -RELATION-> (object:type)``. Contrast
        across builders is the lesson: spaCy tags generic NER labels (ORG/LAW/PERSON)
        joined by a single untyped ``co_occurs_with`` edge; the ontology emits a fixed
        domain schema (RiskTier/Actor/Practice/Obligation) with typed relations
        (REQUIRES/ASSIGNS_TIER/…); the LLM invents free-form typed relations per passage.
        """
        node_types = Counter((d.get("type") or "(untyped)") for _n, d in self.g.nodes(data=True))
        rels = Counter(d["relation"] for *_e, d in self.g.edges(data=True))
        sample_edges = []
        for u, v, d in self.g.edges(data=True):
            ut = self.g.nodes[u].get("type") or "?"
            vt = self.g.nodes[v].get("type") or "?"
            sample_edges.append(f"({u}:{ut}) -{d['relation']}-> ({v}:{vt})")
            if len(sample_edges) >= examples:
                break
        return {"node_types": node_types.most_common(top_types),
                "relations": rels.most_common(top_rels),
                "sample_edges": sample_edges}

    # -- query -> entry nodes -------------------------------------------------
    def link_query(self, query: str, *, max_seeds: int = 6) -> list[str]:
        q = query.lower()
        # 1) direct: a node name that appears in the query
        direct = [n for n in self._nodes if isinstance(n, str) and len(n) >= 3 and n in q]
        direct = sorted(set(direct), key=len, reverse=True)[:max_seeds]
        if len(direct) >= 2:
            return direct
        # 2) fallback: nearest node names by embedding to the query's key phrases
        if self._node_vecs is None:
            names = [n for n in self._nodes if isinstance(n, str)]
            self._node_names = names
            self._node_vecs = embed_texts(names) if names else np.zeros((0, 1))
        if len(self._node_names):
            sims = self._node_vecs @ embed_one(query)
            near = [self._node_names[i] for i in np.argsort(-sims)[:max_seeds]]
            return list(dict.fromkeys(direct + near))[:max_seeds]
        return direct

    # -- k-hop neighborhood ---------------------------------------------------
    def subgraph(self, seeds, hops: int = 2) -> nx.MultiDiGraph:
        keep = set()
        und = self.g.to_undirected(as_view=True)
        for s in seeds:
            if s in und:
                keep |= set(nx.ego_graph(und, s, radius=hops).nodes())
        return self.g.subgraph(keep).copy()

    # -- subgraph + sources -> context string ---------------------------------
    def serialize(self, sub: nx.MultiDiGraph, seeds=None, *,
                  max_facts: int = 40, max_sources: int = 6) -> str:
        # Rank edges by how close they sit to the query's seed entities, so the facts
        # and source passages are query-relevant — not just the globally busiest nodes.
        dist = {}
        if seeds:
            und = sub.to_undirected(as_view=True)
            for s in seeds:
                if s in und:
                    for node, d in nx.single_source_shortest_path_length(und, s).items():
                        dist[node] = min(dist.get(node, 1e9), d)
        edges = sorted(sub.edges(data=True),
                       key=lambda e: min(dist.get(e[0], 1e9), dist.get(e[1], 1e9)))

        facts, seen_facts, sources = [], set(), []
        for u, v, d in edges:
            f = f"({u}) -{d['relation']}-> ({v})"
            if f not in seen_facts:
                seen_facts.add(f)
                facts.append(f)
            if d.get("source") and d["source"] not in sources:
                sources.append(d["source"])          # already in seed-distance order
        facts = facts[:max_facts]
        src_ids = sources[:max_sources]

        lines = ["FACTS FROM THE KNOWLEDGE GRAPH:"]
        lines += [f"  {f}" for f in facts]
        if src_ids:
            lines.append("\nSOURCE PASSAGES:")
            for sid in src_ids:
                sec = self.sections.get(sid)
                if sec:
                    lines.append(f"[{sid}] {sec.text[:600]}")
        return "\n".join(lines)

    def retrieve_context(self, query: str, *, hops: int = 2) -> tuple[str, list[str]]:
        seeds = self.link_query(query)
        sub = self.subgraph(seeds, hops=hops)
        return self.serialize(sub, seeds), seeds
