# AGENTS.md

## Project Overview

Full-stack repository for **booksearch** (`tldrbooksearch`) with a FastAPI backend (`app/`) managed via `uv` and a React 18 + Vite 5 frontend (`frontend/`) managed with `npm`. Both deploy together as separate Vercel Services (`frontend` and `backend`) configured in `vercel.json`.

## Dev Environment & Setup

### Backend (`app/`)

- Python version: `>=3.12,<3.14`.
- Use `uv` from the repository root for all dependency and environment management; do not use `pip`, `poetry`, or raw `python` directly.
- Install base + dev dependencies: `uv sync`
- Install offline evaluation dependencies (`deepeval`, `pandas`): `uv sync --group evals`
- Add runtime dependencies: `uv add <package>`
- Add local-only or eval dependencies: `uv add --group dev <package>` or `uv add --group evals <package>` (never put offline eval tools in `[project.dependencies]`).
- Start local backend server: `uv run uvicorn app.main:app --reload`

### Frontend (`frontend/`)

- Run all `npm` commands inside `frontend/` (do not create a root `package.json`).
- Install dependencies: `npm install` (or `npm ci` in CI)
- Start dev server: `npm run dev` (runs `vite`)

## Architecture & Boundaries

- **Vercel Multi-Service Routing (`vercel.json`)**:
  - `frontend` service (`root: "frontend/"`) serves the React/Vite SPA on all non-API routes (`/(.*)`). Ensure `services.frontend.framework` in `vercel.json` is set to `"vite"` (not `"nextjs"`).
  - `backend` service (`root: "./"`, `framework: "fastapi"`, `entrypoint: "app.main:app"`) serves `/api/(.*)`.
  - Keep all FastAPI endpoints mounted under the `/api/` prefix so they match `vercel.json` rewrites.
  - Do not rename or move `app/main.py` or the `app` FastAPI instance without updating both `pyproject.toml` (`[tool.vercel]`) and `vercel.json`.
- **Bundle Exclusions**: `vercel.json` excludes `{frontend/**,app/evals/**,app/scripts/**}` from the `backend` serverless bundle. Never import modules from `app/evals/` or `app/scripts/` inside deployed application code under `app/`.
- **API Contract**: FastAPI route handlers and Pydantic request/response models in `app/` define the API contract. There is no generated OpenAPI client—whenever you modify FastAPI endpoints, status codes, or request/response payloads, manually update the matching frontend fetch calls and component state/props in `frontend/` in the same change.
- **PDF.js Setup**: `pdfjs-dist` (`^4.10.38`) is bundled directly via Vite (no `copy-pdf-worker.mjs` pre-script). Preserve how Vite resolves the `pdfjs-dist` worker URL (e.g., `?url` or `new URL(..., import.meta.url)`) when updating PDF rendering code.
- **Data Stores & External Services**: Backend uses `psycopg` (Postgres), `qdrant-client` (vector search), `langgraph` / `openai` / `langchain-tavily`, and `pyjwt`. Keep database queries parameterized and per-request execution stateless.
- **Secrets**: Never commit `.env`, `.env.local`, or API keys (`OPENAI_API_KEY`, `TAVILY_API_KEY`, Qdrant/Postgres URLs, JWT secrets). Keep `.env.example` updated when adding required environment variables, and never expose server secrets in `VITE_*` client environment variables.
- **Scope & Dependencies**: Ask before adding new dependencies to `pyproject.toml` or `frontend/package.json`, or creating new top-level directories.

## Deployment (Vercel)

- **Dependency Separation**: Vercel installs `[project.dependencies]` from `pyproject.toml` / `uv.lock`. Keep `dev` (`uvicorn`) and `evals` (`deepeval`, `pandas`) strictly inside `[dependency-groups]`.
- **Function Timeout**: `backend` functions (`app/**/*.py`) are configured with `maxDuration: 300` in `vercel.json`. Keep long-running LangGraph / retrieval pipelines mindful of this limit.
- **Build Parity**: Always run `npm run build` in `frontend/` before finishing frontend or shared API changes to verify `vite build` succeeds cleanly.
- **Production Safety**: Never run `vercel --prod` or modify Vercel project settings via CLI unless explicitly requested.

## Code Style & Conventions

- **Python (`app/`)**: Target Python 3.12+ syntax with explicit type hints on all new functions and Pydantic models for request/response validation.
- **Frontend (`frontend/`)**: Plain JavaScript/JSX with ES modules (`"type": "module"`) and React 18 (note: TypeScript is not installed in `frontend/package.json`—do not introduce `.ts`/`.tsx` files unless asked). Keep API calls isolated in dedicated helper modules/hooks rather than directly inside UI components.

## Testing & Verification

Run checks for every directory you modify before completing a task:

### Backend (`app/`)

- Smoke-check imports and FastAPI app startup: `uv run python -c "from app.main import app; print(app.title)"`
- Run any tests (if added): `uv run pytest`
- Offline evals (`app/evals/`—only when touching retrieval/LangGraph logic and requested): `uv run --group evals <eval-command>`

### Frontend (`frontend/`)

- Production bundle check: `npm run build`
