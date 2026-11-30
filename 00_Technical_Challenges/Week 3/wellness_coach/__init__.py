"""Technical Challenge 3 - the Pocket Wellness Coach as a deep, multi-agent system.

Sessions 5 and 6 built the harness around the agent loop in a notebook: memory
(a checkpointer + a store), planning (a todo list), context management (a
sandboxed filesystem + summarization), and delegation (subagents). This package
takes that harness out of the notebook and turns it into a program you can run
from a terminal and show to someone.

Three of the four pillars are left as stubs for you to fill in:

    memory.py     ✏️  Pillar ④  - build_store, make_memory_tools
    subagents.py  ✏️  Pillar ③  - build_specialists
    agent.py      ✏️  Pillars ①②  - build_middleware, build_wellness_agent

Everything else (the CLI, the models, the sandboxed workspace, the local guide
tool) is wired for you. See the README.
"""
