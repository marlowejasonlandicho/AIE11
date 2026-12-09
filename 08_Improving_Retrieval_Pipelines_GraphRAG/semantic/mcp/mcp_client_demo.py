"""A minimal MCP client for the Task 9 server - the loop the notebook narrates.

Run it (it launches mcp_server.py for you over stdio):

    uv run python semantic/mcp/mcp_client_demo.py

It does exactly what a text-to-SQL agent would: read the schema's MEANING
first, then write and run SQL. That order is the whole point of Task 9.
"""

import sys
import asyncio
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parent


async def main() -> None:
    # Launch the server in the same interpreter that runs this client.
    params = StdioServerParameters(
        command=sys.executable,
        args=[str(ROOT / "mcp_server.py")],
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools = await session.list_tools()
            print("tools on the server:", [t.name for t in tools.tools])

            # 1. read the meaning FIRST
            ctx = await session.call_tool("get_schema_context", {})
            schema = ctx.content[0].text
            print(f"get_schema_context() -> {len(schema)} chars of semantic layer")

            # 2. then query (here: list the tables the semantic layer describes)
            rows = await session.call_tool(
                "run_sql",
                {"query": "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"},
            )
            print("run_sql(list tables) ->", rows.content[0].text)


if __name__ == "__main__":
    asyncio.run(main())
