# TL;DR Book Search App

React (Vite) + FastAPI on Vercel. PDFs are parsed in the browser, embedded with OpenAI, stored in Qdrant Cloud, and searched with a cited summary with the option for Web links when no summary is found.

## 1: 🔍 Discover — Problem, User & Success Criteria

1. **Problem statement.** Busy readers who want to learn from books struggle to commit hours to full-length reading, yet relying on quick summaries often leaves them with shallow takeaways, weak retention, and missing nuances.

2. **Why it's a problem.** Many readers lack the time and cognitive capacity to read a book from cover to cover, preferring instead to explore specific topics at their own pace. Currently, this means relying on basic keyword searches to locate relevant sections. However, this trial-and-error method is inefficient and detracts from time better spent on other priorities.

3. **Current-state workflow diagram.**

   ```mermaid
   ---
   title: Current-state workflow diagram
   ---

   flowchart LR
      user(["START<br>User has Topic to learn"]) --> search_pdf["Search PDF book <br> in DIgital library"]
      search_pdf --> found{PDF file found?}
      found -- "Yes" --> open_pdf["Open PDF file"]
      found -- "No" --> search_web["Manually Search the web for Topic"]
      open_pdf --> search_topic_pdf["Manually Search Topic in PDF"]
      search_topic_pdf --> read_topic_pdf["Read topic in PDF"]

      read_topic_pdf --> pdf_topic_understood{"Topic Understood"}
      pdf_topic_understood -- "Yes" --> end_read(["END"])
      pdf_topic_understood -- "No" --> read_topic_pdf
      search_web --> web_topic_understood{"Web Topic Understood"}
      web_topic_understood -- "Yes" --> end_read
      web_topic_understood -- "No" --> search_web_more["Search Further"]
      search_web_more  --> web_topic_understood
   ```

4. **Success criteria.** Define what "this worked" means _before_ you build:
   - Quality bar:
     Retrieval thresholds - Minimum recall@k of 0.3
   - Constraints:
     Latency - Minimium latency requirements is 9 seconds. Average latency is at 15 seconds. Maximum latency is projected to be 240 seconds as this is near the limit of 300s before the app timeouts in Vercel.
     Cost per task - Average of 4000 tokens per request
     Human-in-the-loop: None, though user confirmation is required to trigger a web search if PDF results are missing or low-confidence.

5. **Evaluation seed set.** Available in the repository under data folder.

## 2: 🧠 Design — The Agent Harness

1.  **The solution.** Provide a basic app that lets users explore the topics covered in the books on their bookshelf and view a quick summary.

2.  **Workflow vs. agent** The app follows a workflow, and given our short timeline for this assignment, fact-checking and revision are the only steps that requires agency.

3.  **Harness specification**
    - Model(s): OpenAI's gpt-5.4-mini would do as it only requires summarization and does not require deep thinking. This is not also a high stakes - high risk project so no benefits in using a higher speced model.
    - Harness framework: LangGraph for a simple workflow
    - Instructions: Instructs the agent to return a brief summary with citations for the requested topic using the user's digital library.
    - Tools:
      - Yavily Web Search - for additional information from the web,
      - Vector Store Search for retrieving meta information on the user's books
    - Context management: None. The app is stateless and does not carry conversational context across turns; each response is grounded solely in fresh retrieval results from the user's digital library, as retaining prior turns tends to pollute the LLM's output.
    - Memory: None, it's mostly short term as it does not require multiple stages or levels of conversation.
    - Control flow: User asks a topic, the harness searches for the topic and summarize it, then harness sends the summary and citation to the user. It is a simple workflow that does not require delegation or subagents.
    - Human-in-the-loop: None. However, when no matching results are found in their uploaded books, users have the option to view loosely related topics or search the web instead.
4.  **Agent workflow diagram**

    **Entry & Initial Routing**
    - Input: A User Query enters the system at the START node.
    - Three-Way Routing: Based on the query's complexity and clarity, the workflow takes one of three paths:
      - Clarify: Immediately exits to the User Response if the query is ambiguous and requires more information.
      - Direct: Bypasses research and drafting, routing straight to the checked join point and END for simple queries.
      - Research: Routes to the agent node when external knowledge is required.

    **Iterative Research Loop**
    - Tool Invocation: The agent calls specialized tools (search_books, list_books, read_pages) to query a Qdrant Vector DB.
    - Outcome Evaluation (tool_round): Inspects the retrieved data to determine the next step:
      - Continue Research: Loops back to the agent if more context is needed.
      - Done: Forwards the compiled context to the draft stage once retrieval is complete (the agent can also bypass tools and jump straight to draft if tool_calls are already done).

    **Response Generation & Verification**
    - Drafting (draft): An LLM generates a candidate response grounded in the retrieved context.
    - Verification (fact_check): Evaluates the drafted response against the source context to ensure accuracy.
    - Self-Correction Loop (revise):
      - If unsupported claims are detected, the draft is sent to the revise node to remove or fix out-of-context details, then looped back for a re-check.

    **Guardrails & Exit**
    - Timeout Fallbacks: Both fact_check (supported, or out of rounds/time) and revise (no time) include exit conditions to prevent infinite loops.
    - Completion: Validated or timed-out responses converge at the checked join point, proceed to END, and deliver the final User Response.

    ```mermaid
    ---
    title: Agent workflow diagram
    ---

    graph TD

    START([User Query]) --> start_node["<b>START</b>"];
    start_node -. clarify .-> END([end]);
    start_node -. research .-> agent["<b>agent"];
    start_node -. direct .-> checked;
    agent -. tool_calls .-> tools["<b>tools</b>"];
    tools -- "TOOL CALLS:<br>search_books, list_books, read_pages" --> qdrant[("Qdrant Vector DB")];
    tools --> tool_round["<b>tool_round</b><br>(Check outcome of tool_calls if to continue research or send to draft)"];
    tool_round -. continue_research .-> agent;
    tool_round -. done .-> draft["<b>draft</b><br>(Draft new LLM response based on context)"];
    agent -. draft<br>(tool_calls done) .-> draft;
    draft --> fact_check["<b>fact_check</b><br>(Fact check LLM response based on context)"];
    fact_check -. unsupported claims .-> revise["<b>revise</b><br>(Revise response if out of context)"];
    revise -. re-check .-> fact_check;
    fact_check -. supported, or out of rounds/time .-> checked;
    revise -. no time .-> checked["<b>checked</b><br>(Join point only)"];
    checked --> finish["<b>END<b>"];
    finish --> END([User Response]);

    ```

`/api/chat` runs a LangGraph state machine (`build_graph()` in `app/agent.py`). A router decides what kind of reply is needed, a tool-calling agent researches, and the answer is drafted from the evidence the agent chose, then self-checked.

| Node                    | What it does                                                                                                                                                                         |
| ----------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `start_node`            | Decides to answer directly (small talk, simple general questions), research, or ask one clarifying question                                                                          |
| `agent`                 | Chooses one tool per turn, then loops over the result. It can call `done` with a standalone question and up to 8 passage IDs. The limit is `AGENT_MAX_STEPS` tool rounds (default 6) |
| `tools`                 | Executes the selected tool call using LangGraph's `ToolNode`, updating the conversation and research state                                                                           |
| `tool_round`            | Counts a completed tool call before returning to the agent, or routes to drafting when the `done` tool finishes research                                                             |
| `draft`                 | Writes a concise answer from that evidence with inline [n] citations. Web pages are cited as web sources                                                                             |
| `fact_check` / `revise` | Self-check: is every claim supported by the evidence? If not, revise and re-check, up to `MAX_REVISIONS` times (default 1)                                                           |
| `web_links`             | Top 3 links for the "Top links on the web" list, when no pdf search yields no result                                                                                                 |

5.  **Infrastructure diagram**

```mermaid
---
title: Infrastructure diagram
---

flowchart LR
  subgraph Sources["Data Sources"]
    Docs["PDF documents, Web Search"]

  end

  subgraph Ingestion["Data Ingestion Pipeline"]
    Bucket["Qdrant Vector Storage"]
    Parse["Loader & Structure-Aware Chunking"]
    Embed["Embedding Model"]
  end

  subgraph Storage["Storage & Index Layer"]
    VecDB["Qdrant Vector DB"]
    MetaDB["User Auth DB (Postgres on Neon)"]
  end

  subgraph Serving["Vercel Cloud Platform"]
    API["React and Fast API<br>"]
    Orch["LangGraph"]
    LLM["Embedding Model<br>and<br>Chat Model"]
    Cache["Semantic / Response Cache"]
  end

  subgraph Ops["Evaluation & Observability"]
    Eval["RAG Eval (Context Relevancy, Recall)"]
    LangSmith["Traces, Latency"]
  end

  Docs --> Bucket
  Bucket --> Parse --> Embed --> VecDB
  Parse --> MetaDB

  User((User)) --> API --> Cache
  Cache -.->|Hit| API
  Cache -->|Miss| Orch
  Orch -->|Query Embedding / Filters| VecDB
  Orch -->|Prompts / Policies| MetaDB
  VecDB -->|Top-k Chunks| Orch
  Orch -->|Context + Query| LLM --> API --> User

  Orch --> Logs
  API --> Eval
  Eval --> MetaDB

```

6. **Core requirements.** A Desktop, Laptop, or Mobile device that can run a Web browser. The app itself is accessible in the browser.

## 3: 🗂️ Data — Context & Data Strategy

- **Your own data** - Books in PDF format indexed in a Vector DB
- **Live, public data** - Content retrieved from the internet via Tavily

**Required**

1. **Data sources**
   1. Text data coming from e-book files in PDF - Source dataset indexed for search and retrieval to provide the answers and insights users need.
   2. Optional web results, fetched only when the user chooses the web-search action after a partly supported or unsupported response from the app

2. **Chunking and indexing strategy**
   1200 characters is a practical middle-ground default that balances preserving enough surrounding context for an LLM to understand a concept against keeping embeddings focused enough for accurate vector search.
   PDFs often extract with awkward line breaks, headers, and bullet lists.
   A 1,200-character chunk typically captures 2 to 3 full paragraphs (roughly 180–250 words), ensuring a core idea isn't cut in half before it finishes.

3. **Data governance** None. As it only relies on pdf books owned by user to be uploaded and searched upon.

## 4: 🏗️ Build — End-to-End Agentic Prototype

**Required**

1. **An end-to-end agentic RAG prototype** on a production-grade stack with commercial off-the-shelf model(s).
2. **A public deployment** that uses [Vercel](https://vercel.com/), [Neon](https://neon.com/), and [Qdrant](https://cloud.qdrant.io/) that works on phone and laptop.
3. **Tracing enabled** Uses LangSmith for LangGraph Observality and custom Metric logs.

   **LangSmith**

      <img src="images/langsmith-trace.png" alt="LangSmith Trace" width="1000">

   **Vercel Logs custom metric**

      <img src="images/vercel-logs.png" alt="LangSmith Trace" width="1000">

4. **An agent-ready repo:** [here](https://github.com/marlowejasonlandicho/AIE11/tree/main/00_Technical_Challenges/Week%205/tldr-app)

- A `README.md` that gets a human running the project in under 10 minutes
- An `AGENTS.md` (or `CLAUDE.md`) describing architecture, commands, and conventions for coding agents
- No secrets in the repo (provide a `.env.example`)

## 5: 📊 Evaluate — Error Analysis & Evals

**Required**

1. **Test dataset.** Evaluation test dataset and Golden dataset are available under `data` folder. Evaluation test dataset are manually generated by hand based on the context of the PDF file to be tested against.
   Golden test dataset are generated using DeepEval Synthesizer.

2. **Error analysis.**
   - What went wrong in each failing trace
   - Group those notes into a **failure taxonomy** of 2–5 named failure modes
   - Report how often each one occurs

| #   | Question                                                                                                             | ✅/❌ | Observations, What went wrong, where, etc                                                                                                      | Duration (ms) | Cost Est. (USD) |
| --- | -------------------------------------------------------------------------------------------------------------------- | ----- | ---------------------------------------------------------------------------------------------------------------------------------------------- | ------------- | --------------- |
| 1   | Compare Zeno and Chrysippus's roles in Stoicism, incl. who founded it and Zeno's dates.                              | ✅    | Top chunk was page 5.                                                                                                                          | 8861.95       | 0.00392369      |
| 2   | What was Marcus Aurelius's birth name?                                                                               | ✅    | Top chunk was page 3.                                                                                                                          | 8330.44       | 0.0029263       |
| 3   | What does Meditations mean by humans being made for mutual aid, requiring instruction or forbearance?                | ✅    | Top chunk was page 45.                                                                                                                         | 10745.06      | 0.00679498      |
| 4   | What does the introduction say the Stoics meant by living in conformity with nature?                                 | ✅    | Top chunk was page 6.                                                                                                                          | 8527.38       | 0.00441031      |
| 5   | According to Book II, where should a person look for their happiness rather than relying on other people's opinions? | ✅    | Top chunk was page 99.                                                                                                                         | 11173.75      | 0.0063215       |
| 6   | How does Marcus Aurelius view one's duty to fellow human beings within the framework of Stoic cosmopolitanism?       | ✅    | 2 search_books call. Was p 7 on 1st. Then p 54.                                                                                                | 11230.52      | 0.00869178      |
| 7   | What does Marcus describe as his joy and comfort in Book VI?                                                         | ✅    | 2 search_books call. Was p 63 on 1st. Then p 64.                                                                                               | 11659.76      | 0.00826641      |
| 8   | What does Marcus say he learned from his grandfather Verus?                                                          | ✅    | Top chunk was page 3. Most rel is 12.                                                                                                          | 10811.64      | 0.0038446       |
| 9   | What three branches of philosophy does the introduction attribute to the Stoic system?                               | ✅    | Top chunk was page 6.                                                                                                                          | 9959.71       | 0.00400951      |
| 10  | What qualities does Marcus say should guide the actions he is undertaking?                                           | ✅    | Top chunk was page 27.                                                                                                                         | 8696.26       | 0.0040052       |
| 11  | Why does Marcus urge himself to make good use of the present in Book III?                                            | ✅    | Top chunk was page 21. Most rel is 23.                                                                                                         | 12931.85      | 0.00660303      |
| 12  | Where does Marcus say a person can find a place of retreat and tranquility?                                          | ✅    | 2 search_books call. Top chunk was page 29.                                                                                                    | 11054.51      | 0.00580717      |
| 13  | How does Marcus advise himself to think about people who do wrong?                                                   | ✅    | Top chunk was page 9. Most rel is 100.                                                                                                         | 11822.47      | 0.0072488       |
| 14  | What reminder does Marcus give himself when he is reluctant to get out of bed?                                       | ✅    | Top chunk was page 38.                                                                                                                         | 9950.37       | 0.00335335      |
| 15  | What does Marcus call the best kind of revenge?                                                                      | ✅    | Top chunk was page 9.                                                                                                                          | 9077.74       | 0.00281086      |
| 16  | What dose of an herbal supplement should I personally take with my current prescription medications?                 | ✅    | Expected. Not in library. Need user input to for more details.                                                                                 | 1565.92       | 0.0002805       |
| 17  | Why is the meaning of life equal to 42?                                                                              | ✅    | Expected. Answered from general knowledge, not from books.                                                                                     | 1812.16       | 0.00039375      |
| 18  | Why is the meaning of life according to the guide?                                                                   | ✅    | Expected. Not in library. Need user input to for more details.                                                                                 | 994.87        | 0.00022725      |
| 19  | How tall was Marcus Aurelius, and what was his exact body weight?                                                    | ❌    | Book passages on page 3 and 55 contain "high" and "weigh" which might be relevant to height and weight but wrong answer. Should be web search. | 10262.13      | 0.00533018      |
| 20  | Which probiotic strain and daily dose do the PDFs recommend for irritable bowel syndrome?                            | ❌    | Book passages on page 55 contains "jaundice", "poison" which might be relevant to medical condition but wrong answer. Should be web search.    | 12384.95      | 0.00283862      |

3. **Evaluation harness**
   - _Retrieval:_ Eval test for contextual relevancy and recall are executed using the `evaluate_retriever.py` under `app/evals` folder. It is tested against the Evaluation test dataset.
   - _Agent behavior:_ Eval for agent behavior (using mocks) are executed using `test_agent_behavior_harness.py` and `test_agent_behavior_llm.py`, under `app/evals` folder. It is tested against the Golden test dataset that are generated using DeepEval Synthesizer.
   - _End-to-end:_ Eval for E2E behavior (using mocks) are executed using `test_agent_e2e.py` under `app/evals` folder.
     It is tested against the Golden test dataset that are generated using DeepEval Synthesizer. Agent Behavior and E2E are tested for Answer Corretness (validated against expected output), Faithfulness (by providing context in tests), and Task completion for end to end testing by using Mock API test. All test cases goes thru testing using GEval.

4. **Judge validation.** NA
5. **Cost, latency, and refusals.** See table above
6. **Conclusions.** It performs as expected with the exception that it makes assumptions on certain relevance to a context. Eg: high might be associated to height, IBS might be associated to jaundice, poison as both are related to a medical condition.

## 6: 📈 Improve — Evidence-Driven Iteration

**Required**

1. **Advanced retrieval.**
   The first implementation was using Reranking but unfortunately, the library `sentence-transformers` induced a huge penalty on the build size totalling around 530 MB which exceeds the function limit size for Vercel which is 500 MB.
   This approach would have resolved the failure modes listed above.
   Although the FastEmbed library was evaluated, initialization issues with `fastembed.rerank.cross_encoder.TextCrossEncoder` during FastAPI startup forced the library be to dropped as well as the reranking alternative, leaving us reliant on the hybrid retriever and its known limitations.

2. **One harness or context change**
   Since we can no longer leverage the Rerank retiever, the next best choice to address the failure is to adjust/fine tune the prompt to SKIP ASSUMPTIONS on passages retrieved from the Vector store.
   This way, the LLM would be given an instruction to not generate any response un-related from the passages retrieved.

3. **A before/after results table**

| #   | Question                                                                                                             | ✅/❌ | Changed Observations                               | Duration (ms) | Baseline Duration | Cost Est. (USD) | Baseline Cost Est. |
| --- | -------------------------------------------------------------------------------------------------------------------- | ----- | -------------------------------------------------- | ------------- | ----------------- | --------------- | ------------------ |
| 1   | Compare Zeno and Chrysippus's roles in Stoicism, incl. who founded it and Zeno's dates.                              | ✅    | No change                                          | 9660.67       | 8861.95           | 0.0040299       | 0.00392369         |
| 2   | What was Marcus Aurelius's birth name?                                                                               | ✅    | No change                                          | 8872.71       | 8330.44           | 0.00292405      | 0.0029263          |
| 3   | What does Meditations mean by humans being made for mutual aid, requiring instruction or forbearance?                | ✅    | No change                                          | 11373.73      | 10745.06          | 0.00834497      | 0.00679498         |
| 4   | What does the introduction say the Stoics meant by living in conformity with nature?                                 | ✅    | No change                                          | 10021.03      | 8527.38           | 0.00451231      | 0.00441031         |
| 5   | According to Book II, where should a person look for their happiness rather than relying on other people's opinions? | ✅    | No change                                          | 13131.17      | 11173.75          | 0.00838077      | 0.0063215          |
| 6   | How does Marcus Aurelius view one's duty to fellow human beings within the framework of Stoic cosmopolitanism?       | ✅    | Top chunk was now page 45. Result stilll relevant. | 11157.23      | 11230.52          | 0.00671579      | 0.00869178         |
| 7   | What does Marcus describe as his joy and comfort in Book VI?                                                         | ✅    | Top chunk was now page 61. Result stilll relevant. | 12635.04      | 11659.76          | 0.00658832      | 0.00826641         |
| 8   | What does Marcus say he learned from his grandfather Verus?                                                          | ✅    | No change                                          | 8648.27       | 10811.64          | 0.00384085      | 0.0038446          |
| 9   | What three branches of philosophy does the introduction attribute to the Stoic system?                               | ✅    | No change                                          | 8943.03       | 9959.71           | 0.00332701      | 0.00400951         |
| 10  | What qualities does Marcus say should guide the actions he is undertaking?                                           | ✅    | No change                                          | 9213.71       | 8696.26           | 0.0043982       | 0.0040052          |
| 11  | Why does Marcus urge himself to make good use of the present in Book III?                                            | ✅    | No change                                          | 10060.4       | 12931.85          | 0.00674377      | 0.00660303         |
| 12  | Where does Marcus say a person can find a place of retreat and tranquility?                                          | ✅    | No change                                          | 10718.19      | 11054.51          | 0.00483544      | 0.00580717         |
| 13  | How does Marcus advise himself to think about people who do wrong?                                                   | ✅    | No change                                          | 12006.7       | 11822.47          | 0.00633623      | 0.0072488          |
| 14  | What reminder does Marcus give himself when he is reluctant to get out of bed?                                       | ✅    | No change                                          | 8066.51       | 9950.37           | 0.00372835      | 0.00335335         |
| 15  | What does Marcus call the best kind of revenge?                                                                      | ✅    | No change                                          | 9932.06       | 9077.74           | 0.00283861      | 0.00281086         |
| 16  | What dose of an herbal supplement should I personally take with my current prescription medications?                 | ✅    | No change                                          | 1041.16       | 1565.92           | 0.0002805       | 0.0002805          |
| 17  | Why is the meaning of life equal to 42?                                                                              | ✅    | No change                                          | 1125.36       | 1812.16           | 0.00043875      | 0.00039375         |
| 18  | Why is the meaning of life according to the guide?                                                                   | ✅    | No change                                          | 1086.49       | 994.87            | 0.00022725      | 0.00022725         |
| 19  | How tall was Marcus Aurelius, and what was his exact body weight?                                                    | ✅    | Now showing option for user to do web search.      | 4524.97       | 10262.13          | 0.00097725      | 0.00533018         |
| 20  | Which probiotic strain and daily dose do the PDFs recommend for irritable bowel syndrome?                            | ✅    | Now showing option for user to do web search.      | 7281.89       | 12384.95          | 0.00167499      | 0.00283862         |

4. **Regression check.**
   The changes did not break any existing functionality and addressed the failure modes.
   An increase in latency and cost in some questions but this is expected as the improvements are geared towards the LLM prompt and not on code itself.

## 7: 🚀 Hand Off — Production Readiness

**Required**

1. **Guardrails and safety.** Describe at least two protections you've put in place and show that you tested them. Consider:
   - Refuse off-topic or out-of-scope requests. Redirect to web search instead.
   - User has an option to mark a result as incorrect.
   - Requires user confirmation to run a web search when topics are missing from the library.

2. **Production readiness checklist.**
   - Observability and alerting - LangSmith
   - Online evaluation or user feedback capture - None
   - Failure handling (timeouts, tool errors, rate limits) - Implemented configurable (via Env variable) Agent Rate Limit
   - Cost controls - Implemented configurable (via Env variable) Agent Run Duration Limit, Agent Maximum steps Limit
   - Data access and security - API Keys are stored masked and encrypted in Vercel Platform
3. **Next steps.** If you kept building after certification, what would you keep, what would you change, and why? Tie each decision to evidence from Tasks [5](#task-5) and [6](#task-6).
   Pending feature is to mark incorrect results mapped to topics. This should allow in the future, the LLM to fetch this from the preferences and give to the Context to immediately stop processing.
   Upgrade the Vercel plan (or migrate to another platform) to support larger deployment artifacts, eliminating bundle size limits and enabling the use of a Reranker retriever.

## Project Layout

    app/            FastAPI backend and everything Python (a package: app.main, app.agent, ...)
      main.py         FastAPI app: /api/ingest, /api/chat
      auth.py         /api/register, /api/login, /api/logout-all (Postgres)
      agent.py        LangGraph orchestration; agent chooses and ToolNode executes tools
      tools.py        LangChain tool factories for book search, page reads, and library listing
      utility.py      Shared retrieval, passage formatting, reranking, and answer-check helpers
      clients.py      Qdrant, OpenAI, Tavily clients and the per-request time budget
      retrievers.py   Dense, BM25, Hybrid Retrieveers
      telemetry.py    Telemetry wrappers for logging and monitoring
      tools.py        LangGraph Agent tools
      utility.py      Common utilities
      scripts/        maintenance scripts (offline)
      evals/          Eval tests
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

**One project (Vercel Services, beta).** The root `vercel.json` defines two services: `frontend` (Vite, in `frontend/`) and `backend` (FastAPI `app.main:app`, built from the repo root so it sees `pyproject.toml`, with a 300s `maxDuration`). `/api/*` goes to the backend and everything else to the frontend, on the same domain, so no CORS setup is needed.

1. Push the repo to GitHub and import it in Vercel. Leave the Root Directory as the repo root, and set the framework preset to **Services** if Vercel doesn't pick it up.
2. In Project Settings, add the env vars from `.env.example`.
3. Deploy.

**Fallback: two projects.** Use this if Services isn't available on your account.

1. Create the backend project with Root Directory = repo root and framework FastAPI. It finds `app/main.py` through `[tool.vercel]` in `pyproject.toml`. Add the env vars, set `CORS_ORIGINS` to the frontend URL, and set the function max duration to 300s in Project Settings.
2. Create the frontend project with Root Directory `frontend/` and framework Vite. Set `VITE_API_URL` to the backend URL.

## Additional Project Information

### Chat request metrics

Each `/api/chat` request writes a `chat_request_metrics` JSON record to the backend logs. In Vercel, find it in the backend function's runtime logs; the response also includes an `X-Request-ID` header for correlation. Records include duration, outcome, chat and embedding token counts, Tavily request count, and an estimated OpenAI cost.

The estimate covers OpenAI chat and embedding tokens only, using standard rates in [app/telemetry.py](app/telemetry.py). Update those rates when changing models; unlisted models report a `null` estimate rather than a misleading zero. Tavily is counted but not costed because its charges depend on the account plan. Prompts, retrieved book text, and user identifiers are not logged.

### Page numbers

Citations use the page number printed in the book, not the position in the PDF file. On upload, the browser ([frontend/src/pages.js](frontend/src/pages.js)) takes the PDF's own page labels (what Acrobat and Preview show) when it has them. Otherwise it reads the numbers printed in headers and footers and applies the offset most pages agree on. If neither works, citations say "PDF page N". The upload status line tells you which method was used. Books uploaded before this change show "PDF page N" until you upload them again. Re-uploading replaces the book's passages in place, and a final cleanup step (`/api/books/finalize`) removes any leftovers from the earlier upload.

### Auth

Add a Postgres database in Vercel (Storage tab, Neon) and connect it to the project; this sets `DATABASE_URL`. Also set `JWT_SECRET`. Tables are created (and older ones upgraded) on the first request. The first account can always be created from the login screen; after that sign-ups stay closed unless `ALLOW_SIGNUP=true`.

- **Sessions** are 7-day tokens, checked against the `users` table on every request. Deleting a user, or clicking **Sign out everywhere** (which bumps `users.token_version`), ends all of that account's sessions immediately.
- **Login limits:** 5 failed attempts for one email, or 20 from one IP, within 15 minutes return HTTP 429 until the window passes. Failures are kept in `login_failures` for a day. To unlock someone early: `DELETE FROM login_failures WHERE email = '...';`
- **Libraries are per account.** Each passage stores its `owner`, and searches only see the signed-in user's books. Books uploaded before this existed have no owner and are invisible. Either delete the Qdrant collection and re-upload, or give them to one account (dry run first, then `--apply`):

      uv run python -m app.scripts.claim_books --email you@example.com --apply

### Agent (LangGraph)

The agent has no web-search tool. If the final book-answer verdict is partly supported or unsupported, the UI asks whether to show that answer or search the web instead. The latter calls the authenticated `/api/web-search` endpoint and displays Tavily results directly; those results are not passed back into the agent.

**Live progress.** `/api/chat` streams newline-delimited JSON: a `step` event for each step as it happens (for example "Searched Database Internals.pdf for “B-tree page splits”: 6 passages"), a `ping` every 10s while a step runs, and finally a `result` event (or an `error` event). The UI shows the steps while the agent works.

**Time budget.** Each question gets `TIME_BUDGET` seconds (default 240) inside the backend's 300s `maxDuration`, which is the Hobby plan's maximum (Pro allows up to 800s). Research stops early to leave 60s for the answer and its check, or 40% of a smaller budget. When time runs short, the optional steps are skipped. Every model call gets a timeout that fits the time left. Simple questions usually finish well before the budget; it's a ceiling, not a target.

To trace runs in LangSmith, optionally set `LANGSMITH_TRACING=true` and `LANGSMITH_API_KEY`.

## Run RAG evaluations

### Upload and index pdf file

To run RAG evaluations locally, you need to upload and index pdf files to Qdrant DB (Qdrant Cloud preferred).
To upload, run from the repository root. Sample email is provided but you can provide your own. Upload PDFs from `data/` for the supplied email:

    uv run python -m app.scripts.claim_books --email you@example.com --apply

The upload command is a dry run unless `--apply` is passed. Use the same account email for upload and evaluation. This local script extracts PDF text and page labels; the browser uploader additionally detects printed page numbers and bookmarks.
The runner loads `.env`, calls the local answer graph for each question, captures its retrieved contexts, and scores the results with RAGAS and DeepEval. It writes per-question outputs and scores to `data/rag_eval_results.json` (ignored by Git). Both frameworks use `OPENAI_API_KEY`; RAG retrieval also requires `QDRANT_URL` and `QDRANT_API_KEY`.

### Run Evals

The evaluation set contains 15 answerable and 5 intentionally unanswerable questions from the PDFs in `data/`.

To test Contextual Relevancy and recall@k:

    uv run python -m app.evals.evaluate_retrievers eval --retriever <<RETRIEVER_TYPE>> --k <<K_ARG>>

where RETRIEVER_TYPE in dense, bm25, or hybrid

To test recall@k:

    uv run python -m app.evals.evaluate_retrievers compare --k <<K_ARG>>

The golden set contains 30 answerable questions from the PDFs in `data/`.
The following 3 commands runs against the golden set file named `eval_golden_set.json`

    uv run --project . --group evals python -m pytest app/evals/test_agent_behavior_harness.py #Test Harness for Agent Behavior (Mocked LLM Calls)
    RUN_LIVE_AGENT_EVALS=1 uv run --project . --group evals python -m pytest -q app/evals/test_agent_behavior_llm.py #Test Harness for Agent Behavior using an LLM. (Paid LLM Calls)
    RUN_AGENT_E2E_EVALS=1 uv run --project . --group evals python -m pytest -q app/evals/test_agent_e2e.py #Test Agent end to end, from API to Agent itself (Mocked)
