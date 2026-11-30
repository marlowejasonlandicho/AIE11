<p align="center" draggable="false"><img src="https://github.com/AI-Maker-Space/LLM-Dev-101/assets/37101144/d1343317-fa2f-41e1-8af1-1dbb18399719"
     width="200px"
     height="auto"/>
</p>

## <h1 align="center" id="heading">Session 5: Agent Memory</h1>

### [Quicklinks](https://github.com/AI-Maker-Space/AIE11/tree/main/00_AIE_Quicklinks)

| 📰 Session | ⏺️ Recording | 🖼️ Slides | 📝 Technical Challenge | 📁 Feedback |
|:-----------------|:------------|:----------|:----------------------|:------------|
 |                  |               |            |                          |               |

### Outline:

In Session 3 the coach got a **toolbox** (`create_agent`), and in Session 4 you wired its **loop** yourself with LangGraph - but both woke up with amnesia every run. This session we give the Pocket Wellness Coach a **memory**. On the same LangGraph graph you already know, we add a **checkpointer** (short-term, within a conversation) and a **store** (long-term, across conversations), then build out the five **CoALA** memory types - short-term, long-term, semantic, episodic, and procedural - and finish with one agent that uses all five. Same wellness use case, same cloud models (`gpt-5.6-sol` + `text-embedding-3-small`).

🤜 BREAKOUT ROOM #1:
- Task 1: Short-Term Memory (checkpointer + `thread_id`)
- Task 2: Long-Term Memory (store + namespaces)
- Task 3: Context Management (trim + summarize)

🤜 BREAKOUT ROOM #2:
- Task 4: Semantic Memory (embeddings + search)
- Task 5: Episodic Memory (few-shot from past wins)
- Task 6: Procedural Memory (a self-improving agent)
- Task 7: The Unified Memory Agent (all five)

### Steps to Run:

1. Install `uv` - see the [Initial Setup guide](../00_Docs/Prerequisites/Initial_Setup/README.md).
2. Run `uv sync`.
3. Copy `.env.example` to `.env` and add your OpenAI key (see [API Keys & `.env`](#api-keys--env)).
4. Open `Agent_Memory.ipynb` and select `.venv` as your kernel.

## API Keys & `.env`

This folder reads your OpenAI key from a **`.env` in this folder** - each project keeps its own, so keys stay scoped per project.

```bash
cp .env.example .env
# then edit .env and set OPENAI_API_KEY=sk-...
```

The notebook calls `load_dotenv()` and reads it automatically (prompting once if no `.env` exists). `.env` is gitignored, so your key is never committed - only the `.env.example` template is tracked. The optional `LANGSMITH_*` lines in `.env.example` turn on tracing if you want to *see* which memory fires on each turn.

### Starting Claude Code or Codex in this folder

`cd` into the folder and launch the agent:

```bash
cd 05_Agent_Memory
claude      # or: codex
```

**You don't need this folder's `.env` for the agent itself.** Claude Code signs in to your Anthropic account (or `ANTHROPIC_API_KEY`); Codex signs in to your OpenAI account (or `OPENAI_API_KEY`). The `OPENAI_API_KEY` in `.env` is for the **application code** - the notebook's OpenAI calls - not the agent.

# Build 🏗️

Run the notebook! Work through `Agent_Memory.ipynb` top to bottom and answer Questions #1-#4 inside it. You'll give the wellness coach short-term memory (a checkpointer), long-term memory (a store), context management (trim + summarize), and the three long-term memory types - semantic, episodic, and procedural - then combine all five into one memory-enabled agent.

### What's in `aimakerspace/`

A clean reference copy of the five memory types mirroring the notebook: `memory_types.py` (the 5 CoALA classes), `stores.py` (checkpointer/store factories + seed data), `agents.py` (the unified memory agent), and `utils.py` (trim/summarize/format helpers).

# Ship 🚢 & Share 🚀

The graded **Sessions 5-6 Technical Challenge** builds on this notebook (memory) together with Session 6 (the harness): **[Technical Challenge 3 →](../00_Technical_Challenges/Week%203/README.md)** - package the Pocket Wellness Coach into a deep, multi-agent system with memory that runs a 30-day challenge from your terminal.

# References & Further Reading

The notebook's **📖 Official Documentation** section has the full list with per-task pointers. The essentials:

**LangGraph / LangChain memory**
- [Memory overview](https://docs.langchain.com/oss/python/concepts/memory), [Persistence / checkpointers](https://docs.langchain.com/oss/python/langgraph/persistence), [Long-term store](https://docs.langchain.com/oss/python/langgraph/add-memory)

**Memory architectures & taxonomy**
- [CoALA: Cognitive Architectures for Language Agents](https://arxiv.org/abs/2309.02427) - the semantic / episodic / procedural taxonomy this session uses
- [MemGPT: Towards LLMs as Operating Systems](https://arxiv.org/abs/2310.08560) - tiered memory the agent manages itself
- [Reflexion](https://arxiv.org/abs/2303.11366) and [Generative Agents](https://arxiv.org/abs/2304.03442) - reflective, episodic memory
- [Mem0](https://arxiv.org/abs/2504.19413) - a production long-term memory layer

**Evaluating memory**
- [LoCoMo](https://arxiv.org/abs/2402.17753) and [LongMemEval](https://arxiv.org/abs/2410.10813) - long-term conversational-memory benchmarks

**Open problems**
- [AgentPoison](https://arxiv.org/abs/2407.12784) - memory as a backdoor / attack surface
- [PrivacyLens](https://arxiv.org/abs/2409.00138) - privacy norms when an agent acts on stored facts
