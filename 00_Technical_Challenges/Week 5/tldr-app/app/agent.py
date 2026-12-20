"""The answer pipeline: a LangGraph state machine. A router picks answer / research / clarify; a tool-calling
agent researches the user's books; weakly supported answers can trigger an approved web search."""

import json
import operator
import os
import re
from collections.abc import Callable
from typing import Annotated, Any, TypedDict

from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.tools import BaseTool
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

from app.clients import chat_model, left
from app.tools import (
    make_done_tool,
    make_list_books_tool,
    make_read_pages_tool,
    make_search_books_tool,
)
from app.utility import Passage, ask_json, message_text, stop_research, where

AGENT_MAX_STEPS = int(os.getenv("AGENT_MAX_STEPS", "6"))  # tool-calling rounds per question
MAX_EVIDENCE = 8       # passages the answer is written from
RESERVE = 60           # seconds kept for drafting + the self-check (at most 40% of a smaller budget)

ROUTER_PROMPT = """You route messages for a research assistant over a user's library of books. 
    Pick one action:
        - "direct": greetings, thanks, small talk, or simple general questions you are certain about. 
            Put a 1-3 sentence reply in "reply", with no citations.
        - "retrieve": anything about what the books say, or a topic where the books are a better source than your memory. 
            Leave "reply" empty.
        - "clarify": the request is too vague to search well (for example "tell me about life"). 
            Put ONE short question in "reply". Use sparingly.
    Reply with JSON only: {"action": "direct" | "retrieve" | "clarify", "reply": "..."}"""

AGENT_PROMPT = """You research questions for a user using their library of books first.
    You gather evidence; you never write the answer yourself.
    Tools:
        - search_books: semantic search over the user's books. 
            Use the terminology a book would use. If results are weak, try other phrasings or split the question into sub-topics. 
            Pass "file" to search one book.
        - list_books: the books in the library. 
            Use it when the user names a book, or to target the right one.
        - read_pages: read a page range of one book (max 3 pages), for when a promising passage is cut off or needs its context.
        - done: finish. Give the question as a standalone question (resolve references to earlier messages) 
            and the IDs of the passages that best answer it, most relevant first (at most 8). 
            Use an empty list if nothing relevant was found.
    Choose one tool per turn. The tool node executes it, then you can inspect its result and choose again.
    Be efficient: call done as soon as the evidence is good enough."""

DRAFT_PROMPT = """You are a research assistant for a user. 
    Answer the question concisely using only the numbered passages from their books. 
    Cite inline as [n] using the numbers shown.
    If it involves a sample code, try to show one. 
    If the passages do not fully cover the question, say so plainly. 
    Never cite a number you were not given."""

NOT_COVERED = "I couldn't find anything about this in your books. Try different wording, or upload a book that covers it."

# ---------------------------------------------------------------------------------------------------------
# The answer pipeline as a LangGraph state machine:
#
#   route      decide: answer directly, research, or ask a clarifying question
#   agent      tool-calling researcher: picks book tools or done
#   tools      runs the agent's tool calls and collects passages        -> back to agent (AGENT_MAX_STEPS rounds)
#   draft      cited answer from the evidence the agent chose
#   fact_check is every claim supported by the evidence?  -> revise -> fact_check
#
# Every step respects the request deadline: research stops early to keep RESERVE seconds for the answer and
# its check, and optional steps are skipped when time runs short. Each step adds a line to `steps`, which the
# API streams to the browser as it happens.
# ---------------------------------------------------------------------------------------------------------
MAX_REVISIONS = int(os.getenv("MAX_REVISIONS", "1"))  # self-check rounds: revise + re-check


class AnswerState(TypedDict, total=False):
    # inputs
    history: list
    user: str
    deadline: float | None
    reserve: float        # seconds research leaves for the answer and its check
    # route
    action: str           # "direct" | "retrieve" | "clarify"
    reply: str            # direct answer or clarifying question
    # research
    messages: Annotated[list, add_messages]  # agent conversation, including tool calls and results
    continue_research: bool  # whether the agent executed tools and should ask for more evidence
    rounds: int           # tool rounds used
    pool: dict[str, Passage]  # passage ID ("B3", "W1") -> passage
    queries: list         # every search query (books and web)
    question: str         # standalone question, from the agent's done call
    sources: list[Passage]  # passages the answer is written from, numbered by position
    # answer + self-check
    answer: str
    verdict: dict | None  # {"verdict": "supported" | "partly" | "unsupported", "claims": [...]}
    checked_now: bool     # did the last fact_check produce a verdict for the current draft?
    revisions: int
    revised_now: bool
    steps: Annotated[list, operator.add]  # user-facing trace; parallel branches append to it


def start_node(state: AnswerState):
    try:
        llm_response = ask_json(state["deadline"], 15, ROUTER_PROMPT, state["history"])
        action, reply = llm_response.get("action"), str(llm_response.get("reply") or "").strip()
    except (json.JSONDecodeError, AttributeError, TypeError):  # malformed reply
        action, reply = "retrieve", ""

    if action not in ("direct", "clarify") or not reply:
        action = "retrieve"  # when unsure, look it up

    step = {
            "direct": "Answered directly without searching", 
            "clarify": "Asked a clarifying question",
            "retrieve": "Researching your books"
        }[action]
    
    return {
        "action": action, 
        "reply": reply, 
        "answer": reply if action == "direct" else "", 
        "steps": [step]
    }


def make_agent_node(tools: list[BaseTool]) -> Callable[[AnswerState], dict[str, Any]]:
    def agent_node(state: AnswerState) -> dict[str, Any]:
        if state["rounds"] >= AGENT_MAX_STEPS:
            return stop_research(state, f"Stopped researching after {state['rounds']} rounds of tool calls")

        if left(state["deadline"]) < state["reserve"] + 10:
            return stop_research(state, "Stopped researching to leave time for the answer")

        messages = state["messages"]
        if not messages:
            messages = [{"role": "system", "content": AGENT_PROMPT}] + state["history"]

        try:
            llm_response = chat_model(state["deadline"], 30).bind_tools(
                tools,
                tool_choice="required" if state["rounds"] == 0 else "auto",
                parallel_tool_calls=False,
            ).invoke(messages)
        except Exception:
            return stop_research(state, "The research model did not respond in time; using what was found so far")

        if not llm_response.tool_calls:
            return {"messages": [llm_response], **stop_research(state)}

        return {
            "messages": [llm_response],
            "continue_research": True,
        }

    return agent_node


def tool_error_message(error: Exception) -> str:
    return f"Error: {type(error).__name__}. Try something else."


def tool_round_node(state: AnswerState) -> dict[str, Any]:
    if not state["continue_research"]:
        return {}
    
    update: dict[str, Any] = {"rounds": state["rounds"] + 1}
    last_message = state["messages"][-1]
    if isinstance(last_message, ToolMessage) and last_message.status == "error":
        update["steps"] = [f"A {last_message.name} call failed"]
    return update


def draft_node(state: AnswerState):
    if not state["sources"]:
        return {"answer": NOT_COVERED}
    
    passages = "\n\n".join(f"[{i + 1}] ({where(source)})\n{source.text}" for i, source in enumerate(state["sources"]))
    
    llm_response = chat_model(state["deadline"], 25).invoke(
        [{"role": "system", "content": DRAFT_PROMPT}] + state["history"][:-1]
        + [{"role": "user", "content": f"Passages:\n{passages}\n\nQuestion: {state['question']}"}]
    )

    return {
        "answer": message_text(llm_response) or "",
        "steps": ["Wrote the answer from the evidence"]
    }


def fact_check_node(state: AnswerState):
    """Self-check: is every claim in the current draft backed by the passages?"""

    first = state["revisions"] == 0
    if left(state["deadline"]) <= (10 if first else 8):
        return {"checked_now": False}  # no time; a re-check keeps the earlier (more cautious) verdict
    
    llm_context = "\n\n".join(f"[{i + 1}] {source.text}" for i, source in enumerate(state["sources"]))

    try:
        judge_llm_response = chat_model(state["deadline"], 15, retry=False).bind(
            response_format={"type": "json_object"}
        ).invoke([
                {
                    "role": "system",
                    "content": (
                        "You fact-check an answer against source passages. "
                        'Reply with JSON only: {"verdict": "supported" | "partly" | "unsupported", '
                        '"unsupported_claims": ["<claim that no passage backs up>", ...]}. '
                        "Ignore citation formatting, and ignore statements that say the sources do not cover something."
                    ),
                },
                {
                    "role": "user",
                    "content": f"Passages:\n{llm_context}\n\nAnswer:\n{state["answer"]}",
                },
            ])
        message_content = json.loads(message_text(judge_llm_response))
        
        verdict = (
            message_content.get("verdict")
            if message_content.get("verdict") in ("supported", "partly", "unsupported")
            else "partly"
        )
        
        return {
            "verdict": {
                "verdict": verdict,
                "claims": [str(claim) for claim in message_content.get("unsupported_claims", [])][:6],
            }, 
            "checked_now": True
        }

    
    except Exception:
        return {"checked_now": False}

    # if judge_llm_response is None:
    #     return {"checked_now": False}
    
    # return {
    #     "verdict": judge_llm_response, 
    #     "checked_now": True
    # }

    
def revise_node(state: AnswerState):
    judge_llm_verdict = state["verdict"]["verdict"]
    if left(state["deadline"]) <= 18:
        return {
            "revised_now": False, 
            "steps": [f"Support check said \u201c{judge_llm_verdict}\u201d; skipped revising to answer in time"]
        }

    
    llm_context = "\n\n".join(f"[{i + 1}] {source.text}" for i, source in enumerate(state["sources"]))

    try:
        # answer = revise(state["answer"], state["verdict"]["claims"], state["sources"], state["deadline"])

        llm_response = chat_model(state["deadline"], 20, retry=False).invoke([
                {
                    "role": "system",
                    "content": (
                        "Rewrite the answer so every statement is supported by the passages. "
                        "Remove or clearly qualify the listed unsupported claims. "
                        "Stay concise and keep inline [n] citations."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"Passages:\n{llm_context}\n\nAnswer:\n{state["answer"]}\n\nUnsupported claims:\n- "
                        + "\n- ".join(state["verdict"]["claims"] or ["the answer as a whole"])
                    ),
                },
            ])
        
        answer = message_text(llm_response)
        
    except Exception:
        return {
            "revised_now": False, 
            "steps": [f"Support check said \u201c{judge_llm_verdict}\u201d, but revising took too long"]
        }
    
    return {
        "answer": answer, "revisions": state["revisions"] + 1, 
        "revised_now": True,
        "steps": [f"Support check said \u201c{judge_llm_verdict}\u201d, so I revised the answer"]
    }


def checked_node(state: AnswerState):
    return {}  # join point: the self-check branch is done


def finish_node(state: AnswerState):
    if not state["sources"]:
        return {}
    llm_verdict = state.get("verdict")
    
    return {
        "steps": [f"Final support check: {llm_verdict['verdict']}" if llm_verdict else "Support check skipped or could not run"]
    }


def after_route(state: AnswerState):
    return {
        "retrieve": "agent", 
        "clarify": END
    }.get(state["action"], "checked")


def after_agent(state: AnswerState):
    if not state["continue_research"] or not state["messages"]:
        return "draft"
    last_message = state["messages"][-1]
    return "tools" if isinstance(last_message, AIMessage) and last_message.tool_calls else "draft"


def after_tools(state: AnswerState):
    return "agent" if state["continue_research"] else "draft"


def after_draft(state: AnswerState):
    return "fact_check" if state["sources"] else "checked"


def after_fact_check(state: AnswerState):
    llm_verdict = state.get("verdict")
    needs_fix = state.get("checked_now") and llm_verdict and llm_verdict["verdict"] != "supported"
    return "revise" if needs_fix and state["revisions"] < MAX_REVISIONS else "checked"


def after_revise(state: AnswerState):
    return "fact_check" if state["revised_now"] else "checked"


def build_graph():
    state_graph = StateGraph(AnswerState)
    tools = [
        make_search_books_tool(),
        make_list_books_tool(),
        make_read_pages_tool(),
        make_done_tool(MAX_EVIDENCE),
    ]

    for name, fn in [
            ("start_node", start_node), 
            ("agent", make_agent_node(tools)),
            ("tools", ToolNode(tools, handle_tool_errors=tool_error_message)),
            ("tool_round", tool_round_node),
            ("draft", draft_node), 
            ("fact_check", fact_check_node), 
            ("revise", revise_node),
            ("checked", checked_node), 
            ("finish", finish_node)]:
        state_graph.add_node(name, fn)

    state_graph.add_edge(START, "start_node")
    state_graph.add_conditional_edges("start_node", after_route, ["agent", "checked", END])
    state_graph.add_conditional_edges("agent", after_agent, ["tools", "draft"])
    state_graph.add_edge("tools", "tool_round")
    state_graph.add_conditional_edges("tool_round", after_tools, ["agent", "draft", END])
    state_graph.add_conditional_edges("draft", after_draft, ["fact_check", "checked"])
    state_graph.add_conditional_edges("fact_check", after_fact_check, ["revise", "checked"])
    state_graph.add_conditional_edges("revise", after_revise, ["fact_check", "checked"])
    state_graph.add_edge("checked", "finish")
    state_graph.add_edge("finish", END)

    return state_graph.compile()


GRAPH = build_graph()


def answer_question(history, user, deadline=None, on_step=None):
    """Run the answer graph over `user`'s books. Also returns the exact passages the model saw (used by evals/).
    `deadline` is a time.monotonic() value (None = no limit); steps that would run past it are skipped.
    `on_step(text)` is called with each user-facing step as it happens (the API streams these)."""

    budget = left(deadline)
    
    init = {
        "history": history, 
        "user": user, 
        "deadline": deadline, 
        "reserve": min(RESERVE, 0.4 * budget),
        "action": "", 
        "reply": "", 
        "messages": [], 
        "continue_research": False,
        "rounds": 0, 
        "pool": {}, 
        "queries": [],
        "question": "", 
        "sources": [], 
        "answer": "", 
        "verdict": None, 
        "checked_now": False,
        "revisions": 0, 
        "revised_now": False, 
        "steps": []
    }
    
    state = init

    for mode, chunk in GRAPH.stream(init, {"recursion_limit": 3 * AGENT_MAX_STEPS + 3 * MAX_REVISIONS + 12}, 
                                    stream_mode=["updates", "values"]):
        if mode == "values":
            state = chunk
        elif on_step:
            for update in chunk.values():
                for step in (update or {}).get("steps", []):
                    on_step(step)

    mode = {"retrieve": "books"}.get(state["action"], state["action"])

    check = {
        "mode": mode, 
        "verdict": None, 
        "unsupported": [], 
        "revised": state["revisions"] > 0,
        "queries": state["queries"], "steps": state["steps"]
    }

    if mode == "clarify":
        return {
            "type": "clarify", 
            "text": state["reply"], 
            "sources": [], 
            "links": [], 
            "check": check,
            "contexts": []
        }

    answer, llm_verdict = state["answer"], state.get("verdict")
    
    if llm_verdict:
        check["verdict"] = llm_verdict["verdict"]
        check["unsupported"] = [] if llm_verdict["verdict"] == "supported" else llm_verdict["claims"]

    cited = {int(n) for n in re.findall(r"\[(\d+)\]", answer)}

    numbered = [
        {
            "n": i + 1, 
            "kind": source.kind,
            "file": source.file,
            "page": source.page,
            "label": source.label,
            "chapter": source.chapter,
            "url": source.url,
            "text": source.text[:300],
        }   for i, source in enumerate(state["sources"])
    ]
    
    shown = [x for x in numbered if x["n"] in cited] or numbered

    result = {
        "type": "answer", 
        "text": answer, 
        "sources": shown, 
        "links": [], 
        "check": check,
        "contexts": [source.text for source in state["sources"]]
    }

    if answer == NOT_COVERED or check["verdict"] in ("partly", "unsupported"):
        preview = {key: value for key, value in result.items() if key != "contexts"}
        return {
            "type": "web_approval",
            "text": (
                "I couldn't find an answer in your books. Would you like to search the web instead?"
                if answer == NOT_COVERED
                else "The book-based answer may be incomplete. Would you like to see it, or search the web instead?"
            ),
            "preview": preview,
            "check": check,
            "contexts": [],
        }

    return result
