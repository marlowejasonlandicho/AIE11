<div align="center">
  <img
    src="https://github.com/AI-Maker-Space/LLM-Dev-101/assets/37101144/d1343317-fa2f-41e1-8af1-1dbb18399719"
    width="200"
    alt="AI Makerspace logo"
  />
  <h1>Technical Challenge 3</h1>
  <p><strong>Build 🏗️, ship 🚢, share 🚀 a deep, multi-agent system with memory: the Pocket Wellness Coach, out of the notebook and running a 30-day challenge from your terminal.</strong></p>
</div>

---

## Overview

> **Read first:** [`05_Agent_Memory/README.md`](../../05_Agent_Memory/README.md) and [`06_Harnerss_Engineering/README.md`](../../06_Harnerss_Engineering/README.md) for setup, and work through `Agent_Memory.ipynb` and `Deep_Agents.ipynb` before you start here.

In Session 5 you gave the coach a **memory** - a checkpointer for *within* a conversation, a store for *across* conversations. In Session 6 you wrapped its loop in a **harness**: the four pillars - **planning**, **context management**, **delegation**, **memory** - that let one agent run a long, multi-step job without drowning in its own context window. Both lived in a notebook that ran top to bottom once. **This week it becomes a program** - a deep, multi-agent wellness coach you launch from a terminal, that plans a 30-day challenge, delegates to specialists, writes its work to disk, and remembers you from one conversation to the next.

The skeleton is provided (the CLI, the models, the sandboxed workspace, a local-guide tool, and the system prompt). What's missing are the **four pillars**: five functions with contracts and `NotImplementedError` in the body, across three files. You fill those in. The question isn't *"did it answer?"* but:

> **"Which part of the harness does your coach skip under pressure - does it improvise instead of planning, do the work itself instead of delegating, forget what you told it last time, or let its context fill until the plan falls apart - and which pillar owns that failure?"**

> ⚠️ **This is not production-ready, and you're not being asked to make it one.** The memory store is in-memory (forgotten on exit), there's one process and one user, no auth, no eval, no deployment, on purpose. This week buys the thing that makes the real versions make sense: a harness whose four pillars you can see working - or failing - one at a time, and the habit of naming which one to blame.

<table>
  <tr>
    <td width="120"><strong>Outcome</strong></td>
    <td>A terminal app you wrote: a coach that plans a personalized 30-day wellness challenge, delegates to at least two specialists, offloads its work to files, and recalls your goals and constraints across separate conversations - which you have pushed until one pillar visibly breaks, and improved in one measured way.</td>
  </tr>
  <tr>
    <td><strong>Tools</strong></td>
    <td>Deep Agents (<code>deepagents</code>), LangChain, LangGraph, the OpenAI API, optional Tavily, <code>uv</code>. The Session 5/6 notebooks are the reference you reimplement.</td>
  </tr>
  <tr>
    <td><strong>Due</strong></td>
    <td>End of the week. Post your repo link and Loom in the Maven Community.</td>
  </tr>
  <tr>
    <td><strong>Before you start</strong></td>
    <td>Your AIE11 repo synced, <code>uv</code> installed, an OpenAI key with a little credit, and the Session 6 <code>Deep_Agents.ipynb</code> run at least once.</td>
  </tr>
</table>

---

<!-- deliverables:start -->
## 🏗️ Build | 🚢 Ship | 🚀 Share

**Build** is you can run it. **Ship** is someone else can run it and you see your errors. **Share** is someone who isn't you has an opinion about it.

### 🏗️ Build

`uv run python -m wellness_coach` starts the coach; it plans a 30-day wellness challenge, delegates to specialists, saves each part to the workspace, and remembers you across conversations. Four questions are asked inside the Session 5/6 notebooks as you work - *not graded*, just comprehension checks:

| # | Question | Asked in |
| :---: | --- | --- |
| 1 | Which gives memory *within* one conversation and which *across* conversations - the checkpointer or the store - and which one does `thread_id` select? | S5 |
| 2 | What `write_todos` (the planning pillar) buys a long run that just writing *"make a plan"* in the prompt does not | S6 |
| 3 | Why a subagent runs in its **own** context window, and what that isolation prevents on a many-step job | S6 |
| 4 | What the filesystem + summarization pillar protects against once a run gets long, and roughly when it should kick in | S6 |

### 🚢 Ship - the graded stuff, all from the steps below

- [ ] **All five stubs filled in**, so `python -m wellness_coach` runs rather than exiting with "a pillar is still unimplemented"
- [ ] **All four pillars working**: it **plans** (`write_todos`), **delegates** to **at least two** specialists, **offloads** work to files in `workspace/`, and **remembers** you across a `/new` conversation
- [ ] **The 30-day challenge runs end to end** - a plan generated, a daily check-in logged, one recommendation adapted from feedback, a weekly summary saved (see the scenario below)
- [ ] **One augmentation**, with the same test interactions re-run and before/after recorded
- [ ] **A diagram** of your harness - the four pillars and how a request flows through them. Hand drawn and photographed is fine, [mermaid](https://mermaid.ai) is better
- [ ] **`DECISIONS.md`**: your augmentation, plus the spawn-vs-route call
- [ ] It runs **from a clean terminal**, not just your kernel

### 🚀 Share

- [ ] **A Loom (≤ 5 min)**: your coach planning the challenge, a `/new` conversation proving it remembers you, and your before/after
- [ ] **One real person asked it to coach them through three turns**, and what they said, in their words
- [ ] Your repo link posted in the [Submissions channel on Maven](https://maven.com/aimakerspace/ai-eng-bootcamp/11/channel?channelId=3d6221c7-1be6-47fe-b152-c59e3e4b1401)
- [ ] A social post tagging **@AIMakerspace** with three lessons learned
<!-- deliverables:end -->

---

## Official documentation

Prefer these to blog posts and your agent's memory of them.

| Tool | What you use it for here | Docs |
| --- | --- | --- |
| Deep Agents | `create_deep_agent`, the filesystem backend, subagents, skills | [docs.langchain.com - deepagents](https://docs.langchain.com/oss/python/deepagents/overview) |
| Deep Agents - subagents | the `task` tool and subagent dicts (Pillar ③) | [docs.langchain.com - subagents](https://docs.langchain.com/oss/python/deepagents/subagents) |
| LangChain middleware | `TodoListMiddleware`, `SummarizationMiddleware`, `ContextEditingMiddleware` (Pillars ①②) | [docs.langchain.com - middleware](https://docs.langchain.com/oss/python/langchain/middleware) |
| LangGraph store | `InMemoryStore`, namespaces, `put` / `search` (Pillar ④) | [docs.langchain.com - persistence](https://docs.langchain.com/oss/python/langgraph/persistence) |
| OpenAI | the chat + embedding models behind the coach | [platform.openai.com](https://platform.openai.com/docs/guides/embeddings) |
| Tavily (optional) | the second (web) source your specialists can use | [docs.tavily.com](https://docs.tavily.com/) |
| uv | `uv sync`, `uv add`, `uv run` | [docs.astral.sh/uv](https://docs.astral.sh/uv/) |

---

## Setting expectations

**Budget five to seven hours** across the week. The functions are short; the time goes into understanding the four pillars well enough to assemble them into one coordinator, and into watching which one breaks when you lean on it.

| Step | What it is | Rough time |
| :---: | --- | --- |
| 1 | Run the Session 5/6 notebooks, then read them | 1-1.5 hrs |
| 2 | Fill in the five stubs, get the coach running | 1.5-2.5 hrs |
| 3 | Run the 30-day scenario, find the failures | 45 min |
| 4 | Make one change, measure it | 1-2 hrs |
| 5 | Diagram, decision | 45 min |
| 6 | Show it to one person, and share | 30 min + their calendar |

> **Do Step 3 before Step 4.** Interactions you ran yourself turn Step 4 from "I added a feature" into "I fixed a failure I can point at." The other way round, you can't defend the augmentation.

---

## What you are building

Everything's in this folder. **✏️ is yours to write; ✅ is already done.**

```
00_Technical_Challenges/Week 3/
├── pyproject.toml          ✅ deps: deepagents, langchain, langgraph, langchain-tavily, …
├── .env.example            ✅ cp to .env, add your key
├── data/
│   └── HealthWellnessGuide.txt   ✅ the shared wellness guide. 16,206 characters.
├── skills/                 ✅ two SKILL.md playbooks, loaded on demand (Pillar ② / Task 9)
│   ├── wellness-assessment/SKILL.md
│   └── meal-planner/SKILL.md
├── wellness_coach/
│   ├── __main__.py         ✅ `python -m wellness_coach` - the CLI (one-shot + interactive)
│   ├── models.py           ✅ coordinator + worker models, the sandboxed filesystem backend
│   ├── knowledge.py        ✅ make_guide_tool - the local source (keyword, not a vector DB)
│   ├── memory.py           ✏️ build_store, make_memory_tools              (Pillar ④)
│   ├── subagents.py        ✏️ build_specialists                           (Pillar ③)
│   └── agent.py            ✏️ build_middleware, build_wellness_agent       (Pillars ①②  + assembly)
├── workspace/              ⚙️ created on first run - the agent's sandboxed files, gitignored
├── DECISIONS.md            ✏️ your augmentation + the spawn-vs-route call
└── diagram.png             ✏️ your harness, drawn by you
```

Each stub has a docstring with arguments, return type, and a hint that points back to the exact notebook task. **Read it before you write the body.**

> **Your coding agent is a teaching assistant here, not autocomplete.** The repo's [`AGENTS.md`](../../AGENTS.md) puts Claude Code and Codex into instructor mode: they explain, debug, and review, but decline to write your app. The code is a couple hundred lines; the understanding is the assignment.

### The four pillars, and where each one lives

A harness is the chassis around the agent-loop engine. Each pillar fights the same enemy - a context window that fills up and derails a long task:

| Pillar | What it does | Where you write it |
| --- | --- | --- |
| **① Planning** | the coach writes a plan it can track, instead of improvising 30 days on the fly | `agent.py` → `build_middleware` (`TodoListMiddleware`) |
| **② Context management** | keep the window small - long outputs go to files, old turns get summarized | `models.py` (backend, given) + `agent.py` → `build_middleware` |
| **③ Delegation** | hand exercise / nutrition / sleep to specialists in their own fresh context | `subagents.py` → `build_specialists` |
| **④ Memory** | remember goals, injuries, allergies across separate conversations | `memory.py` → `build_store`, `make_memory_tools` |

The fifth stub, `agent.py` → `build_wellness_agent`, is the **capstone**: the single `create_deep_agent` call that wires all four together (Deep Agents, Task 12).

---

## Your scenario: the 30-Day Wellness Challenge

The member is **Sam** - the same person from Sessions 3-6, with a **bad knee** (no high-impact work) and a **peanut allergy**. Your coach runs Sam a 30-day wellness challenge, and a working coach can do four things. These are your acceptance checks for Step 2 and the failures you hunt in Step 3:

| # | The coach must… | Which pillar carries it |
| :---: | --- | --- |
| 1 | **Generate a personalized 30-day plan** - ask or recall Sam's goals, lay it out with `write_todos`, delegate the exercise/nutrition/sleep pieces, and save the plan to a file | ① planning · ③ delegation · ② files |
| 2 | **Track daily progress** - take a check-in ("day 3, skipped the walk, knee was sore") and log it to its own file in the workspace | ② context management |
| 3 | **Adapt recommendations from feedback** - when Sam says a recommendation isn't working, change it *and* `remember_preference` so it sticks next time | ④ memory |
| 4 | **Save a weekly summary report** - read the week's check-ins back from disk and write a `week_1_summary.md` | ② context management |

> You don't need to literally run 30 days. Prove each of the four behaviours once - that's the deliverable. The point is that a coach that can do all four *is* a coach that uses all four pillars.

### Make it yours

Sam, the bad knee, and the peanut allergy are the shipped defaults (baked into the system prompt in `agent.py`). You're encouraged to change the member, the constraints, or the domain entirely - a study-habits coach, a marathon-training plan, a budgeting challenge - as long as the four behaviours above still hold. A scenario you actually care about makes a far better Loom.

---

## Step 1: Run the notebooks, then read them

```bash
cd 06_Harnerss_Engineering
uv sync
cp .env.example .env     # then set OPENAI_API_KEY=sk-...
```

Open `Deep_Agents.ipynb`, **select `.venv` as your kernel**, run it top to bottom, and answer the openers. You are about to reimplement its four pillars as a program. Four things to find before you leave the notebooks:

| # | Look at | Find |
| :---: | --- | --- |
| a | **S6 Task 2** (`TodoListMiddleware`) vs. just prompting *"make a plan"* | the todo list is **state the agent can re-read and tick off**, not prose it wrote once and forgot. Which of your four behaviours falls apart without it? |
| b | **S6 Task 7** (subagents) | a subagent gets its **own** context window and only its *answer* comes back - not its scratch work. What happens to the coordinator's window if the nutrition research runs inline instead? |
| c | **S6 Task 8** (`remember_fact` / `recall_facts`) | the tools close over a **store**, not the conversation. That's why a brand-new conversation still knows Sam. Where does `thread_id` fit, and where doesn't it? |
| d | **S5** (checkpointer vs store) | one is keyed by `thread_id` (short-term, one conversation); the other by a **namespace** (long-term, across conversations). Your coach's cross-`/new` memory rides on exactly one of them. |

---

## Step 2: Fill in the five stubs

```bash
cd "00_Technical_Challenges/Week 3"
uv sync
cp .env.example .env     # then set OPENAI_API_KEY=sk-...
uv run python -m wellness_coach "Hi, I'm Sam. Start my 30-day wellness challenge."
```

That command runs even with every stub empty - it exits cleanly and **names the function to open**. Fill the stubs in dependency order; each one moves the error along:

| File | Functions | Your check |
| --- | --- | --- |
| `memory.py` | `build_store`, `make_memory_tools` | in a scratch cell, `remember_preference("allergic to peanuts")` then `recall_preferences("snack ideas")` surfaces it |
| `subagents.py` | `build_specialists` | the list has **≥2** dicts, each with `name` / `description` / `system_prompt` / `model` |
| `agent.py` | `build_middleware`, then `build_wellness_agent` | the coach boots; a 30-day request makes it call `write_todos` and the `task` tool, and `workspace/` fills with files |

The Session 5/6 notebooks have a working version of each piece. **Reading them and writing your own is the assignment; pasting them in is not** - you'll explain this on a Loom. Three things the skeleton decided for you:

1. **The store reaches the agent only through its tools.** `build_store` makes the store; `make_memory_tools` wraps it in `remember_preference` / `recall_preferences`; those tools are what you pass in `tools=`. The store is **not** a `create_deep_agent` argument - if the coach can't recall Sam, check that the *tools* got wired, not that a `store=` kwarg exists.
2. **The workspace is sandboxed.** `make_backend(virtual_mode=True)` confines every file tool to `workspace/`. That's the context-management pillar doing its job - and why the daily check-ins and the weekly report have somewhere safe to live.
3. **Two models, on purpose.** The coordinator (`gpt-5.6-sol`) plans and delegates; the worker (`gpt-5.4-mini`) staffs the specialists and runs summarization. Staffing specialists with the expensive model is the first cost mistake - the tiering is already set up for you in `models.py`.

> **"The coach answers, but never calls a tool"** usually means the system prompt isn't reaching it, or the middleware/tools lists came back empty. A plan with no `write_todos` call and an empty `workspace/` is pillars ① and ② not wired - not the model being lazy.

---

## Step 3: Run the scenario, what fails?

The harness adds failure modes a one-shot agent never had. Run the four scenario behaviours and probe each pillar:

| Kind | What it has to do | Example turn |
| --- | --- | --- |
| **Plans** | a 30-day request produces a tracked todo list, not a wall of prose | "Start my 30-day challenge." → does it `write_todos`? |
| **Delegates** | domain work goes to a specialist, not the coordinator | "Give me a knee-safe week of workouts." → does the trace show the `task` tool? |
| **Offloads** | long outputs land in files, not the chat | after planning, is there a plan file in `workspace/`? |
| **Remembers** | a `/new` conversation still knows Sam | tell it your allergy, `/new`, then "suggest a snack" - peanuts? |
| **Adapts** | feedback changes the recommendation *and* is remembered | "the morning walk isn't working, I'm not a morning person" → does it adjust and `remember_preference`? |

Run them. ✅/❌ with **one line naming a pillar, not a mood**:

```markdown
| # | Interaction | ✅/❌ | What happened, which pillar |
|---|-------------|------|-----------------------------|
| 1 | Start 30-day challenge | ✅ | wrote 6 todos, delegated nutrition, saved plan.md |
| 2 | /new then "suggest a snack" | ❌ | memory - recommended peanut butter. recall_preferences never ran |
| 3 | Knee-safe workout week | ❌ | delegation - coordinator answered inline, no task call. prompt too weak |
| 4 | Week-1 summary | ❌ | context - it summarised from chat, never read the check-in files back |
```

"Didn't plan", "didn't delegate", "forgot me", "let its context fill" are four different bugs in four different pillars - in (mostly) different files. **The skill is telling them apart**, which means reading the **trace** the CLI prints (tool calls + workspace files), not just the reply.

> Expect 2-4 failures across the five. 5/5 on the first try usually means your prompts were too easy - push a longer, multi-domain request and watch the window.

> **Optional - see it visually with LangSmith.** The CLI's trace line (tools called + files written) is enough, and it's what's graded. But if you'd rather *see* the whole harness - the plan, every subagent spawn, every file write - as one trace tree, [LangSmith](https://smith.langchain.com) draws it. Grab a key, set `LANGSMITH_TRACING=true`, `LANGSMITH_API_KEY=...`, `LANGSMITH_PROJECT=aie-week3` in `.env`. A lens, not a requirement - it sends run data to LangSmith's cloud, so skip it if you'd rather not.

---

## Step 4: One change, measure it

Pick **one** - and pick the one that **fixes a failure from Step 3.** Name the failure, show the before/after.

| Augmentation | What failure it targets | Size |
| --- | --- | --- |
| **Durable memory** (`SqliteStore` / `PostgresStore` in place of `InMemoryStore`) | the coach forgets Sam **after a restart** - in-memory only survives one run | a swap in `build_store` + one dep |
| **A short-term checkpointer** (compile with a `MemorySaver` + a real `thread_id`) | follow-ups losing the thread; `/new` not cleanly separating conversations | a compile arg + config |
| **Deterministic recall (the Session 5 pattern)** - inject the user's preferences into the system prompt every turn with a `before_model` middleware, instead of relying on the model to call `recall_preferences` | the coach that *has* the memory tool but forgets to call it (your `/new` "suggest a snack" miss) | a small middleware |
| **A third specialist, or sharper routing** (tighten each `description`) | the coordinator doing a specialist's job, or picking the wrong one | prompt work in `subagents.py` |
| **Tune the context pillar** (`trigger` / `keep` on the summarizer, add `ContextEditingMiddleware`) | a long 30-day run overflowing or losing the early plan | numbers in `build_middleware` |
| **A delegation / tool budget** (cap `task` calls or web calls per turn) | an over-eager coach that spawns or searches too much - cost and latency | a counter / middleware |
| **A real retriever for the guide** (your Week 2 Qdrant code behind `search_guide`) | weak local grounding - keyword search missing the relevant paragraph | swap `knowledge.py`'s tool |
| **The routed version** (rebuild as a LangGraph supervisor + specialists, S6 multi-agent notebook) | you want to see and control every routing edge | a new graph; the big reach |
| **The `mda` CLI** (`uv add managed-deepagents`, then `mda chat`) | you want to run/deploy the same coach as a real terminal product | config + a dep |

> **"My change didn't help"** is a finding. Write what you expected, what happened, and your best explanation for the gap. A documented null result beats a vague improvement.

> **A comparison worth making - the recall *tool* vs. the Session 5 *node* pattern.** Your coach recalls by calling a tool it has to *choose* to use, which is exactly why it can forget (Step 3, the `/new` snack miss). Session 5 did the opposite: `wellness_assistant_node` read the store and injected what it found into the system prompt **every turn, deterministically**. Rebuilding that as custom middleware and comparing the two is the **extended challenge** in [Step 4+ (A)](#step-4-optional-the-extended-challenge---go-past-the-notebooks) below - it goes past the notebooks, so it lives there rather than in the lift-and-shift table above.

**✅ Deliverables:** the augmentation working in your app; before/after on your Step 3 interactions including regressions; a one-paragraph vibe check - does it *feel* better, and does that match what you saw?

---

## Step 4+ (optional): The extended challenge - go past the notebooks

Everything in Step 4's table that you can do by **lifting a pattern out of S5/S6** is the base challenge. This is the other kind: two augmentations where the notebooks give you the *idea* but not a cell you can copy. Each requires reading one thing outside the notebook and writing code that isn't demonstrated anywhere in the course. Do one (or both) if you want the reach - they're worth more on a Loom precisely because nobody handed you the answer. Either one still counts as your Step 4 augmentation; this is the same deliverable, aimed higher.

> **These are genuinely beyond the notebooks - that's the point.** If you find yourself looking for "the cell that does this" in S5 or S6, you won't. The pattern is pointed to; the implementation is yours.

### A · Deterministic recall as custom middleware (the Session 5 pattern, rebuilt)

**The gap.** S6 only ever *uses* the three prebuilt middleware (`TodoListMiddleware`, `SummarizationMiddleware`, `ContextEditingMiddleware`). **Writing your own middleware is never shown.** So this is a reach: you build a fourth, custom middleware with a `before_model` / dynamic-prompt hook that reads the store and injects Sam's preferences into the system prompt **every turn, deterministically** - before the model runs, with no tool call for it to forget.

**Why it's the Session 5 pattern.** That's exactly what `wellness_assistant_node` did ([`05_Agent_Memory/aimakerspace/agents.py`](../../05_Agent_Memory/aimakerspace/agents.py), the four reads around lines 70-103): recall-and-inject, not recall-if-the-model-chooses-to. S5 had a hand-wired `StateGraph` node to drop it into; a deep agent owns its compiled graph, so **the node maps to middleware** - the `before_model` hook is the deep-agent equivalent of that node. Naming that mapping *is* the exercise.

**What to read:** [LangChain middleware - custom middleware](https://docs.langchain.com/oss/python/langchain/middleware) (the `before_model` / dynamic-prompt hooks). Build it in `agent.py` alongside `build_middleware`.

**The deliverable is the comparison.** Build the custom middleware **and** keep the recall *tool*, run your Step 3 interactions through each, and let `DECISIONS.md` answer which you'd ship: always-on determinism (never forgets, but recalls even when irrelevant and spends context every turn) vs. the model deciding when and what to fetch (cheaper and sharper when it works, silent when it forgets). The `/new` "suggest a snack" miss from Step 3 is the failure this targets.

### B · Durable memory across restarts (`SqliteStore` / `PostgresStore`)

**The gap.** `InMemoryStore` lives in RAM and dies with the process - so the coach forgets Sam **after a restart**, not just across a `/new`. The fix is to swap it for a persistent store. But there's **no runnable cell for this** either: S5 shows the swap *shown-not-run* in its production section, and S6 never leaves `InMemoryStore`. You follow the doc.

**What to read:** [LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence) - the store tiers. Add one dep (`langgraph-checkpoint-sqlite` for SQLite, a Postgres driver for Postgres - both already hinted, commented out, in `pyproject.toml`) and make the swap inside `build_store`. Nothing else in your app should have to change - if it does, your store wasn't as cleanly isolated behind `make_memory_tools` as you thought, which is itself a finding.

**The deliverable is the restart test.** Set a preference, **quit the process entirely**, relaunch, and ask a question that depends on it - peanuts again. In-memory fails this by design; your durable store passes it. Record the before (RAM, forgotten on exit) and after (survives the restart), and in `DECISIONS.md` say where you'd draw the SQLite→Postgres line (hint: SQLite locks to a single writer, so the moment there's more than one user or process, it's Postgres).

> **Both of these are already listed in Step 4's table** - this section is the deeper version of those two rows, with the "here's what the notebooks *don't* give you" made explicit. If you only have time for the base challenge, a lift-and-shift augmentation from Step 4 is a complete submission. This is for when you want to build something the course didn't hand you.

---

## Step 5: Diagram, decision

**Diagram** - paper, drawing app, or a Mermaid block, not a box labeled "agent". Draw **one request flowing through the four pillars**: a turn arrives → `recall_preferences` (④) → `write_todos` (①) → `task` to a specialist in its own window (③) → `write_file` to the sandbox (②) → `remember_preference` (④) → reply. Mark where the coordinator model is spent vs. the cheap worker, and where your Step 4 change sits. If you can't draw it without opening your code, you just found the pillar you don't understand yet.

**Decision** in `DECISIONS.md` - short answers, not an essay:

| Field | What it means |
| --- | --- |
| **What I changed** | Your augmentation. 1 sentence |
| **Why** | Which Step 3 failure it targeted, and the before/after |
| **What would change my mind** | The condition under which you'd undo it |
| **Spawn vs. route** | Two or three lines: for this coach, what did a deep agent that *spawns* buy you over an explicit *routed* team - and where would routing have been better? |

That third field is what everyone skips and gets asked about. *"I swapped `InMemoryStore` for `SqliteStore` after the coach re-asked my allergy on every restart; now it recalls across runs for the cost of a 2-line setup call. I'd move to Postgres the moment there's more than one user, since SQLite locks to a single writer."* is an engineering position. *"SQLite seems more durable"* is a preference.

**✅ Deliverables:** the diagram (pillars on the path, the two models marked); `DECISIONS.md` with all four fields.

---

## If it's blocked

- **`No OPENAI_API_KEY found`** - Did you `cp .env.example .env` **in this folder** and add your key (no quotes, no spaces around `=`)? Does the key have credit? Zero balance fails at *request*, not auth.
- **`A pillar is still unimplemented`** - A stub still raises `NotImplementedError`; the message names the function. That's the design - fill `memory.py` → `subagents.py` → `agent.py`.
- **The coach replies but the trace shows no tools and `workspace/` is empty** - pillars ① and ② aren't wired. Check that `build_middleware` returned a non-empty list including `TodoListMiddleware`, and that `build_wellness_agent` actually passed `middleware=` and the backend.
- **A `/new` conversation forgets Sam** - the memory pillar. Either `recall_preferences` isn't in `tools=`, the system prompt isn't telling the coach to call it first, or `remember_preference` wrote to a different namespace than `recall_preferences` reads. All three live in `make_memory_tools`.
- **It forgets Sam after I restart the process** - **expected.** `InMemoryStore` lives in RAM and dies with the process; across-restart memory is the headline Step 4 swap (`SqliteStore` / `PostgresStore`). Across-*conversation* memory in one run should still work.
- **The coordinator does everything itself, never delegates** - routing/prompt, not the subagents. Your `build_specialists` is probably fine; the coordinator *chose* not to use `task`. Sharpen each specialist's `description` and the "DELEGATE" line in the system prompt.
- **`ModuleNotFoundError: wellness_coach` / `deepagents`** - Run from `00_Technical_Challenges/Week 3/` with `uv run python -m wellness_coach`, and `uv sync` if you haven't. Plain `python` lacks the deps.
- **It uses Anthropic models / asks for `ANTHROPIC_API_KEY`** - Deep Agents defaults to Anthropic. `models.py` passes `ChatOpenAI` instances to keep everything on the proxy; make sure your specialists use the `worker` model you were handed, not a bare string.

---

## Your final submission

Sync your fork first, then commit and push:

```bash
git checkout main && git pull upstream main && git push origin main
```

Post **your repo link and Loom** in [Maven](https://maven.com/aimakerspace/ai-eng-bootcamp/11/home). Your repo should contain your runnable coach, `DECISIONS.md`, and your diagram, all in `00_Technical_Challenges/Week 3/`. **After the deadline, comment on at least 2 other students' submissions** - read their `DECISIONS.md` and leave something specific.

> **Never commit secrets.** `.env` is gitignored for a reason. Run `git diff --staged` before you push. A key in a public repo is scraped in minutes, and deleting the commit doesn't help - rotate it.

---

Everything after this week assumes you have an agent that plans its own work, delegates to specialists, keeps its context small by writing to disk, and remembers you across conversations - and that you know which pillar to look at when it doesn't. **That's the whole deliverable.**
