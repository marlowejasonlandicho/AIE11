# TL;DR Book Search App

React (Vite) + FastAPI on Vercel. PDFs are parsed in the browser, embedded with OpenAI, stored in Qdrant Cloud, and searched with a cited summary plus 3 Tavily links.

## Problem, User & Success Criteria

1. **Problem statement.** Busy readers who want to learn from books struggle to commit hours to full-length reading, yet relying on quick summaries often leaves them with shallow takeaways, weak retention, and missing nuance

2. **Why it's a problem.** Most readers don't have time and mental capacity to read a full length book. They rather read portions of a book in their on ime focusing on key topics. Most of these readers rely on Find topics in the book by keyword and hoping they would find the topic that they are after.
   It is not good enough as it takes a way time spent on other things

3. **Current-state workflow diagram.** Show:
   - The sequence of steps the user takes
   - The tools, systems, and documents they interact with
   - Where the workflow is slow, repetitive, or error-prone
4. **Success criteria.** Define what "this worked" means _before_ you build:
   - _Quality bar:_ minimum acceptable performance on your evals ([Task 5](#task-5))
   - _Constraints:_ latency, cost per task, data sensitivity, and where a human must stay in the loop
5. **Evaluation seed set.** At least **15 realistic questions, tasks, or input —> expected-output pairs** your user would bring to the system. Include edge cases and a few requests your system _should_ refuse or escalate.

## Task 2: 🧠 Design — The Agent Harness

1. Provide a utility that would qllow readers to check topics on their library or bookshelf and check if the topic provided in the book is something tht they can focus and read. A basic check and see summary before commiting full time to read a book,

2. **Workflow vs. agent.** The utility is basically a workflow and the only thing that requires agency is for fact checking given the short amount of time we had for this assignment.

3. **Harness specification.**
   - _Model(s):_ OpenAIs gpt-5.4-mini would do as it only requires summarization and does not require deep thinking. This is not also a high stakes - high risk project so no benefits in using a. higher speced model
   - _Harness framework:_ LangGraph for a simple workflow
   - _Instructions:_ It instructs the agent to provide a quick sumary and citation of the topic the reader is looking for on the readers' electronic library
   - \_Tools:\_Yavily Web Search - for additional information from the web, Vector Store Search for retrieving meta information on the reader's books
   - _Context management:_ what goes into the context window on each turn, what stays out, and how you keep it from growing without bound (compaction, summarization, subagent isolation, etc.)
   - _Memory:_ It's mostly short term as it does not require multiple stages or levels of conversation
   - _Control flow:_ Reader asks a topic, the harness searches for the topic and summarize it, then harness sends the summary and citation to the reader. It is a simple workflow that does not require delegation or subagents
   - _Human-in-the-loop:_ Basic. The reader is given a choice to show partly unsupported or unrelated topic when search yields no results from the books uploaded. The reader is also given a choice to search the web just in case he topic asked is not available in the books uploaded
4. **Agent workflow diagram** showing how the harness handles one request from end to end, plus 1–2 paragraphs walking through it. Include:
   - The user's input
   - The agent's reasoning and decision points
   - When it retrieves information (RAG and/or agentic search)
   - Which tools it calls, and why
   - Where subagents or delegation come in, if at all
   - What it reads from and writes to memory
   - The final output
   - Any human review or approval steps

graph TD;
START([start]) --> start_node;
start_node -. clarify .-> END([end]);
start_node -. research .-> agent;
start_node -. direct .-> checked;
agent -. selected tool call .-> tools;
tools --> tool_round;
tool_round -. continue research .-> agent;
tool_round -. done .-> draft;
agent -. no tool call, step limit or time .-> draft;
draft --> fact_check;
fact_check -. unsupported claims .-> revise;
revise -. re-check .-> fact_check;
fact_check -. supported, or out of rounds/time .-> checked;
revise -. no time .-> checked;
checked --> finish;
finish --> END;

5. **Infrastructure diagram** showing the rest of the stack around the harness, with one sentence on why you made the specific tool decision, and what other options you considered:
   - Embedding model
   - Vector database
   - Observability and tracing
   - Evaluation framework
   - User interface
   - Deployment target
   - Any other components you need
6. **Core requirements.** Your design includes a memory component, and your application will run in a browser on both phone and laptop.

What is agentic:

The model chooses its own actions. The `agent` node binds the tools and decides which one to call; LangGraph's `ToolNode` executes that call and adds its result to the conversation. The agent then sees the result and decides what to do next. Individual LangChain tool factories are in `app/tools.py`; shared retrieval and passage helpers are in `app/utility.py`.
It adapts to what it finds. It sees each tool's results and decides what to do next: search other wording, narrow to one book, read the surrounding pages, or go to the web.
It decides when it's done. It calls done with the passages it judges good enough, or says nothing relevant was found.
A router makes the first decision: answer directly, research, or ask you a clarifying question.
What is fixed (on purpose):

The overall order is set by the graph: route → research → choose evidence → draft → self-check → finish. The model can't add steps or skip the support check.
Limits: at most AGENT_MAX_STEPS tool rounds (default 6), one tool call per round, and the time budget (240s, keeping time for the answer).
The self-check (support check → revise) is a fixed retry, not the model choosing.
Writing the answer is a separate step. The agent only gathers evidence; the answer is then written from exactly the passages it chose, so it can be checked against them.
So the agent decides how to research each question, while the code controls its limits and guarantees every answer comes from cited evidence and gets checked.

## Task 3: 🗂️ Data — Context & Data Strategy

At a minimum, your application needs two kinds of context:

- **Your own data** - Books in pdf format indexed in a vector store
- **Live, public data** - Content retrieved from the internet via Tavily

**Hints**

What would your user actually ask? Write those questions down. They belong in your eval set.

- Give me a summary of [X] topic on this [y] book
- Insight on [X] about [Y]

**Required**

1. **Data sources.** Describe your data and your external API or tool, the role each plays, and how they interact during a single request. When does the agent reach for one over the other?
   Data source would be 2 part:
   a. Text data coing from books in pdf files. - This is the source data for search and retrieval and would be the data and insight the user would be after
   b. Optional web results, fetched only when the user chooses the web-search action after a partly supported or unsupported book answer

2. **Chunking and indexing strategy.** What's your default chunking approach, and why does it fit _this_ data? If you're using an LLM Wiki or other structured knowledge layer, explain how it's organized and maintained.

LangChain `Document` and is embedded/stored by `QdrantVectorStore` using OpenAI text-embedding-3-small (1,536 dimensions) and cosine distance (clients.py:15, clients.py:51). Stable document IDs preserve re-upload behavior; metadata is stored with each document.
The shared embedding helper casefolds both book chunks and search queries before embedding, so letter casing does not affect vector matching; the original passage text is preserved for display. Re-upload books indexed before this change once to regenerate their vectors.
Why it fits this data: programming books are dense, and readers think in pages. Page-bound chunks make citations exact, and the overlap keeps a sentence cut at a boundary readable in at least one chunk. Chunks of about 1,200 characters (roughly 250–300 tokens) are small enough to embed one concept, and big enough to hold a short code sample with its explanation.

Searching (done by the agent)
Reranker Search. The `search_books` tool embeds its query and asks Qdrant for the 6 nearest chunks. Every search is filtered to your account, and optionally to one book.
The agent rewrites and repeats searches itself. It uses the books' terminology, tries other wording or splits the question when results are weak, and can call list_books to target one book.
read_pages fetches up to 5 consecutive pages of a book by page range. This makes up for page-bound chunking when an explanation runs across a page break.
The agent never searches the web. After drafting and checking a book-based answer, it asks what to do if the verdict is partly supported or unsupported: show that result or search the web instead. The latter calls the authenticated `/api/web-search` endpoint directly and displays Tavily's results; web results are not passed back into the agent.
Duplicate removal: results from all calls are merged, keyed on file + page + the first 80 characters of text, and given IDs (B1, B2… for books, W1… for the web).
Ranking
The agent reads the passages it found and calls done with the IDs it judges most relevant, best first, at most 8 (MAX_EVIDENCE). The answer is written only from those passages, in that order. If research stops without a valid selection, the first 6 collected passages are used without an additional LLM reranking step.
A support check verifies the drafted answer against the selected passages and revises it if claims aren't backed up.
Weak spots worth knowing (if you're writing this up)
Cuts by character count: chunks can break mid-sentence or split a code block.
No keyword or hybrid search: exact identifiers like fsync or O_DIRECT, and error codes, can rank poorly with embeddings alone. Adding keyword search alongside the vectors (sparse vectors in Qdrant, or BM25) would help.
Headers and footers stay in the text: running heads and page numbers are part of each page's text, which adds a little noise to the embeddings.
Chapter titles aren't used for ranking: they're stored and shown in citations, but they don't influence search.
The agent's choices aren't scored or logged: you can't easily see why it picked one passage over another.

3. **Data governance.** None. As it only relies on pdf books owned by reader to be uploaded and searched upon.

## Task 4: 🏗️ Build — End-to-End Agentic Prototype

Now build it (your initial day zero prototype), trace it, and ship it to a public endpoint.

Your v0 doesn't need to be polished. It needs to work end to end. You will use this application for subsequent tasks.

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

## Task 5: 📊 Evaluate — Error Analysis & Evals

This is the step people most want to skip. It's also the one that separates prototypes that get buy-in and ultimately become production systems from the ones that don't.

Don't start with metrics. Start by looking at your data. Read the traces, name the failures, and _then_ automate the checks. Generic metrics tell you that something is wrong. Error analysis tells you what is wrong and what to fix next.

**Required**

1. **Test dataset.** Combine your [Task 1](#task-1) seed set with synthetic data. Aim for **at least 30 examples**, and describe how you generated and reviewed them.
2. **Error analysis.** Run your application on the dataset and read at least **20 full traces**. Then:
   - Write a short note on what went wrong in each failing trace
   - Group those notes into a **failure taxonomy** of 2–5 named failure modes
   - Report how often each one occurs
3. **Evaluation harness** covering three levels:
   - _Retrieval:_ Are we finding the right context? (e.g., contextual precision and recall)
   - _Agent behavior:_ Did it choose the right tools and take a reasonable path? (tool-use and trajectory checks)
   - _End-to-end:_ Is the final answer correct, grounded, and useful? (e.g., faithfulness, answer relevancy, task completion)

   Plus **at least one custom eval targeting a failure mode from your taxonomy.** Use LLM-as-a-judge, code-based checks, or a combination.

4. **Judge validation.** If you use an LLM-as-a-judge, hand-label at least 15 examples and report how often the judge agrees with you. A judge you haven't checked is a judge you shouldn't trust.
5. **Cost, latency, and refusals.** Report average latency, cost per request, and refusal rate, along with the scores from your evals.
6. **Conclusions.** How does your application perform against the quality bar from [Task 1](#task-1)? What are its biggest weaknesses?

## Task 6: 📈 Improve — Evidence-Driven Iteration

Use your evaluation harness as hard evidence to make the application meaningfully better.

The standard here is simple. Not "it feels better." Show the numbers.

**Required**

1. **Advanced retrieval.** Implement at least one technique from [Week 4](https://maven.com/aimakerspace/ai-eng-bootcamp/11/home) (e.g., hybrid search, reranking, GraphRAG). In 1–2 sentences, explain why you expect it to help with _your_ failure modes.
2. **One harness or context change** targeting a failure mode from your taxonomy. For example: rewriting prompts or tool descriptions, adding a planning step, delegating to a subagent, changing your memory write strategy, swapping a model, or adding a guardrail.
3. **A before/after results table** comparing your baseline against each change across retrieval, agent, end-to-end, and custom metrics, plus cost and latency.
4. **Regression check.** Did your improvements break anything that used to work? Which examples got worse, and why?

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

## Layout

    app/            FastAPI backend and everything Python (a package: app.main, app.agent, ...)
      main.py         FastAPI app: /api/ingest, /api/chat
      auth.py         /api/register, /api/login, /api/logout-all (Postgres)
      agent.py        LangGraph orchestration; agent chooses and ToolNode executes tools
      tools.py        LangChain tool factories for book search, page reads, and library listing
      utility.py      Shared retrieval, passage formatting, reranking, and answer-check helpers
      clients.py      Qdrant, OpenAI, Tavily clients and the per-request time budget
      scripts/        maintenance scripts (offline)
    frontend/       React (Vite) app
    pyproject.toml  Python dependencies (uv), locked in uv.lock
    .env.example    env vars for the backend and frontend (copy to .env)
    vercel.json     Vercel Services config: /api/* goes to the backend, everything else to frontend/

## Local dev

    cp .env.example .env      # then fill in the values

Start FastAPI from the repo root. The app loads `.env` from the root by itself:

    uv run uvicorn app.main:app --reload

In another terminal, start the React app. Vite forwards `/api` to `localhost:8000`:

    cd frontend
    npm install
    npm run dev

## Deploy

Python dependencies are listed in `pyproject.toml` and locked in `uv.lock`, both at the repo root, which Vercel reads at build time. After you change them (`uv add ...`), commit `uv.lock`. The `uvicorn` dev and `evals` groups are not deployed.

## Run RAG evaluations

The golden set contains 30 answerable and 10 intentionally unanswerable questions from the PDFs in `data/`. Upload and index both PDFs in the account you want to test, then run this from the repository root:

uv run --group dev python -m app.scripts.claim_books --email you@example.com --upload-data
uv run --group dev python -m app.scripts.claim_books --email you@example.com --upload-data --apply
uv run python -m app.scripts.evaluate_retrievers eval --retriever <<RETRIEVER_TYPE>> --k 5
uv run python -m app.scripts.evaluate_retrievers compare --k 5

uv run --group evals python -m app.evals.run_eval --user you@example.com

The upload command is a dry run unless `--apply` is passed. Use the same account email for upload and evaluation. This local script extracts PDF text and page labels; the browser uploader additionally detects printed page numbers and bookmarks.

The runner loads `.env`, calls the local answer graph for each question, captures its retrieved contexts, and scores the results with RAGAS and DeepEval. It writes per-question outputs and scores to `data/rag_eval_results.json` (ignored by Git). Both frameworks use `OPENAI_API_KEY`; RAG retrieval also requires `QDRANT_URL` and `QDRANT_API_KEY`.

For a small trial run, use `--limit 2`. Other options include `--only-answerable`, `--skip-ragas`, `--skip-deepeval`, `--timeout 120`, and `--dry-run`. Web search is disabled by default so the set tests the indexed PDFs; pass `--allow-web` to include Tavily results. Set `EVAL_USER` instead of passing `--user` if preferred. The evaluator model defaults to `gpt-4o-mini`; override it with `EVAL_MODEL`.

**One project (Vercel Services, beta).** The root `vercel.json` defines two services: `frontend` (Vite, in `frontend/`) and `backend` (FastAPI `app.main:app`, built from the repo root so it sees `pyproject.toml`, with a 300s `maxDuration`). `/api/*` goes to the backend and everything else to the frontend, on the same domain, so no CORS setup is needed.

1. Push the repo to GitHub and import it in Vercel. Leave the Root Directory as the repo root, and set the framework preset to **Services** if Vercel doesn't pick it up.
2. In Project Settings, add the env vars from `.env.example`.
3. Deploy.

**Fallback: two projects.** Use this if Services isn't available on your account.

1. Create the backend project with Root Directory = repo root and framework FastAPI. It finds `app/main.py` through `[tool.vercel]` in `pyproject.toml`. Add the env vars, set `CORS_ORIGINS` to the frontend URL, and set the function max duration to 300s in Project Settings.
2. Create the frontend project with Root Directory `frontend/` and framework Vite. Set `VITE_API_URL` to the backend URL.

## Page numbers

Citations use the page number printed in the book, not the position in the PDF file. On upload, the browser ([frontend/src/pages.js](frontend/src/pages.js)) takes the PDF's own page labels (what Acrobat and Preview show) when it has them. Otherwise it reads the numbers printed in headers and footers and applies the offset most pages agree on. If neither works, citations say "PDF page N". The upload status line tells you which method was used. Books uploaded before this change show "PDF page N" until you upload them again. Re-uploading replaces the book's passages in place, and a final cleanup step (`/api/books/finalize`) removes any leftovers from the earlier upload.

## Auth

Add a Postgres database in Vercel (Storage tab, Neon) and connect it to the project; this sets `DATABASE_URL`. Also set `JWT_SECRET`. Tables are created (and older ones upgraded) on the first request. The first account can always be created from the login screen; after that sign-ups stay closed unless `ALLOW_SIGNUP=true`.

- **Sessions** are 7-day tokens, checked against the `users` table on every request. Deleting a user, or clicking **Sign out everywhere** (which bumps `users.token_version`), ends all of that account's sessions immediately.
- **Login limits:** 5 failed attempts for one email, or 20 from one IP, within 15 minutes return HTTP 429 until the window passes. Failures are kept in `login_failures` for a day. To unlock someone early: `DELETE FROM login_failures WHERE email = '...';`
- **Libraries are per account.** Each passage stores its `owner`, and searches only see the signed-in user's books. Books uploaded before this existed have no owner and are invisible. Either delete the Qdrant collection and re-upload, or give them to one account (dry run first, then `--apply`):

      uv run python -m app.scripts.claim_books --email you@example.com --apply

## Agent (LangGraph)

`/api/chat` runs a LangGraph state machine (`build_graph()` in `app/agent.py`). A router decides what kind of reply is needed, a tool-calling agent researches, and the answer is drafted from the evidence the agent chose, then self-checked.

| Node                    | What it does                                                                                                                                                                         |
| ----------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `start_node`            | Decides to answer directly (small talk, simple general questions), research, or ask one clarifying question                                                                          |
| `agent`                 | Chooses one tool per turn, then loops over the result. It can call `done` with a standalone question and up to 8 passage IDs. The limit is `AGENT_MAX_STEPS` tool rounds (default 6) |
| `tools`                 | Executes the selected tool call using LangGraph's `ToolNode`, updating the conversation and research state                                                                           |
| `tool_round`            | Counts a completed tool call before returning to the agent, or routes to drafting when the `done` tool finishes research                                                             |
| `draft`                 | Writes a concise answer from book evidence with inline [n] citations                                                                                                                 |
| `fact_check` / `revise` | Self-check: is every claim supported by the evidence? If not, revise and re-check, up to `MAX_REVISIONS` times (default 1)                                                           |

```mermaid
graph TD;
    START([start]) --> start_node;
    start_node -. clarify .-> END([end]);
    start_node -. research .-> agent;
    start_node -. direct .-> checked;
    agent -. selected tool call .-> tools;
    tools --> tool_round;
    tool_round -. continue research .-> agent;
    tool_round -. done .-> draft;
    agent -. no tool call, step limit or time .-> draft;
    draft --> fact_check;
    fact_check -. unsupported claims .-> revise;
    revise -. re-check .-> fact_check;
    fact_check -. supported, or out of rounds/time .-> checked;
    revise -. no time .-> checked;
    checked --> finish;
    finish --> END;
```

The agent has no web-search tool. If the final book-answer verdict is partly supported or unsupported, the UI asks whether to show that answer or search the web instead. The latter calls the authenticated `/api/web-search` endpoint and displays Tavily results directly; those results are not passed back into the agent.

**Live progress.** `/api/chat` streams newline-delimited JSON: a `step` event for each step as it happens (for example "Searched Database Internals.pdf for “B-tree page splits”: 6 passages"), a `ping` every 10s while a step runs, and finally a `result` event (or an `error` event). The UI shows the steps while the agent works.

**Time budget.** Each question gets `TIME_BUDGET` seconds (default 240) inside the backend's 300s `maxDuration`, which is the Hobby plan's maximum (Pro allows up to 800s). Research stops early to leave 60s for the answer and its check, or 40% of a smaller budget. When time runs short, the optional steps are skipped. Every model call gets a timeout that fits the time left. Simple questions usually finish well before the budget; it's a ceiling, not a target.

To trace runs in LangSmith, optionally set `LANGSMITH_TRACING=true` and `LANGSMITH_API_KEY`.
