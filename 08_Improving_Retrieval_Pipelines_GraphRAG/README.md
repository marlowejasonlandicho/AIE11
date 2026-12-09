<p align="center" draggable="false"><img src="https://github.com/AI-Maker-Space/LLM-Dev-101/assets/37101144/d1343317-fa2f-41e1-8af1-1dbb18399719"
     width="200px"
     height="auto"/>
</p>

## <h1 align="center" id="heading">Session 8: Improving Retrieval Pipelines & GraphRAG</h1>

### [Quicklinks](https://github.com/AI-Maker-Space/AIE11/tree/main/00_AIE_Quicklinks)

| 📰 Session | ⏺️ Recording | 🖼️ Slides | 📝 Technical Challenge | 📁 Feedback |
|:-----------------|:------------|:----------|:----------------------|:------------|
|                  |               |            |                          |               |

### Outline:

In Session 7 you put a number on the Pocket Wellness Coach - and the number said the answers were only as good as what it **retrieved**. A tiny wellness guide never needed more than plain dense search to find the right paragraph; a real product's knowledge base does. This session stops treating retrieval as one tool. We build four retrievers over a real company corpus and let Session 7's evals pick the winner, then we meet two shapes of data a vector store serves poorly - a web of entities, and a relational database - and build the retrieval each one actually needs. One habit throughout: **match the retrieval to the shape of your data, and measure which one fits.** Same cloud models as Session 7 (`gpt-5.6-sol` + `text-embedding-3-small`), a cheaper `gpt-5-mini` judge, and a local cross-encoder for reranking.

🤜 BREAKOUT ROOM #1 - Retrieval over unstructured text (Tasks 1-5):
- **Task 1: Dense vector retrieval** - the baseline worth beating
- **Task 2: BM25 sparse lexical retrieval** - the exact-token case dense misses
- **Task 3: Hybrid retrieval** - dense + BM25 via Reciprocal Rank Fusion
- **Task 4: Retrieve-then-rerank** - a cross-encoder reads query and document together
- **Task 5: Measure it with Session 7's evals** - recall@k + DeepEval pick the winner

🤜 BREAKOUT ROOM #2 - Retrieval over structure (Tasks 6-9):
- **Task 6: The multi-hop question** - build a knowledge graph three ways
- **Task 7: GraphRAG vs a steelman baseline** - and measure when the graph earns its cost
- **Task 8: The semantic layer** - teach a database its own meaning (semantido)
- **Task 9: Serve the semantic layer over MCP** - a text-to-SQL agent that knows what the schema means

### Steps to Run:

1. Install `uv` - see the [Initial Setup guide](../00_Docs/Prerequisites/Initial_Setup/README.md).
2. Run `uv sync` (installs the retrieval, graph, eval and semantic-layer stack).
3. Copy `.env.example` to `.env` and add your OpenAI key (see [API Keys & `.env`](#api-keys--env)).
4. Open `Improving_Retrieval_Pipelines_GraphRAG.ipynb`, select `.venv` as your kernel, and run top to bottom.

> 💡 The Task 4 reranker (`BAAI/bge-reranker-v2-m3`) and the graph builds run locally; the reranker downloads once. The knowledge graphs and the GraphRAG evals are **cached in `data/`**, so Room 2 reloads instead of recomputing. The spaCy graph is cached too; if you rebuild it, run `python -m spacy download en_core_web_sm` first.

## API Keys & `.env`

This folder reads your OpenAI key from a **`.env` in this folder** - each project keeps its own, so keys stay scoped per project.

```bash
cp .env.example .env
# then edit .env and set OPENAI_API_KEY=sk-...
```

The notebook calls `load_dotenv()` and reads it automatically. `.env` is gitignored, so your key is never committed - only `.env.example` is tracked.

## What's in this folder

- `Improving_Retrieval_Pipelines_GraphRAG.ipynb` - the session notebook.
- `src/` - the GraphRAG support package (corpus, extractors, graph, pipelines, eval) the notebook imports in Room 2.
- `lib/` - the parent/child corpus loader for Room 1.
- `semantic/` - the annotated SQLAlchemy models and concept registry for the semantic layer, plus `semantic/mcp/` with Task 9 as runnable files (`mcp_server.py` / `mcp_client_demo.py`): a real MCP server and a client that drives it (see below).
- `data/` - the Acme corpus, the EU AI Act corpus, the reviewed eval cases, and the cached graphs/evals.

## Working with the MCP server (Task 9)

Task 9 exposes the semantic layer to a text-to-SQL agent over **MCP** (the [Model Context Protocol](https://modelcontextprotocol.io)). The server offers two tools:

- **`get_schema_context()`** - hands back the semantic layer: what every table and column *means*, plus the business rules (built from the annotated models in `semantic/`).
- **`run_sql(query)`** - runs a read-only query against the wellness-tracking SQLite DB.

The notebook then runs a **live A/B over a real MCP client-server session** to answer the only question that matters - *does the semantic layer actually make the agent more accurate, or is it marketing?* The same text-to-SQL model answers four questions twice: once seeing only the raw `CREATE TABLE` schema, once after calling `get_schema_context()` for the meaning. Each answer's SQL is executed and scored against a gold result set. The schema-blind agent reliably trips the documented traps (two questions on the `session_members` fan-out - any per-member number forces the bridge join, so it double-counts and even crowns the wrong top member - plus the BURN/INTAKE direction and a balance the dedicated table already stores); the semantic-layer agent, reading the business rules first, matches gold. It is a real, nondeterministic measurement, not a slogan - if a run shows the raw agent already correct, the layer earned nothing there.

Two runnable files back this and let you work with the server yourself:

```bash
# Terminal: launch the server (stdio), or let the client start it for you
uv run python semantic/mcp/mcp_server.py

# A minimal client that starts the server, lists its tools, and calls them -
# the same read-meaning-then-run-SQL loop the notebook's A/B exercises
uv run python semantic/mcp/mcp_client_demo.py
```

Expected output from the client:

```
tools on the server: ['get_schema_context', 'run_sql']
get_schema_context() -> 14970 chars of semantic layer
run_sql(list tables) -> [["activities"], ["activity_logs"], ... ]
```

**The one decisive move** is the order: the agent calls `get_schema_context()` *before* it writes SQL, so it groups through the bridge table without double-counting and never treats one session's energy as a daily balance - the two traps Task 8's linter flagged.

**Point your own MCP client at it.** Any MCP-capable app (Claude Desktop, an agent framework, your own `ClientSession`) connects over stdio with the command `python semantic/mcp/mcp_server.py`. Read `semantic/mcp/mcp_client_demo.py` for the client side; swap the `run_sql` step for an LLM that writes the query from `get_schema_context()`'s output.

> ⚠️ **Version note:** Task 9 uses the `FastMCP` API, which lives in **mcp 1.x**. `mcp` 2.x renamed it to `MCPServer`, so `from mcp.server.fastmcp import FastMCP` fails there. `pyproject.toml` pins `mcp>=1.2,<2`; run `uv sync` and you get a working version. Running the server creates `data/wellness_tracking.db` (gitignored) from the annotated models.

# Build 🏗️

Run the notebook! Build dense, BM25, hybrid and rerank; measure them with Session 7's evals; build a GraphRAG pipeline and measure it against a strong baseline; then author a semantic layer and serve it to a SQL-writing agent over MCP.

# Ship 🚢 & Share 🚀 - Technical Challenge

The Week 4 Technical Challenge points this at **your own** data and builds its product from both this notebook (the retrieval) and Session 7 (the evals):

- **🚢 Ship:** pick the retriever your eval set rewards, and decide whether your questions are really graph questions or text-to-SQL questions.
- **🚀 Share:** post the recall/quality number that justified your choice, and one question at your company that is really a multi-hop or a SQL question, tagging **@AIMakerspace**.

Full deliverables are in the Week 4 Technical Challenge README.
