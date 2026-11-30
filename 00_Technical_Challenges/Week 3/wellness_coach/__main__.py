"""`python -m wellness_coach` - the terminal front door.  ✅ GIVEN.

Runs the Pocket Wellness Coach. One-shot::

    uv run python -m wellness_coach "Start my 30-day wellness challenge."

Interactive (several conversations against one memory store)::

    uv run python -m wellness_coach            # then type; /help lists commands

This file is plumbing - it loads your keys, builds the agent from the four
pillars you implement, runs a turn, and prints a short trace (which tools the
coach called, which files it wrote). It does not implement any pillar itself;
when a stub is still unwritten, it tells you which file to open.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from .agent import build_wellness_agent

WORKSPACE = Path("workspace")


def _trace(result: dict) -> str:
    """One-line-per-thing trace: tool calls this turn + files on disk now."""
    tools_called: list[str] = []
    for msg in result.get("messages", []):
        for call in getattr(msg, "tool_calls", None) or []:
            name = call.get("name") if isinstance(call, dict) else getattr(call, "name", None)
            if name:
                tools_called.append(name)
    files = sorted(str(p.relative_to(WORKSPACE)) for p in WORKSPACE.rglob("*") if p.is_file()) \
        if WORKSPACE.exists() else []
    lines = []
    if tools_called:
        lines.append("  tools:     " + ", ".join(tools_called))
    if files:
        lines.append("  workspace: " + ", ".join(files))
    return "\n".join(lines)


def _reply(result: dict) -> str:
    msgs = result.get("messages", [])
    return msgs[-1].content if msgs else "(no response)"


def run_turn(agent, messages: list[dict]) -> dict:
    """Invoke the agent on the running message list and return the full result."""
    return agent.invoke({"messages": messages})


def interactive(agent) -> None:
    print("Pocket Wellness Coach - interactive. /help for commands, /quit to exit.\n")
    messages: list[dict] = []
    while True:
        try:
            text = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if not text:
            continue
        if text in ("/quit", "/exit"):
            return
        if text == "/help":
            print("  /new    start a fresh conversation (memory store is kept)\n"
                  "  /files  list the agent's workspace\n"
                  "  /quit   exit")
            continue
        if text == "/new":
            messages = []
            print("(new conversation - the coach should still recall you from the store)\n")
            continue
        if text == "/files":
            files = sorted(WORKSPACE.rglob("*")) if WORKSPACE.exists() else []
            print("\n".join(f"  {p}" for p in files if p.is_file()) or "  (empty)")
            continue

        messages.append({"role": "user", "content": text})
        result = run_turn(agent, messages)
        messages = list(result.get("messages", messages))  # carry full history forward
        print(f"\ncoach> {_reply(result)}\n")
        trace = _trace(result)
        if trace:
            print(trace + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(prog="wellness_coach", description="Pocket Wellness Coach")
    parser.add_argument("message", nargs="?", help="one-shot message; omit for interactive mode")
    parser.add_argument("--user", default="sam", help="whose long-term memory to use (default: sam)")
    args = parser.parse_args()

    load_dotenv()
    if not os.environ.get("OPENAI_API_KEY"):
        sys.exit("No OPENAI_API_KEY found. Copy .env.example to .env in THIS folder and add your key.")

    try:
        agent = build_wellness_agent(user_id=args.user)
    except NotImplementedError as e:
        sys.exit(f"\nA pillar is still unimplemented:\n  {e}\n\nFill in the stubs, then run again. See the README.")

    if args.message:
        result = run_turn(agent, [{"role": "user", "content": args.message}])
        print(_reply(result))
        trace = _trace(result)
        if trace:
            print("\n" + trace)
    else:
        interactive(agent)


if __name__ == "__main__":
    main()
