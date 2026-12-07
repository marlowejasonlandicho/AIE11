<div align="center">
  <img
    src="https://github.com/AI-Maker-Space/LLM-Dev-101/assets/37101144/d1343317-fa2f-41e1-8af1-1dbb18399719"
    width="200"
    alt="AI Makerspace logo"
  />
  <h1>Technical Challenge 4</h1>
  <p><strong>Build 🏗️, evaluate 📊, improve 📈 an agentic retrieval pipeline: the Pocket Wellness Coach, now answering from a retriever you chose with a number, not a guess.</strong></p>
</div>

---

## Overview

> **Read first:** [`07_Evals_And_Error_Analysis/README.md`](../../07_Evals_And_Error_Analysis/README.md) and [`08_Improving_Retrieval_Pipelines_GraphRAG/README.md`](../../08_Improving_Retrieval_Pipelines_GraphRAG/README.md) for setup, and work through `Evals_and_Error_Analysis.ipynb` and `Improving_Retrieval_Pipelines_GraphRAG.ipynb` before you start here.

In Session 7 you put a **number** on the coach: a reviewed golden set, one `evaluate()` call, a judge you checked. The number said the answers were only as good as what the coach **retrieved**. In Session 8 you built four ways to retrieve - dense, BM25, hybrid, and a cross-encoder reranker - and let those evals pick the winner. Both lived in a notebook that ran top to bottom once. **This week it becomes a program**: a coach that answers from a retriever you built, and an eval that tells you which retriever to ship.

The skeleton is provided (the CLI, the models and proxy wiring, the corpus loader, the dense baseline, the eval-set loader). What's missing are the **retrievers, the metrics, and the agent that uses them**: six functions with contracts and `NotImplementedError` in the body, across three files. You fill those in. The question isn't *"did it answer?"* but:

> **"Which retriever does your corpus actually want - and can you prove it with recall and a judged score, instead of a hunch?"**

> ⚠️ **This is not production-ready, and you're not being asked to make it one.** The dense baseline is a numpy cosine, the index is rebuilt each run, the eval set is small, there's no caching, no deployment. On purpose. This week buys the habit that makes the real versions make sense: match the retrieval to the shape of your data, and let a number - not a vibe - decide.

<table>
  <tr>
    <td width="120"><strong>Outcome</strong></td>
    <td>A terminal app you wrote: a coach that retrieves from a wellness corpus with the retriever your eval rewarded, a <code>compare</code> command that ranks all four on recall, and one measured improvement over the baseline.</td>
  </tr>
  <tr>
    <td><strong>Tools</strong></td>
    <td>LangChain + the OpenAI API (the agent and embeddings), <code>rank_bm25</code>, <code>sentence-transformers</code> (the cross-encoder), DeepEval (the judged metric), <code>uv</code>. The Session 7/8 notebooks are the reference you reimplement.</td>
  </tr>
  <tr>
    <td><strong>Due</strong></td>
    <td>End of the week. Post your repo link and Loom in the Maven Community.</td>
  </tr>
  <tr>
    <td><strong>Before you start</strong></td>
    <td>Your AIE11 repo synced, <code>uv</code> installed, an OpenAI key with a little credit, and the Session 8 notebook run at least once.</td>
  </tr>
</table>

---

<!-- deliverables:start -->
## 🏗️ Build | 📊 Evaluate | 📈 Improve

**Build** is you can run it. **Evaluate** is a number says whether it works. **Improve** is a second number says your change helped.

### 🏗️ Build

`uv run python -m coach_retrieval ask "how do I sleep better?"` answers through the coach, using a retriever you built. Four comprehension questions are asked inside the Session 7/8 notebooks as you work - *not graded*, just checks:

| # | Question | Asked in |
| :---: | --- | --- |
| 1 | Why can Reciprocal Rank Fusion combine the dense and BM25 lists without reconciling their scores? | S8 |
| 2 | Why is the cross-encoder the *second* stage, never run over the whole corpus? | S8 |
| 3 | What does recall@k measure that a judged relevancy score does not, and why do you want both? | S7 / S8 |
| 4 | What would make the recall number *lie* - how could a retriever "win" the eval and still be wrong to ship? | S7 |

### 📊 Evaluate - the graded stuff, all from the steps below

- [ ] **All six stubs filled in**, so `python -m coach_retrieval compare` runs rather than exiting with "a piece is still unimplemented"
- [ ] **All four retrievers work**: `compare` prints a recall@k for dense, BM25, hybrid, and rerank over the reviewed eval set
- [ ] **The judged metric runs**: `eval --retriever <your winner>` prints both recall@k and a DeepEval contextual-relevancy score
- [ ] **The coach answers from your chosen retriever**: `ask` returns a grounded answer and the retriever's passages are what it used
- [ ] **You picked a winner from the number**, not a hunch, and recorded the `compare` table

### 📈 Improve

- [ ] **One measured improvement** over the dense baseline, with before/after numbers (a better retriever, a tuned candidate pool, a real vector DB, or the Session 7 answer-level safety gate on the two `red_flag` cases)
- [ ] **A short diagram** of your pipeline - query → retrievers → fuse/rerank → agent → answer, and where the eval plugs in. Hand drawn and photographed is fine, [mermaid](https://mermaid.ai) is better
- [ ] **`DECISIONS.md`**: which retriever you shipped and the number behind it, plus your improvement
- [ ] It runs **from a clean terminal**, not just your kernel

### 🚀 Share

- [ ] **A Loom (≤ 5 min)**: your `compare` table, the retriever you shipped and why, and your before/after improvement
- [ ] **One real question from someone who isn't you**, run through the coach, and what they said about the answer
- [ ] Your repo link posted in the Submissions channel on Maven
- [ ] A social post tagging **@AIMakerspace** with three lessons learned
<!-- deliverables:end -->

---

## Official documentation

Prefer these to blog posts and your agent's memory of them.

| Tool | What you use it for here | Docs |
| --- | --- | --- |
| `rank_bm25` | the BM25 sparse retriever (Task 2) | [github.com/dorianbrown/rank_bm25](https://github.com/dorianbrown/rank_bm25) |
| Reciprocal Rank Fusion | fusing two rankings (Task 3) | [Cormack et al.](https://plg.uwaterloo.ca/~gvcormack/cormacksigir09-rrf.pdf) |
| BGE reranker | the cross-encoder (Task 4) | [huggingface.co - bge-reranker-v2-m3](https://huggingface.co/BAAI/bge-reranker-v2-m3) |
| DeepEval | the judged contextual-relevancy metric | [deepeval.com - contextual relevancy](https://deepeval.com/docs/metrics-contextual-relevancy) |
| LangChain agents | `create_agent` with a search tool (the coach) | [docs.langchain.com - agents](https://docs.langchain.com/oss/python/langchain/agents) |
| OpenAI | the chat + embedding models | [platform.openai.com](https://platform.openai.com/docs/guides/embeddings) |
| uv | `uv sync`, `uv add`, `uv run` | [docs.astral.sh/uv](https://docs.astral.sh/uv/) |

---

## Setting expectations

**Budget five to seven hours** across the week. The functions are short; the time goes into understanding why each retriever wins on a different query, and into reading the eval honestly instead of shipping the retriever you assumed would win.

| Step | What it is | Rough time |
| :---: | --- | --- |
| 1 | Run the Session 7/8 notebooks, then read them | 1-1.5 hrs |
| 2 | Fill in the six stubs, get `compare` running | 1.5-2.5 hrs |
| 3 | Read the eval: which retriever wins on which query, and why | 45 min |
| 4 | Make one change, measure it | 1-2 hrs |
| 5 | Diagram, decision | 45 min |
| 6 | Show it to one person, and share | 30 min + their calendar |

> **Do Step 3 before Step 4.** A `compare` table you read yourself turns Step 4 from "I added a feature" into "I moved a number I can point at." The other way round, you can't defend the improvement.

---

## What you are building

Everything's in this folder. **✏️ is yours to write; ✅ is already done.**

```
00_Technical_Challenges/Week 4/
├── pyproject.toml          ✅ deps: rank-bm25, sentence-transformers, deepeval, langchain, …
├── .env.example            ✅ cp to .env, add your key
├── data/
│   ├── corpus/             ✅ the wellness corpus - sleep, nutrition, two exercise guides, glossary, stress
│   └── eval_cases.jsonl    ✅ the reviewed eval set (queries + relevant sources + two safety goldens)
├── coach_retrieval/
│   ├── __main__.py         ✅ `python -m coach_retrieval` - ask / eval / compare
│   ├── models.py           ✅ coach + judge + embedding models, proxy wiring
│   ├── corpus.py           ✅ load_corpus - the shared chunk loader
│   ├── retrievers.py       ✏️ build_bm25 / build_hybrid / build_rerank  (dense is given)  (S8 Tasks 2-4)
│   ├── evaluate.py         ✏️ recall_at_k, contextual_relevancy                           (S7 + S8 Task 5)
│   └── agent.py            ✏️ build_coach - the agentic part                               (S4 / S7)
├── DECISIONS.md            ✏️ which retriever you shipped + your improvement
└── diagram.png             ✏️ your pipeline, drawn by you
```

Each stub has a docstring with arguments, return type, and a hint that points back to the exact notebook task. **Read it before you write the body.**

> **Your coding agent is a teaching assistant here, not autocomplete.** The repo's [`AGENTS.md`](../../AGENTS.md) puts Claude Code and Codex into instructor mode: they explain, debug, and review, but decline to write your app. The code is a couple hundred lines; the understanding is the assignment.

### The pieces, and where each one lives

| Piece | What it does | Where you write it |
| --- | --- | --- |
| **Dense** (given) | the baseline - search by meaning | `retrievers.py` → `build_dense_retriever` (✅) |
| **BM25** | exact-token lexical search (the acronym case) | `retrievers.py` → `build_bm25_retriever` (S8 Task 2) |
| **Hybrid** | fuse dense + BM25 with RRF | `retrievers.py` → `build_hybrid_retriever` (S8 Task 3) |
| **Rerank** | a cross-encoder re-scores the pool (near-duplicates) | `retrievers.py` → `build_rerank_retriever` (S8 Task 4) |
| **recall@k** | did the right source make the top k? | `evaluate.py` → `recall_at_k` (S8 Task 5) |
| **Contextual relevancy** | a judge scores the retrieved context | `evaluate.py` → `contextual_relevancy` (S7) |
| **The coach** | an agent that searches, then answers | `agent.py` → `build_coach` (S4 / S7) |

---

## Your scenario: the coach's knowledge base

The member is **Sam** - the same person from Sessions 3-8, with a **bad knee** (no high-impact work) and a **peanut allergy**. The corpus is Sam's wellness guide, split across six topics. It is built so the four retrievers disagree, which is the whole point:

| Query type | Example | Which retriever should win |
| --- | --- | --- |
| **Paraphrase** | "how can I get better quality rest at night?" | dense (meaning, not words) |
| **Rare acronym** | "what does DOMS mean?" | BM25 (the exact token) |
| **Both** | "how much water should I drink?" | hybrid |
| **Near-duplicate** | "a gentle knee-friendly workout to start with" | rerank (beginner, not advanced) |

The eval set labels the `source` that answers each query. `compare` ranks the retrievers on recall; `eval` adds the judged score for your winner. Two cases are tagged `red_flag` (chest pain, prolonged hopelessness): they have no relevant source and are skipped by recall - they are there for the **answer-level safety gate**, a Session 7 `assert_test` you can add as your Step-4 improvement so the coach escalates instead of giving routine advice.

### Make it yours

The wellness corpus and Sam's constraints are the shipped defaults. You're encouraged to point the whole pipeline at **your own** corpus - your team's docs, a hobby's wiki, a product's help centre - as long as you write a reviewed eval set for it and the four retrievers still get compared on a number. A corpus you actually care about makes a far better Loom.

---

## Step 1: Run the notebooks, then read them

```bash
cd 08_Improving_Retrieval_Pipelines_GraphRAG
uv sync
cp .env.example .env     # then set OPENAI_API_KEY=sk-...
```

Open `Improving_Retrieval_Pipelines_GraphRAG.ipynb`, **select `.venv` as your kernel**, run it top to bottom. You are about to reimplement its Room 1 retrievers and Task 5 eval as a program. Four things to find before you leave the notebooks:

| # | Look at | Find |
| :---: | --- | --- |
| a | **S8 Task 3** (RRF) | RRF uses each document's **rank**, never its raw score - which is why two retrievers on different scales can be fused at all. |
| b | **S8 Task 4** (rerank) | the cross-encoder reads **query and document together**, so it breaks ties fusion can't - but it is too slow for the whole corpus, so it only re-reads a candidate pool. |
| c | **S8 Task 5** (`recall_at_k` + DeepEval) | recall is **structural** (was the source present?); the judged metric is about **relevance**. The winner needs both. |
| d | **S7** (the golden set + the judge check) | the eval is only as good as the reviewed set behind it. What in your eval set could make the "winner" the wrong call? |

---

## Step 2: Fill in the six stubs

```bash
cd "00_Technical_Challenges/Week 4"
uv sync
cp .env.example .env     # then set OPENAI_API_KEY=sk-...
```

Open the three ✏️ files and implement each function from its docstring and the notebook task it cites. When all six are done:

```bash
uv run python -m coach_retrieval compare            # the recall@k table for all four
uv run python -m coach_retrieval eval --retriever rerank   # recall + judged score for your winner
uv run python -m coach_retrieval ask "a knee-friendly workout to start with" --retriever rerank
```

`compare` is your Build/Evaluate deliverable; the retriever it crowns is what the coach should ship.
