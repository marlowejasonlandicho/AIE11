"""Task 9 A/B, run as its own process so it gets a clean event loop.

In Jupyter, DeepEval calls `nest_asyncio.apply()` to run its judge. That patch
rewrites asyncio's loop class and task handling for the whole kernel, and anyio
(which the MCP stdio client is built on) can no longer find the running loop:
the A/B then dies with `NoEventLoopError` or a `current_task() is None` crash, no
matter what threading trick you try. Running the A/B in a fresh interpreter, where
nest_asyncio was never applied, sidesteps all of it.

The notebook invokes this as a subprocess: it sends the job as JSON on stdin and
reads the result rows back as JSON on stdout.

    echo '{"model": "...", "questions": [["q", "gold sql"], ...]}' \
        | uv run python semantic/mcp/ab_eval.py

Job keys: model (required), base_url, system_prompt, questions [[question, gold_sql], ...].
The OpenAI api_key comes from the environment (inherited from the parent, or .env).
"""

import sys
import os
import re
import json
import asyncio
from pathlib import Path

HERE = Path(__file__).resolve().parent          # .../semantic/mcp
ROOT = HERE.parent.parent                        # the 08_... session root
sys.path.insert(0, str(ROOT))                    # so `src` imports

from dotenv import load_dotenv
from openai import OpenAI
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from src.llm import chat_retry

load_dotenv(ROOT / ".env")
SERVER = str(HERE / "mcp_server.py")


def numeric_sig(rows):
    """Compare answers by the numbers they contain, so column labels and order do not matter."""
    vals = []
    for row in rows:
        for v in row:
            try:
                vals.append(round(float(v), 2))
            except (TypeError, ValueError):
                pass
    return sorted(vals)


def make_text_to_sql(client, model, system_prompt):
    """A minimal text-to-SQL agent: given a schema description, write one SQLite query."""
    def text_to_sql(question, schema_context):
        msg = [{"role": "system", "content": system_prompt},
               {"role": "user", "content": f"SCHEMA:\n{schema_context}\n\nQUESTION: {question}\nSQL:"}]
        out = chat_retry(client, model=model, temperature=1.0, messages=msg).choices[0].message.content
        m = re.search(r"```(?:sql)?\s*(.*?)```", out, re.S | re.I)
        return (m.group(1) if m else out).strip().rstrip(";")
    return text_to_sql


async def run_ab(job):
    client = OpenAI(base_url=job.get("base_url") or os.getenv("OPENAI_BASE_URL"),
                    api_key=os.getenv("OPENAI_API_KEY") or "EMPTY", timeout=120)
    text_to_sql = make_text_to_sql(client, job["model"], job["system_prompt"])
    params = StdioServerParameters(command=sys.executable, args=[SERVER], env={**os.environ})
    rows = []
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()     # a real MCP handshake to mcp_server.py

            async def result(sql):
                r = await session.call_tool("run_sql", {"query": " ".join(sql.split())})
                try:
                    return numeric_sig(json.loads(r.content[0].text))
                except Exception:
                    return None            # invalid SQL -> no result -> counts as wrong

            raw_ctx = (await session.call_tool("run_sql",
                       {"query": "SELECT sql FROM sqlite_master WHERE type='table'"})).content[0].text
            sem_ctx = (await session.call_tool("get_schema_context", {})).content[0].text
            for q, gold_sql in job["questions"]:
                gold = await result(gold_sql)
                raw = await result(text_to_sql(q, raw_ctx))   # schema-blind agent
                sem = await result(text_to_sql(q, sem_ctx))   # reads the meaning first
                rows.append({"question": q[:40], "gold": gold,
                             "raw schema": f"{raw} {'OK' if raw == gold else 'X'}",
                             "semantic layer": f"{sem} {'OK' if sem == gold else 'X'}"})
    return rows


if __name__ == "__main__":
    job = json.load(sys.stdin)
    print(json.dumps(asyncio.run(run_ab(job))))
