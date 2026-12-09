#!/usr/bin/env python3
"""Architecture diagrams for Improving_Retrieval_Pipelines_GraphRAG.ipynb.

House DSL. Render + inline with the skill pipeline:

    python .claude/skills/build-session-notebook/scripts/render_diagrams.py \
        --folder 08_Improving_Retrieval_Pipelines_GraphRAG --defs images/diagrams.py
"""
from svg_diagrams import box, pill, chip, arrow, cylinder, label, frame, badge


def _row(b, y, shape, shape_variant, retr, retr_variant, n=None):
    b.append(box(24, y, 210, 46, shape, shape_variant, rx=10, fs=11.5))
    b.append(arrow(234, y + 23, 300, y + 23, "ah7"))
    b.append(box(300, y, 420, 46, retr, retr_variant, rx=10, fs=11.5))
    if n is not None:
        b.append(badge(300, y, n))


def overview():
    b = []
    _row(b, 78, "unstructured text", "sky", "dense  ·  BM25  ·  hybrid (RRF)  ·  rerank", "indigo")
    _row(b, 142, "entities + relationships", "sky", "GraphRAG  -  answer from the k-hop neighbourhood", "indigo")
    _row(b, 206, "a relational database", "sky", "semantic layer  ->  text-to-SQL (served over MCP)", "indigo")
    label(0, 0, "")  # no-op keep import
    frame("overview",
          "Three shapes of data, three retrievals",
          "Match the retrieval to the shape of the data - and measure which one fits.",
          268, "".join(b))


def flow(name, title, subtitle, steps, height=170):
    """A simple left-to-right pipeline of labelled boxes."""
    b = []
    variants = ["sky", "indigo", "amber", "emerald", "rose", "neutral"]
    n = len(steps)
    x, y, w, gap = 24, 92, 150, 22
    for i, step in enumerate(steps):
        b.append(box(x, y, w, 52, step, variants[i % len(variants)], rx=10, fs=11))
        if i < n - 1:
            b.append(arrow(x + w, y + 26, x + w + gap, y + 26, "ah7"))
        x += w + gap
    frame(name, title, subtitle, height, "".join(b))


def task6():
    b = []
    b.append(box(24, 100, 150, 52, "Articles + Annexes", "sky", rx=10, fs=11))
    b.append(arrow(174, 126, 206, 126, "ah7"))
    b.append(box(206, 82, 150, 30, "spaCy co-occurrence", "neutral", rx=8, fs=10))
    b.append(box(206, 116, 150, 30, "typed ontology", "amber", rx=8, fs=10))
    b.append(box(206, 150, 150, 30, "LLM extractor", "indigo", rx=8, fs=10))
    b.append(arrow(356, 131, 388, 131, "ah7"))
    b.append(box(388, 108, 150, 46, "knowledge graph", "emerald", rx=10, fs=11))
    b.append(arrow(538, 131, 570, 131, "ah7"))
    b.append(box(570, 108, 166, 46, "what a node + edge MEAN", "rose", rx=10, fs=10.5))
    frame("task-6", "Build the graph three ways",
          "Same Articles in; the extractor is the only thing that varies - and the edge vocabulary is the design decision.",
          196, "".join(b))


def task7():
    b = []
    b.append(box(24, 110, 120, 44, "question", "sky", rx=10, fs=11))
    b.append(arrow(144, 132, 176, 100, "ah7"))
    b.append(arrow(144, 132, 176, 170, "ah7"))
    b.append(box(176, 80, 300, 46, "GraphRAG: link seeds -> k-hop subgraph -> facts + sources", "indigo", rx=10, fs=10))
    b.append(box(176, 150, 300, 46, "baseline: semantic chunks -> hybrid -> rerank", "neutral", rx=10, fs=10))
    b.append(arrow(476, 103, 540, 125, "ah7"))
    b.append(arrow(476, 173, 540, 141, "ah7"))
    b.append(box(540, 110, 196, 46, "same model, same prompt -> answer", "emerald", rx=10, fs=10.5))
    b.append(arrow(638, 156, 638, 182, "ah7"))
    b.append(box(540, 182, 196, 40, "measure: coverage + judge, by hop", "amber", rx=10, fs=10))
    frame("task-7", "GraphRAG vs a steelman baseline",
          "Only the retrieval differs - then split the score single-hop vs multi-hop, where a graph should pull its weight.",
          240, "".join(b))


def task8():
    b = []
    b.append(box(24, 100, 150, 52, "SQLAlchemy models", "sky", rx=10, fs=11))
    b.append(arrow(174, 126, 206, 126, "ah7"))
    b.append(box(206, 100, 160, 52, ["annotate each model:", "meaning · synonyms", "rules · concepts"],
                 "indigo", rx=10, fs=10))
    b.append(arrow(366, 126, 398, 126, "ah7"))
    b.append(box(398, 100, 150, 52, "semantic layer", "emerald", rx=10, fs=11))
    b.append(arrow(548, 115, 580, 100, "ah7"))
    b.append(arrow(548, 137, 580, 152, "ah7"))
    b.append(box(580, 82, 156, 34, "export: md / json / ossie", "amber", rx=9, fs=10))
    b.append(box(580, 134, 156, 34, "lint: catch SQL traps", "rose", rx=9, fs=10))
    frame("task-8", "The semantic layer",
          "Write what the schema MEANS next to the schema - then the meaning is exportable to an agent and checkable by a linter.",
          196, "".join(b))


def task9():
    b = []
    b.append(box(24, 108, 150, 48, "semantic layer", "emerald", rx=10, fs=11))
    b.append(arrow(174, 132, 206, 132, "ah7"))
    b.append(box(206, 92, 170, 80, [], "amber", rx=12))
    b.append(label(222, 110, "MCP server", fs=11, bold=True, fill="#92400e", anchor="start"))
    b.append(box(218, 118, 146, 22, "get_schema_context()", "neutral", rx=7, fs=9.5))
    b.append(box(218, 144, 146, 22, "run_sql()", "neutral", rx=7, fs=9.5))
    b.append(arrow(376, 132, 408, 132, "ah7"))
    b.append(box(408, 108, 150, 48, "text-to-SQL agent", "indigo", rx=10, fs=11))
    b.append(arrow(558, 132, 590, 132, "ah7"))
    b.append(cylinder(590, 112, 146, 40, "database", "sky"))
    b.append(label(483, 176, "reads MEANING first, then writes SQL that doesn't double-count", fs=10, fill="#475569"))
    frame("task-9", "Serve the layer over MCP",
          "The tool is the meaning: any agent reads the schema's meaning, then writes correct SQL.",
          206, "".join(b))


def graph_vocab():
    """What a node and an edge MEAN in each builder - the same three entities,
    three different node/edge vocabularies."""
    b = []
    nodes = ["high-risk system", "human oversight", "deployer"]
    rows = [
        ("neutral", ["spaCy", "co-occurrence"], ["(untyped)", "(untyped)", "(untyped)"],
         ["co_occurs_with", "co_occurs_with"]),
        ("amber", ["ontology", "hand-built"], ["(RiskTier)", "(Obligation)", "(Actor)"],
         ["REQUIRES", "SUBJECT_TO"]),
        ("indigo", ["LLM", "extractor"], ["(untyped)", "(untyped)", "(untyped)"],
         ["MUST_ENSURE", "ASSIGNED_TO"]),
    ]
    xs, ws = [116, 346, 576], [120, 120, 162]
    for (variant, hdr, types, edges), y in zip(rows, [76, 146, 216]):
        cy = y + 20
        b.append(box(16, y, 92, 40, hdr, variant, rx=9, fs=9.5))
        for name, typ, x, w in zip(nodes, types, xs, ws):
            b.append(box(x, y, w, 40, [name, typ], variant, rx=10, fs=10))
        b.append(arrow(xs[0] + ws[0], cy, xs[1], cy, text=edges[0]))
        b.append(arrow(xs[1] + ws[1], cy, xs[2], cy, text=edges[1]))
    frame("graph-vocab", "Same entities, three vocabularies",
          "Same three entities every row - only the node types and edge names change. "
          "The edge vocabulary is the design decision.",
          286, "".join(b))


if __name__ == "__main__":
    overview()
    flow("task-1", "Dense vector retrieval",
         "Embed every chunk; return the nearest neighbours by meaning. The baseline worth beating.",
         ["query", "embed", "vector store", "top-k by cosine"])
    flow("task-2", "BM25 sparse lexical retrieval",
         "Score by exact term overlap, so a rare acronym lands its glossary entry.",
         ["query", "tokenize", "BM25 index", "top-k by term overlap"])
    flow("task-3", "Hybrid retrieval via RRF",
         "Fuse two ranked lists by reciprocal rank - no comparable scores needed.",
         ["dense ranking", "BM25 ranking", "RRF fuse", "one merged list"])
    flow("task-4", "Retrieve-then-rerank",
         "A cross-encoder reads each query-document pair together and re-scores the candidates.",
         ["hybrid candidates", "cross-encoder (q + doc)", "re-score", "top-k"])
    flow("task-5", "Measure it with Session 7's evals",
         "Score every retriever on a reviewed set: structural recall, then judged relevancy.",
         ["4 retrievers", "reviewed eval set", "recall@k + DeepEval", "ranked winner"])
    task6()
    graph_vocab()
    task7()
    task8()
    task9()
    print("done.")
