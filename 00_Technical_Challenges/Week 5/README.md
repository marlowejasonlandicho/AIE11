<div align="center">
  <img
    src="https://github.com/AI-Maker-Space/LLM-Dev-101/assets/37101144/d1343317-fa2f-41e1-8af1-1dbb18399719"
    width="200"
    alt="AI Makerspace logo"
  />
  <h1>The AI Engineering Bootcamp Certification Challenge</h1>
  <p><strong>Build 🏗️, ship 🚢, and share 🚀 an end-to-end agentic RAG application for a user and problem of your choosing, then evaluate 📊 and improve 📈 it with evidence, not a vibe.</strong></p>
</div>

---

**Due: 4:00 PM ET, Wednesday, December 23**

**Submit here:** [Certification Challenge submission channel (Maven)](https://maven.com/aimakerspace/ai-eng-bootcamp/11/channel?channelId=15e5457d-a852-4bc6-a673-ea2d60a51ba7)

> **TL;DR:** Pick a user and a workflow worth automating. Build an agentic RAG application that solves it, deploy it to a public endpoint, evaluate it, improve it with evidence, and get it ready for someone else to run. Real users and real business value are encouraged, but not required.

### What to Submit 

1.  Post a link to a public (or otherwise shared) **GitHub repo** containing:

   
   - **A written document** (your repo's `README.md` or a Word doc) addressing every deliverable in [Tasks 1–7](#how-the-challenge-is-structured)

   - **All relevant code**, including your evaluation harness and `AGENTS.md`

2.  Post a link to a public endpoint with your final application, able to run from a browser on a laptop or phone.

3.  Post  **A Loom video of 10 minutes or less** with a live demo of your application

### How It's Graded

**Each of the seven tasks must be completed fully to receive a passing grade.** A strong submission in one task does not make up for a missing one in another.

Completed fully means:

- **Every required deliverable is present.** Each numbered item in a task is addressed, and every question is answered.
- **Claims are backed by evidence.** Diagrams, traces, eval results, and tables are included, not just described.
- **It runs.** Your application is live at a public endpoint and works on phone and laptop.
- **The numbers are real.** Your eval results come from your actual application and dataset.

Each task lists its **Required** deliverables and its **Optional** ones. Optional items are not required to pass. They're strictly for glory and street cred.

---

## Overview

The Certification Challenge is the final Technical Challenge of The AI Engineering Bootcamp.

You started this course by completing [The AI Engineer Challenge](https://github.com/AI-Maker-Space/The-AI-Engineer-Challenge), where you built and deployed an end-to-end application: frontend, backend, and a public URL.

Since then, we've focused on the backend of AI. Over the past four weeks, you've built RAG from scratch, agent harnesses, agentic search, deep agents with memory and subagents, and the evaluation infrastructure to tell whether any of it works.

This challenge requires both. The end-to-end skills from The AI Engineer Challenge are what get your application in front of a user, so dust them off. Put them together with everything since, and you have what you need to build, ship, and share a production AI application end to end.

The Certification Challenge is where you put all of it together, on a problem of your choosing.

We've structured it the way we see real AI engineering engagements play out in industry in 2026:

**Problem —> Design —> Data —> Build —> Evaluate —> Improve —> Hand off**

You'll own every step.

This isn't just our take. Anthropic recently published how its own forward deployed engineers take an agent from idea to production: [How Anthropic's engineers turn ideas into AI agents](https://claude.com/resources/articles/how-anthropics-engineers-turn-ideas-into-ai-agents). I'd recommend reading it before you start.

Their view of the world is five phases:

**Prioritize —> Discover & Design —> Build, Evaluate & Prove —> Go Live —> Sustain**

The Certification Challenge maps directly onto the first three phases, which is where the core engineering happens. Going live and sustaining an agent in a real enterprise is beyond the scope of a certification, but [Task 7](#task-7) asks you to consider exactly what it would take.

| Anthropic phase | What it involves | Where it shows up in The AIE Bootcamp Certification Challenge |
|---|---|---|
| **1. Prioritize** | Decide whether a use case is actually agent-shaped, or whether something simpler would do, and whether it's ready to build | [Task 1](#task-1) (problem and user), [Task 2](#task-2) (workflow vs. agent) |
| **2. Discover & Design** | Work with subject matter experts, capture requirements, design the agent and its tools, and agree on acceptance criteria up front | [Task 1](#task-1) (success criteria, *Optional* real-world validation), [Task 2](#task-2) (agent harness), [Task 3](#task-3) (data) |
| **3. Build, Evaluate & Prove** | Build a day-zero prototype, create evals, read traces and fix the most common failures, then prove it on real work | [Task 4](#task-4) (build), [Task 5](#task-5) (evals), [Task 6](#task-6) (improve), [Task 7](#task-7) (production readiness) |
| **4. Go Live** | Make a go/no-go call based on evidence against the agreed criteria | [Task 7](#task-7) (*Optional* stakeholder readout) |
| **5. Sustain** | Roll out in phases, name an owner, keep running evals on every change | [Task 7](#task-7) (next steps), [Task 6](#task-6) (*Optional* automated evals) |

---

## The Landscape of AI Engineering

There are two main roles for you to choose between in the market today that matter most for teams shipping agentic AI in production: the **AI Engineer (AIE)** and the **Forward Deployed Engineer (FDE)**.

They overlap heavily. The difference is in the questions each one owns.

| | **AI Engineer** | **Forward Deployed Engineer** |
|---|---|---|
| Owns the question | *How should we build, evaluate, and improve this?* | *What should we build, for whom, and why?* |
| Responsible for | Harness, retrieval, memory, evals, deployment | Discovery, scoping, success criteria, stakeholder trust, adoption |
| Measured by | Quality, reliability, cost, latency | Outcomes that flow down to the customer's bottom line |

The best engineers can do both.

In this challenge, the AIE work is required. The FDE work, meaning validating your idea with real people and tying it to real business value, is **Optional**. A specific, well-described user persona is enough for certification.

*Caveat:* If you can get in front of someone who actually has the problem you're solving, you should. A 20-minute conversation will often change what you build.

---

## Setting Expectations

In all previous cohorts, the average completion time for this challenge has been **20–30 hours**.

That's a real investment. It's also worth considering what you're actually doing: scoping a problem, building a solution to a specific pain point, engineering it for production from day one, and proving it works with data.

In our view, this is the kind of pilot project a solo consultant or FDE should be charging **$5–20k** for. And it's the kind of work that gets faster with every shot on goal.

[Certified AI Engineers](https://aimakerspace.io/graduates/) are at the top of hiring lists across our network. We've helped graduates fill their plates with project work, and we've helped certified founders build out their teams.

What are your goals for 2027? How can you build, ship, and share your way toward them?

This project is your proof of work.

---

## How the Challenge Is Structured

Each task maps to a phase of a real deployment.

| Phase | Task | Primary role |
|---|---|---|
| 🔍 Discover | [1. Problem, User & Success Criteria](#task-1) | FDE |
| 🧠 Design | [2. The Agent Harness](#task-2) | FDE + AIE |
| 🗂️ Data | [3. Context & Data Strategy](#task-3) | AIE |
| 🏗️ Build | [4. End-to-End Agentic Prototype](#task-4) | AIE |
| 📊 Evaluate | [5. Error Analysis & Evals](#task-5) | AIE |
| 📈 Improve | [6. Evidence-Driven Iteration](#task-6) | AIE |
| 🚀 Hand off | [7. Production Readiness](#task-7) | FDE + AIE |

Every task is laid out the same way: **Hints** to get you started (where there are any), **Required** deliverables you must complete to pass, and **Optional** items if you want to go further.

---

<a id="task-1"></a>

## Task 1: 🔍 Discover — Problem, User & Success Criteria

Every good AI application starts with the same question: *what should we build and why?*

To answer it, you first must articulate a problem more specific than "help people be more productive." Who has it? What are they trying to do? How would you know if you solved it?

**Hints**

- Complete [Getting to Concreteness](https://358c7hxkilu.typeform.com/to/TOttSNtf) from [Session 9](https://maven.com/aimakerspace/ai-eng-bootcamp/11/home) before you write anything else.
- What is the user's job title, and which part of their job are you automating or augmenting?
- Be specific. "Knowledge workers" is not a user. "Second-year associates at a mid-size law firm doing first-pass contract review" is.

**Required**

1. **Problem statement.** One sentence. Do not mention or imply a solution.
2. **Why it's a problem.** 1–2 paragraphs covering:
   - Who has the problem (job title, team, industry)?
   - What are they trying to get done?
   - How do they handle it today?
   - Why isn't that good enough?
3. **Current-state workflow diagram.** Show:
   - The sequence of steps the user takes
   - The tools, systems, and documents they interact with
   - Where the workflow is slow, repetitive, or error-prone
4. **Success criteria.** Define what "this worked" means *before* you build:
   - *Quality bar:* minimum acceptable performance on your evals ([Task 5](#task-5))
   - *Constraints:* latency, cost per task, data sensitivity, and where a human must stay in the loop
5. **Evaluation seed set.** At least **15 realistic questions, tasks, or input —> expected-output pairs** your user would bring to the system. Include edge cases and a few requests your system *should* refuse or escalate.

**Optional**

- **Real-world validation.** Summarize conversations with people who actually have this problem (or a credible proxy, such as someone who manages, trains, or hires for the role). Who were they, what surprised you, and what did you change as a result? Anonymize as needed.
- **Business metric.** Quantify the pain (hours per week, error rate, cost, delay) and define a business metric your solution should move.

---

<a id="task-2"></a>

## Task 2: 🧠 Design — The Agent Harness

There are many ways to solve the problem you've defined. Choose one, and articulate it in terms of the **agent harness**: everything around the model that turns it into an agent.

The model is only one component. The harness decides what the model sees, what it can do, what it remembers, and when it stops. That's where most of the engineering actually happens, and where most of the failures come from.

Start with the simplest harness that could work. Does this actually require an agent loop, or would a predefined workflow do the job? Often the answer is some of each. Knowing where the line is matters.

**Hints**

- If you want some background reading, LangChain on [Workflows vs. Agents](https://www.langchain.com/blog/how-to-think-about-agent-frameworks#:~:text=Workflows%20vs%20Agents) and Anthropic on [Effective Context Engineering for AI Agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) are both worth a look.
- Look back at [Sessions 3 and 6](https://maven.com/aimakerspace/ai-eng-bootcamp/11/home). What did the harness give you in LangChain? What did Deep Agents add on top?

**Required**

NOTE:  This task is a planning task before writing the day zero application, which is Task 4.

1. **Your solution in one sentence.**
2. **Workflow vs. agent.** 2–4 sentences. Which parts of your problem need the reasoning capabilities that an agent harness provides, which parts are a fixed workflow, and why?
3. **Harness specification.** For each component below, describe what you chose and why, in 1–3 sentences:
   - *Model(s):* which LLM does which job, and how you access it (provider API directly, or through an LLM gateway)
   - *Harness framework:* LangChain, LangGraph, Deep Agents, or something else, and why that level of abstraction
   - *Instructions:* what your system prompt tells the agent to do, and not do
   - *Tools:* each tool, what it does, why the agent needs it, and how it's exposed (native tool or MCP server)
   - *Context management:* what goes into the context window on each turn, what stays out, and how you keep it from growing without bound (compaction, summarization, subagent isolation, etc.)
   - *Memory:* what's kept short-term vs. long-term, and when it's written (hot path or background)
   - *Control flow:* how the loop runs and when it stops, and whether it plans, delegates to subagents, or both
   - *Human-in-the-loop:* where a person reviews, approves, or overrides
4. **Agent workflow diagram** showing how the harness handles one request from end to end, plus 1–2 paragraphs walking through it. Include:
   - The user's input
   - The agent's reasoning and decision points
   - When it retrieves information (RAG and/or agentic search)
   - Which tools it calls, and why
   - Where subagents or delegation come in, if at all
   - What it reads from and writes to memory
   - The final output
   - Any human review or approval steps
5. **Infrastructure diagram** showing the rest of the stack around the harness, with one sentence on why you made the specific tool decision, and what other options you considered:
   - Embedding model
   - Vector database
   - Observability and tracing
   - Evaluation framework
   - User interface
   - Deployment target
   - Any other components you need
6. **Core requirements.** Your design includes a memory component, and your application will run in a browser on both phone and laptop.

**Optional**

- **LLM gateway.** Route your model calls through an LLM gateway.
- **MCP server.** Expose at least one of your tools or data sources as an MCP server.

---

<a id="task-3"></a>

## Task 3: 🗂️ Data — Context & Data Strategy

At a minimum, your application needs two kinds of context:

- **Your own data**, indexed for retrieval (RAG, an LLM Wiki, or both)
- **Live, public data** via an agentic search tool (e.g., [Tavily](https://tavily.com/)) or another external API

In our experience, getting the right data to agents is one of the hardest parts of any real deployment. Treat it seriously here, even if you're working with public or sample data.

**Hints**

- What would your user actually ask? Write those questions down. They belong in your eval set.

**Required**

1. **Data sources.** Describe your data and your external API or tool, the role each plays, and how they interact during a single request. When does the agent reach for one over the other?
2. **Chunking and indexing strategy.** What's your default chunking approach, and why does it fit *this* data? If you're using an LLM Wiki or other structured knowledge layer, explain how it's organized and maintained.
3. **Data governance.** 3–5 bullets. Is there PII or sensitive data? Who should be able to see what? What would need to change before this ran on a real customer's data?

**Optional**

- *None for this task.*

---

<a id="task-4"></a>

## Task 4: 🏗️ Build — End-to-End Agentic Prototype

Now build it (your initial day zero prototype), trace it, and ship it to a public endpoint.

Your v0 doesn't need to be polished. It needs to work end to end.  You will use this application for subsequent tasks.

**Hints**

- Apply the AI-assisted engineering practices from [Week 1](https://maven.com/aimakerspace/ai-eng-bootcamp/11/home). Your repo should be as easy for a coding agent to work in as it is for a human.

**Required**

1. **An end-to-end agentic RAG prototype** on a production-grade stack with commercial off-the-shelf model(s), including memory and at least one external tool.
2. **A public deployment** (e.g., [Vercel](https://vercel.com/), [Render](https://render.com/), [FastAPI Cloud](https://fastapicloud.com/)) that works on phone and laptop.
3. **Tracing enabled** (e.g., LangSmith). Include a link or screenshot of a representative trace showing retrieval, tool calls, and memory.
4. **An agent-ready repo:**
   - A `README.md` that gets a human running the project in under 10 minutes
   - An `AGENTS.md` (or `CLAUDE.md`) describing architecture, commands, and conventions for coding agents
   - No secrets in the repo (provide a `.env.example`)

**Optional**

- *None for this task.*

---

<a id="task-5"></a>

## Task 5: 📊 Evaluate — Error Analysis & Evals

This is the step people most want to skip. It's also the one that separates prototypes that get buy-in and ultimately become production systems from the ones that don't.

Don't start with metrics. Start by looking at your data. Read the traces, name the failures, and *then* automate the checks. Generic metrics tell you that something is wrong. Error analysis tells you what is wrong and what to fix next.

**Required**

1. **Test dataset.** Combine your [Task 1](#task-1) seed set with synthetic data (e.g., [DeepEval Synthesizer](https://deepeval.com/docs/synthetic-data-generation-introduction)). Aim for **at least 30 examples**, and describe how you generated and reviewed them.
2. **Error analysis.** Run your application on the dataset and read at least **20 full traces**. Then:
   - Write a short note on what went wrong in each failing trace
   - Group those notes into a **failure taxonomy** of 2–5 named failure modes
   - Report how often each one occurs
3. **Evaluation harness** covering three levels:
   - *Retrieval:* Are we finding the right context? (e.g., contextual precision and recall)
   - *Agent behavior:* Did it choose the right tools and take a reasonable path? (tool-use and trajectory checks)
   - *End-to-end:* Is the final answer correct, grounded, and useful? (e.g., faithfulness, answer relevancy, task completion)

   Plus **at least one custom eval targeting a failure mode from your taxonomy.** Use [DeepEval](https://deepeval.com/), LLM-as-a-judge, code-based checks, or a combination.
4. **Judge validation.** If you use an LLM-as-a-judge, hand-label at least 15 examples and report how often the judge agrees with you. A judge you haven't checked is a judge you shouldn't trust.
5. **Cost, latency, and refusals.** Report average latency, cost per request, and refusal rate, along with the scores from your evals.
6. **Conclusions.** How does your application perform against the quality bar from [Task 1](#task-1)? What are its biggest weaknesses?

**Optional**

- **Latency breakdown.** Break down the trace for each request to your application. How much time is spent in retrieval, during generation, and running into guardrails? Where else is latency adding up in your harness?
- **Core metrics.** Is there a single eval, or a subset of evals, that will form the basis of your evaluation harness? A production harness is generally built around P95 latency, cost per 1k requests, refusal rate, and eval score.

  If you take this on, define each metric for your application and report them together as a single scorecard, run against the same test dataset:

  | Metric | What it measures | How to calculate it |
  |---|---|---|
  | **P95 latency** | How slow your application is for nearly every user, not just the typical one | Record end-to-end time for every request, from user input to final response. Sort them; P95 is the time that 95% of requests come in under. |
  | **Cost per 1k requests** | What it would cost to run at scale | Add up every paid call in a request (LLM input and output tokens, embeddings, reranking, search API calls), average across your dataset, and multiply by 1,000. |
  | **Refusal rate** | How often your application declines, escalates, or fails to give an answer | Count the requests where it refused or escalated, divided by total requests. Report it separately for requests that *should* be refused (from your [Task 1](#task-1) seed set) and those that shouldn't. |
  | **Eval score** | Whether it does the job well | Pick the one eval (or small weighted set) that best reflects success for your user, such as task completion or your custom eval, and report the percentage of examples that pass. |

  Then use the same scorecard for every version you compare in [Task 6](#task-6).

---

<a id="task-6"></a>

## Task 6: 📈 Improve — Evidence-Driven Iteration

Use your evaluation harness as hard evidence to make the application meaningfully better.

The standard here is simple. Not "it feels better." Show the numbers.

**Required**

1. **Advanced retrieval.** Implement at least one technique from [Week 4](https://maven.com/aimakerspace/ai-eng-bootcamp/11/home) (e.g., hybrid search, reranking, GraphRAG). In 1–2 sentences, explain why you expect it to help with *your* failure modes.
2. **One harness or context change** targeting a failure mode from your taxonomy. For example: rewriting prompts or tool descriptions, adding a planning step, delegating to a subagent, changing your memory write strategy, swapping a model, or adding a guardrail.
3. **A before/after results table** comparing your baseline against each change across retrieval, agent, end-to-end, and custom metrics, plus cost and latency.
4. **Regression check.** Did your improvements break anything that used to work? Which examples got worse, and why?

**Optional**

- **Automated evals.** Run your eval suite automatically (e.g., a GitHub Action or a single `make eval` command) so every change gets tested.

---

<a id="task-7"></a>

## Task 7: 🚀 Hand Off — Production Readiness

A real engagement isn't done when the demo works. It's done when the user can trust it, someone else can run it, and everyone knows what comes next.

There are, of course, many issues that will remain at the prototype stage. The goal here is to know exactly what they are.

**Required**

1. **Guardrails and safety.** Describe at least two protections you've put in place and show that you tested them. Consider:
   - Prompt injection, especially from web search results and uploaded documents
   - Off-topic or out-of-scope requests (does it refuse or escalate?)
   - Actions that should require human approval
2. **Production readiness checklist.** For each item, where are you today, and what would it take to get to production?
   - Observability and alerting
   - Online evaluation or user feedback capture
   - Failure handling (timeouts, tool errors, rate limits)
   - Cost controls
   - Data access and security
3. **Next steps.** If you kept building after certification, what would you keep, what would you change, and why? Tie each decision to evidence from Tasks [5](#task-5) and [6](#task-6).

**Optional**

- **Stakeholder readout.** A one-page summary written for your user or their manager, not for engineers: the problem, what you built, results against your success criteria (and business metric, if you defined one), known limitations, and a recommendation to scale, iterate, or stop. Bonus street cred if you share it with a real user and report their reaction.

---

## Your Final Submission

1.  Post a link to a public (or otherwise shared) **GitHub repo** containing:

   
   - **A written document** (your repo's `README.md` or a Word doc) addressing every deliverable in [Tasks 1–7](#how-the-challenge-is-structured)

   - **All relevant code**, including your evaluation harness and `AGENTS.md`

2.  Post a link to a public endpoint with your final application, able to run from a browser on a laptop or phone.

3.  Post  **A Loom video of 10 minutes or less** with a live demo of your application

Remember: each task must be completed fully to pass. Before you submit, check every numbered deliverable in every task against your written document.

---

## In Summary

- Define a specific problem for a specific user, and decide what success looks like before you build.
- Articulate the simplest agent harness that solves it, and be clear about where you need an agent.
- Build it end to end on a production-grade stack and ship it to a public endpoint.
- Evaluate it the right way: error analysis first, metrics second.
- Improve it with evidence, not intuition.
- Know exactly what it would take to put it in production.

Do all of that, and you'll have done the core work of an AI Engineer. Go further and validate it with real users, and you'll have done the work of a Forward Deployed Engineer too.

We can't wait to see what you build, ship, and share.

Questions? Post them in the [questions channel on Maven](https://maven.com/aimakerspace/ai-eng-bootcamp/11/channel?channelId=68f5e42d-8612-4150-8984-a577d4c56ffc).
