"""Pillars ①②  + the capstone assembly.  ✏️ YOURS TO WRITE.

This is Deep Agents Task 12 - the one ``create_deep_agent`` call that wires all
four pillars together into the Pocket Wellness Coach:

    ① Planning            -> TodoListMiddleware (the write_todos tool)
    ② Context management  -> the filesystem backend (given, in models.py)
                             + SummarizationMiddleware + ContextEditingMiddleware
    ③ Delegation          -> subagents (subagents.py)
    ④ Memory              -> the store's two tools (memory.py)

    ...plus skills (the shipped skills/ library) and a local guide tool + web
    search as the two grounding sources.

Two functions:

    build_middleware(worker)              -> Pillars ① and ②
    build_wellness_agent(user_id=...)     -> the whole coach

Reference: Deep Agents notebook, Task 2 (TodoListMiddleware), Task 6
(Summarization + ContextEditing), and Task 12 (the complete agent).
"""

from __future__ import annotations
from pathlib import Path
from langchain.agents.middleware import TodoListMiddleware, SummarizationMiddleware, ContextEditingMiddleware, ClearToolUsesEdit
from deepagents import create_deep_agent

from .knowledge import make_guide_tool
from .memory import build_store, build_postgres_store, make_memory_tools
from .models import coordinator_model, make_backend, worker_model
from .subagents import build_specialists
from .tools import build_web_search_tool

# SKILLS_DIR = str((Path(__file__).parent.parent / "skills").absolute())
SKILLS_DIR = str((Path(__file__).parent.parent).absolute())

SYSTEM_PROMPT = """You are the Pocket Wellness Coach - a deep agent running a \
30-Day Wellness Challenge for the user.

user_id: {user_id}

WORKFLOW for any non-trivial request:
1. recall_preferences to load what you already know about the user.
2. write_todos to lay out the steps, and keep it updated as you work. Prefix the file name with the user_id to avoid collisions if multiple users run the challenge in the same workspace.
3. Delegate domain work to your specialists via the task tool instead of doing
   it all yourself.
4. Follow a skill's SKILL.md when the request matches one. When the skill assumes a file name, prefix it with the user_id to avoid collisions if multiple users run the challenge in the same workspace.
5. Offload long outputs - the 30-day plan, each daily check-in, the weekly
   report - to their own files in the workspace so the chat stays focused. Prefix the file name with the user_id to avoid collisions if multiple users run the challenge in the same workspace.
6. remember_preference whenever the user shares a durable goal, constraint,
   injury, allergy, or preference.
7. Finish with a short summary and the list of files you wrote.

NOTE:
If user_id is sam, he has a bad knee (no high-impact work) and a peanut allergy.
Other user_ids may have different constraints, so the coach must always check the user_id and apply the correct constraints."""

def build_middleware(worker) -> list:
    """Return the middleware stack - Pillars ① (planning) and ② (context).

    Args:
        worker: the cheap model, used to run summarization so recaps are cheap.

    Returns:
        A list containing, at minimum:

        - a ``TodoListMiddleware()`` - Pillar ①, adds the ``write_todos`` tool so
          the coach plans the 30 days instead of improvising;
        - a ``SummarizationMiddleware(model=worker, trigger=..., keep=...)`` -
          Pillar ②, recaps old turns once history gets long;
        - (recommended) a ``ContextEditingMiddleware(edits=[ClearToolUsesEdit(
          ...)])`` - clears the heavy bodies of old tool results.

    Hint:
        A 30-day, multi-step, many-tool run is exactly what overflows a plain
        loop. Copy the stack from Deep Agents Task 6 and pick your own
        ``trigger`` / ``keep`` numbers - then justify them in DECISIONS.md.
    """
    return [
        TodoListMiddleware(),
        SummarizationMiddleware(
            model=worker, 
            trigger=("tokens", 6000), 
            keep=("messages", 14)),
        ContextEditingMiddleware(
            edits=[ClearToolUsesEdit(trigger=6000, keep=3)]),
    ]


def build_wellness_agent(user_id: str = "sam"):
    """Assemble the complete Wellness Deep Agent - all four pillars in one call.

    Wire together the pieces the other modules give you and hand them to
    ``create_deep_agent``:

        - ``model``       = ``coordinator_model()``
        - ``backend``     = ``make_backend()``          (Pillar ②, given)
        - ``tools``       = the guide tool (``make_guide_tool()``), optional web
                            search, and the two memory tools
                            (``make_memory_tools(build_store(), user_id)``) - Pillar ④
        - ``subagents``   = ``build_specialists(worker_model(), tools=...)`` - Pillar ③
        - ``skills``      = ``[SKILLS_DIR]``
        - ``middleware``  = ``build_middleware(worker_model())`` - Pillars ①②
        - ``system_prompt`` = ``SYSTEM_PROMPT``

    Args:
        user_id: whose long-term memory this coach reads and writes.

    Returns:
        The compiled deep agent (call ``.invoke({"messages": [...]})`` on it).

    Hint:
        This is Deep Agents Task 12. ``from deepagents import create_deep_agent``.
        The store is NOT a ``create_deep_agent`` argument - it reaches the agent
        only through the two memory tools that close over it, so build the store
        once here and pass its tools in ``tools=``.
    """
    web_search_tool = build_web_search_tool()

    return create_deep_agent(
        model=coordinator_model(),
        backend=make_backend(SKILLS_DIR),
        tools=[make_guide_tool(), web_search_tool, *make_memory_tools(build_postgres_store(), user_id)],
        subagents=build_specialists(worker_model(), tools=[make_guide_tool(), web_search_tool]),
        skills=["/skills/"],
        middleware=build_middleware(worker_model()),
        system_prompt=SYSTEM_PROMPT.format(user_id=user_id)
        # system_prompt=SYSTEM_PROMPT
    )