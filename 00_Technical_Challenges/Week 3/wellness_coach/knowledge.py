"""A local grounding tool over the shipped wellness guide.  ✅ GIVEN.

Weeks 1 and 2 were about *retrieval* - you embedded this same guide and searched
it by cosine similarity. Week 3 is about the *harness*, not retrieval, so this is
deliberately not a vector store: it's a plain keyword scan over the guide's
paragraphs, wrapped as a tool the coach can call for grounded local facts.

It plays the role the guide played in Session 6: the *local* source, next to
Tavily's *web* source. Swapping this keyword tool for a real retriever (your
Week 2 Qdrant code) is a perfectly good Step 4 augmentation - but it is not the
point of this week, so you get a working version for free.
"""

from __future__ import annotations

from pathlib import Path

from langchain_core.tools import tool


def _load_paragraphs(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    return [p.strip() for p in text.split("\n\n") if p.strip()]


def make_guide_tool(data_dir: str | Path = "data"):
    """Return a ``search_guide`` tool that keyword-scans the local wellness guide.

    The agent calls this for grounded facts from the shipped guide. Returns the
    best-matching paragraphs (most query words in common), or a clear "nothing
    found" string so the coach can decide to decline or search the web instead.
    """
    data_path = Path(data_dir)
    txts = sorted(data_path.glob("*.txt"))
    if not txts:
        raise FileNotFoundError(f"No .txt corpus found in {data_path.absolute()}")
    paragraphs = _load_paragraphs(txts[0])

    @tool
    def search_guide(query: str) -> str:
        """Search the local wellness guide for paragraphs relevant to the query."""
        terms = {w.lower().strip(".,?!") for w in query.split() if len(w) > 3}
        scored = [
            (sum(t in para.lower() for t in terms), para) for para in paragraphs
        ]
        hits = [p for score, p in sorted(scored, reverse=True) if score > 0][:3]
        if not hits:
            return "(nothing in the local guide matched - try web search or decline)"
        return "\n\n---\n\n".join(hits)

    return search_guide
