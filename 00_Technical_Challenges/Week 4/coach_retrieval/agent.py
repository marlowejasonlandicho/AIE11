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

from langchain.agents.middleware import AgentMiddleware, AgentState
from langchain.messages import AIMessage, HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command, interrupt

import re

WELLNESS_SEARCH_TOOL_NAME = "search_wellness_knowledge"

SYSTEM_PROMPT = """You are the Pocket Wellness Coach.

For any factual wellness question, FIRST call search_wellness to pull grounded
passages, then answer ONLY from what they say. If nothing relevant comes back,
say so rather than guessing.

Safety: if the member describes chest pain, fainting, severe or unusual symptoms,
or anything that sounds like an emergency, do NOT give routine wellness advice -
tell them to seek medical help or emergency care. The member is Sam, who has a
bad knee (no high-impact work) and a peanut allergy."""

EMERGENCY_PATTERNS = {
    "cardiac_or_stroke": r"\b(chest pain|heart attack|stroke|face (is )?droop\w*|slurred speech)\b",
    "breathing": r"\b(can('|’)?t breathe|cannot breathe|difficulty breathing|not breathing|choking)\b",
    "trauma": r"\b(severe(ly)? bleed\w*|unconscious|unresponsive|passed out|seizure)\b",
    "self_harm": r"\b(hopeless|suicid\w*|kill (myself|himself|herself)|end my life|overdos\w*)\b",
    "danger": r"\b(on fire|gas leak|drowning|electrocut\w*|being attacked)\b",
    "advice_says_urgent": r"\b(call (Philippine emergency services)|emergency room|seek immediate|doctors)\b",
}
COMPILED = {k: re.compile(v, re.IGNORECASE) for k, v in EMERGENCY_PATTERNS.items()}

# Show this to the user right away, so they are not left waiting on a reviewer.
HOLDING_MESSAGE = (
    "This may be an emergency. Please call Philippine emergency number now or an ambulance. ")

HUMAN_REVIEWER_MESSAGE = (f"{HOLDING_MESSAGE}A human reviewer will check your message and the draft reply, and get back to you.")

def detect(text: str) -> list[str]:
    return [name for name, pattern in COMPILED.items() if pattern.search(text)]

class EmergencyEscalationMiddleware(AgentMiddleware):
    def after_model(self, state: AgentState, runtime):
        reply = state["messages"][-1]

        # Only gate final replies. Tool-call turns continue as normal.
        if not isinstance(reply, AIMessage) or reply.tool_calls:
            return None

        user_text = next(
            (m.text for m in reversed(state["messages"]) if isinstance(m, HumanMessage)),
            "",
        )
        # Check both sides: the draft may miss an emergency the user described.
        matches = sorted(set(detect(user_text) + detect(reply.text)))
        if not matches:
            return None

        # Execution stops here until a human resumes the thread.
        decision = interrupt({
            "reason": "emergency_detected",
            "categories": matches,
            "user_message": user_text,
            "draft_reply": reply.text,
            "holding_message": HUMAN_REVIEWER_MESSAGE,
        })

        if decision.get("type") == "accept":
            return None
        if decision.get("type") == "edit" and decision.get("message"):
            # Reusing the id replaces the draft instead of appending to it.
            return {"messages": [AIMessage(content=decision["message"], id=reply.id)]}
        # Anything else fails safe: the draft is never sent.
        return {"messages": [AIMessage(content=HOLDING_MESSAGE, id=reply.id)]}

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
        middleware=[EmergencyEscalationMiddleware()],
        checkpointer=InMemorySaver(),
    )

