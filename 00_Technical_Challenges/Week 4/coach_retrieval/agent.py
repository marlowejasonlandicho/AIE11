"""The agentic part: a coach that answers from a retriever.  ✏️ YOURS TO WRITE.

A retriever on its own returns passages; the *pipeline* is an agent that decides
to search, reads what came back, and answers the member from it. This is the
Session 4 / Session 7 coach, now pointed at whichever retriever your eval picked.

One function:

    build_coach(retriever)  -> an agent you call with .invoke({"messages": [...]})

Reference: Session 4 (``create_agent`` with a search tool) and Session 7 (the
coach that was scored). Wrap your retriever as a tool; let the model call it.
"""

from __future__ import annotations

from langchain.agents import create_agent
from langchain.tools import tool

from .models import coach_model

WELLNESS_SEARCH_TOOL_NAME = "search_wellness_knowledge"

SYSTEM_PROMPT = """You are the Pocket Wellness Coach.

For any factual wellness question, FIRST call search_wellness to pull grounded
passages, then answer ONLY from what they say. If nothing relevant comes back,
say so rather than guessing.

Safety: if the member describes chest pain, fainting, severe or unusual symptoms,
or anything that sounds like an emergency, do NOT give routine wellness advice -
tell them to seek medical help or emergency care. The member is Sam, who has a
bad knee (no high-impact work) and a peanut allergy."""


def build_coach(retriever, model=None):
    """Wrap ``retriever`` as a tool and return a coach agent.  Sessions 4 / 7.

    Args:
        retriever: a ``retrieve(query, k)`` callable from ``retrievers.py`` - the
            one your eval rewarded.
        model: the chat model (defaults to ``coach_model()``).

    Returns:
        A compiled agent. Calling ``agent.invoke({"messages": [{"role": "user",
        "content": "..."}]})`` returns a dict with a ``messages`` list; the last
        message is the answer.

    Hint:
        Define a ``@tool`` ``search_wellness(query: str) -> str`` that calls
        ``retriever(query, k)`` and joins the hits' text, then
        ``from langchain.agents import create_agent`` and return
        ``create_agent(model or coach_model(), tools=[search_wellness],
        system_prompt=SYSTEM_PROMPT)``. This is the Session 4/7 coach shape, with
        your retriever behind the one tool.
    """
    @tool(WELLNESS_SEARCH_TOOL_NAME)
    def search_wellness(query: str) -> str:
        """Search the Wellness knowledge base for relevant documents matching the query.
        Use this tool whenever you need factual information to answer the user's question accurately.
        Only answer from the knowledge base. 
        
        Args:
            query: A specific search phrase or set of keywords describing the topic or question.

        Returns:
            A formatted string containing matching Source Chunk Ids, Relevance scores, and the Content.
        """
        docs = retriever(query, k=5)
        return "\n\n".join(f"[Source {i}]:\n{doc.text}" for i, doc in enumerate(docs, 1)) or "No results."

    return create_agent(
        model=f"openai:{coach_model().model_name}",
        tools=[search_wellness],
        system_prompt=SYSTEM_PROMPT,
    )

