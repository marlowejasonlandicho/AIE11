<p align="center" draggable="false"><img src="https://github.com/AI-Maker-Space/LLM-Dev-101/assets/37101144/d1343317-fa2f-41e1-8af1-1dbb18399719"
     width="200px"
     height="auto"/>
</p>

## <h1 align="center" id="heading">Session 6: Harness Engineering</h1>

### [Quicklinks](https://github.com/AI-Maker-Space/AIE11/tree/main/00_AIE_Quicklinks)

| 📰 Session | ⏺️ Recording | 🖼️ Slides | 📝 Technical Challenge | 📁 Feedback |
|:-----------------|:------------|:----------|:----------------------|:------------|
 |                  |               |            |                          |               |

### Outline:

In Session 3 the coach got a **toolbox** (`create_agent`), in Session 4 you wired its **loop** by hand with LangGraph, and in Session 5 you gave it a **memory** - but it still did its whole job in **one context window**. This session is about the **harness**: the engineering *around* the agent loop that lets it run long, complex, multi-step jobs without drowning in its own context. You build the four pillars one at a time, then compose them into one complete Wellness Deep Agent that *spawns* subagents. Same wellness use case and cloud models as Sessions 3-5 (`gpt-5.6-sol` coordinator, `gpt-5.4-mini` subagents).

The four pillars, each fighting the same enemy - a context window that fills up and derails a long task:

- **① Planning** - the agent writes a plan it can track (`TodoListMiddleware` and the `write_todos` tool).
- **② Context management** - keep the window small (a folder-scoped filesystem + summarization / context editing).
- **③ Delegation** - hand sub-jobs to fresh context windows (subagents via the built-in `task` tool).
- **④ Memory** - remember across sessions (the Session 5 store, wired into the harness through tools).

...plus web search (Tavily), skills (on-demand `SKILL.md` playbooks), observability (LangSmith), and the CLI (`mda`, which replaces the deprecated `deepagents-cli`).

🤜 BREAKOUT ROOM #1:
- Task 1: Dependencies & Setup
- Task 2: Planning with a Todo List
- Task 3: Offloading Context to a Filesystem
- Task 4: Your First Deep Agent
- Task 5: Web Research with Tavily
- Task 6: Context Engineering for Long Runs

🤜 BREAKOUT ROOM #2:
- Task 7: Subagent Spawning (Delegation)
- Task 8: Long-Term Memory Across Sessions
- Task 9: Skills - On-Demand Capabilities
- Task 10: Observability with LangSmith
- Task 11: The Deep Agents CLI (`mda`)
- Task 12: The Complete Wellness Deep Agent

### Steps to Run:

1. Install `uv` - see the [Initial Setup guide](../00_Docs/Prerequisites/Initial_Setup/README.md).
2. Run `uv sync`. This folder is pinned to **Python 3.14** (via `.python-version`) because `deepagents-code` requires it; `uv sync` picks it automatically.
3. Copy `.env.example` to `.env` and add your OpenAI key (see [API Keys & `.env`](#api-keys--env)). Optionally add a Tavily key (Task 5) and uncomment the `LANGSMITH_*` lines (Task 10).
4. Open `Deep_Agents.ipynb` and select `.venv` as your kernel.

## API Keys & `.env`

This folder reads your keys from a **`.env` in this folder** - each project keeps its own, so keys stay scoped per project.

```bash
cp .env.example .env
# then edit .env and set OPENAI_API_KEY=sk-...
# optional: TAVILY_API_KEY=tvly-...   (Task 5 - free at https://tavily.com)
# optional: uncomment the LANGSMITH_* lines to turn on tracing
```

The notebook calls `load_dotenv()` and reads the file automatically (prompting once if no `.env` exists). `.env` is gitignored, so your keys are never committed - only the `.env.example` template is tracked.

> **Models.** The notebook uses the same course proxy as Sessions 3-5: `gpt-5.6-sol` as the coordinator and `gpt-5.4-mini` for subagents. Deep Agents defaults to Anthropic models; we point every model at the OpenAI proxy by passing `ChatOpenAI` instances explicitly.

### Starting Claude Code or Codex in this folder

`cd` into the folder and launch the agent:

```bash
cd 06_Harnerss_Engineering
claude      # or: codex
```

**You don't need this folder's `.env` for the agent itself.** Claude Code signs in to your Anthropic account (or `ANTHROPIC_API_KEY`); Codex signs in to your OpenAI account (or `OPENAI_API_KEY`). The `OPENAI_API_KEY` in `.env` is for the **application code** - the notebook's model calls - not the agent.

# Build 🏗️

Run the notebook! Work through `Deep_Agents.ipynb` top to bottom and complete the activities inside. You'll build the four harness pillars - planning, context management, delegation, and memory - one at a time, then compose them into one complete Wellness Deep Agent that *spawns* subagents, researches with Tavily, follows skills, and remembers Sam across sessions. The `skills/` folder ships two `SKILL.md` playbooks (`wellness-assessment`, `meal-planner`) loaded on demand in Task 9, and `data/HealthWellnessGuide.txt` is the shared knowledge base.

# Ship 🚢 & Share 🚀 - Technical Challenge 3

The graded **Sessions 5-6 Technical Challenge** builds on this notebook together with Session 5 (memory): **[Technical Challenge 3 →](../00_Technical_Challenges/Week%203/README.md)** - take the Deep Agents capstone out of the notebook and ship it as a runnable deep, multi-agent wellness coach with memory that plans and runs a 30-day challenge from your terminal.

# References & Further Reading

New to the stack? **[The Four Layers of LangChain Abstraction →](./Four_Layers_of_Abstraction.md)** is a short conceptual companion that shows where the Deep Agents harness sits on top of `create_agent`, LangGraph, and the raw building blocks.

The notebook's **📖 Official Documentation** section has the full list with per-task pointers. The essentials:

**Deep Agents & the harness**
- [Deep Agents overview](https://docs.langchain.com/oss/python/deepagents/overview), [Subagents](https://docs.langchain.com/oss/python/deepagents/subagents), [LangChain middleware](https://docs.langchain.com/oss/python/langchain/middleware)
- Anthropic: [Building effective agents](https://www.anthropic.com/research/building-effective-agents), [Effective context engineering](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents), [How we built our multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system)

**Memory patterns behind the pillars**
- [Voyager](https://arxiv.org/abs/2305.16291) and [Agent Workflow Memory](https://arxiv.org/abs/2409.07429) - procedural memory / skills learned from experience
- [Introduction to Claude Skills](https://platform.claude.com/cookbook/skills-notebooks-01-skills-introduction) - skills as portable playbooks (Task 9)
- [MemGPT: Towards LLMs as Operating Systems](https://arxiv.org/abs/2310.08560) - OS-style tiered memory (the filesystem + store, Tasks 3 and 8)
