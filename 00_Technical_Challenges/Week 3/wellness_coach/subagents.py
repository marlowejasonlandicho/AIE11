"""Pillar ③ - Delegation: specialists the coordinator can spawn.  ✏️ YOURS TO WRITE.

A single agent with "exercise + nutrition + sleep + research" crammed into one
prompt gets muddled and its context fills with everyone's tool output. The Deep
Agents answer (Task 7, Task 12) is **subagents**: the coordinator hands a sub-job
to a specialist that runs in its *own fresh context window* via the built-in
``task`` tool, and only the specialist's answer comes back - not its scratch work.

A subagent is just a dict. You return a list of them.

Reference: Deep Agents notebook, Task 7 (``research_subagent`` / ``writing_subagent``)
and Task 12 (the ``specialist(...)`` helper building three domain experts).
"""

from __future__ import annotations

from langchain_openai import ChatOpenAI


def build_specialists(worker: ChatOpenAI, tools: list | None = None) -> list[dict]:
    """Return **at least two** specialist subagent definitions.

    Each specialist is a dict with these keys:

        - ``name``:         short identifier the coordinator delegates to.
        - ``description``:  one line - *when* the coordinator should pick this one
                            (the coordinator routes on this, so make it crisp).
        - ``system_prompt``: the specialist's focused instructions, including
                            Sam's constraints (bad knee → no high-impact;
                            peanut allergy → no peanuts).
        - ``model``:        the ``worker`` model (cheap, context-isolated).
        - ``tools``:        (optional) tools this specialist may use, e.g. web
                            search or the guide tool from ``tools``.

    Args:
        worker: the cheap model to staff specialists with.
        tools: shared tools (guide search, web search) you may hand to specialists.

    Returns:
        A list of two or more such dicts. The 30-Day Challenge wants at least an
        **exercise** specialist and a **nutrition** specialist; a **mindfulness
        / sleep** one is a natural third.

    Hint:
        Keep each prompt narrow - that focus is the whole point. Copy the shape
        from Deep Agents Task 12's ``specialist(name, desc, expertise)`` helper,
        then write prompts in your own words.
    """
    def specialist(name, desc, expertise):
        return {
            "name": name,
            "description": desc,
            "system_prompt": (
                f"You are a {expertise} specialist for a wellness coach. "
                f"Give concise, evidence-based, practical guidance. "
                f"Strictly take into the account the user's dietary restrictions, constraints, and medical condition. "
                f"Use web search for current facts. "
            ),
            "tools": tools,
            "model": worker,
        }

    specialists = [
        specialist("exercise-specialist", "Workout programming and knee-safe fitness guidance.", "exercise science"),
        specialist("nutrition-specialist", "Meal ideas and dietary guidance (allergy-aware).", "nutrition"),
        specialist("mindfulness-specialist", "Stress, sleep, and mental-wellness techniques.", "mindfulness"),
    ]

    return specialists