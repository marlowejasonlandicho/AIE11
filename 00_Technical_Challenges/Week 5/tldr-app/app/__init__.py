"""TL;DR backend package. Run from the repo root:  uv run uvicorn app.main:app --reload"""
from pathlib import Path

from dotenv import load_dotenv

# Local dev: load the repo-root .env. On Vercel there is no .env file, and real env vars always win (override=False).
load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=False)
