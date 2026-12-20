"""FastAPI entrypoint: auth routes, PDF ingest, and chat. Vercel serves `app` from this file."""
import hashlib
import json
import os
import queue
import re
import threading
import time
import uuid

import httpx
import openai
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.responses import Response

from langchain_core.documents import Document
from pydantic import BaseModel
from qdrant_client.models import FieldCondition, Filter, FilterSelector, MatchValue

from app import auth
from app.agent import GRAPH, answer_question
from app.auth import current_user
from app.clients import COLLECTION, library, qdrant, qdrant_vector_store, tavily

# Vercel kills the function at maxDuration (300s in vercel.json, the Hobby maximum). Each /api/chat request
# gets this many seconds: research stops early to keep time for the answer, and optional steps (revise,
# re-check, web links) are skipped when time runs short, so the request returns a slightly less polished
# answer instead of a timeout. Cold-start imports run before the clock starts, hence the margin.
TIME_BUDGET = float(os.getenv("TIME_BUDGET", "240"))
HEARTBEAT = 10  # seconds between keep-alive lines while a step is running

app = FastAPI()
app.include_router(auth.router)

# Only needed when the frontend is served from a different origin than this API (for example, two separate
# Vercel projects). With Vercel Services both share one domain and this stays off.
if os.getenv("CORS_ORIGINS"):
    app.add_middleware(
        CORSMiddleware, allow_origins=[o.strip() for o in os.environ["CORS_ORIGINS"].split(",") if o.strip()],
        allow_methods=["*"], allow_headers=["*"],
    )


class Chunk(BaseModel):
    page: int              # position in the PDF file (1 = first page); used for IDs and chapter lookup
    text: str
    chapter: str = ""      # from the PDF outline; empty when the book has no bookmarks
    label: str = ""        # page number as printed in the book ("xii", "47"); empty when unknown


class IngestBody(BaseModel):
    file: str
    chunks: list[Chunk]
    upload_id: str = ""    # same for every batch of one upload; lets /api/books/finalize drop stale passages


class FinalizeBody(BaseModel):
    file: str
    upload_id: str


@app.get("/api/books")
def books(user: str = Depends(current_user)):
    """The signed-in user's uploaded books, A-Z, with how many passages each has in the index."""
    return {"books": library(user)}


@app.post("/api/books/finalize")
def finalize(body: FinalizeBody, user: str = Depends(current_user)):
    """Called after every batch of an upload succeeded. Re-uploads overwrite passages with the same ID, so this
    only removes leftovers: passages of this book (for this user) that were not part of the latest upload."""

    if not body.upload_id.strip():
        raise HTTPException(400, "upload_id is required")
    
    stale = book_filter(user, body.file, exclude_upload_id=body.upload_id[:64])
    removed = qdrant().count(COLLECTION, count_filter=stale, exact=True).count
    if removed:
        qdrant().delete(COLLECTION, points_selector=FilterSelector(filter=stale))
    return {"removed": removed}


class DeleteBookBody(BaseModel):
    file: str


def book_filter(user, file, exclude_upload_id: str | None = None):
    flat_must = [
        FieldCondition(key="owner", match=MatchValue(value=user)),
        FieldCondition(key="file", match=MatchValue(value=file)),
    ]
    metadata_must = [
        FieldCondition(key="metadata.owner", match=MatchValue(value=user)),
        FieldCondition(key="metadata.file", match=MatchValue(value=file)),
    ]
    flat_must_not = []
    metadata_must_not = []
    if exclude_upload_id is not None:
        flat_must_not.append(FieldCondition(key="upload_id", match=MatchValue(value=exclude_upload_id)))
        metadata_must_not.append(
            FieldCondition(key="metadata.upload_id", match=MatchValue(value=exclude_upload_id))
        )
    return Filter(
        should=[
            Filter(must=flat_must, must_not=flat_must_not),
            Filter(must=metadata_must, must_not=metadata_must_not),
        ],
    )


@app.post("/api/books/delete")
def delete_book(body: DeleteBookBody, user: str = Depends(current_user)):
    """Deletes every passage (text + embedding) of one of the signed-in user's books from Qdrant.
    Only the caller's own copy is touched: the filter always includes the owner."""

    flt = book_filter(user, body.file)
    found = qdrant().count(COLLECTION, count_filter=flt, exact=True).count
    if not found:
        raise HTTPException(404, "Book not found in your library")
    qdrant().delete(COLLECTION, points_selector=FilterSelector(filter=flt), wait=True)
    left = qdrant().count(COLLECTION, count_filter=flt, exact=True).count
    if left:  # never report success while embeddings remain
        raise HTTPException(500, f"Deleted {found - left} of {found} passages; {left} remain. Try again.")
    return {"deleted": found}


@app.post("/api/ingest")
def ingest(body: IngestBody, user: str = Depends(current_user)):
    chunks = [c for c in body.chunks if c.text.strip()][:60]
    if not chunks:
        return {"stored": 0}
    point_ids = [
        str(
            uuid.uuid5(
                uuid.NAMESPACE_URL,
                f"{user}|{body.file}|{chunk.page}|{hashlib.sha256(chunk.text.encode()).hexdigest()}",
            )
        )
        for chunk in chunks
    ]
    metadata = [
        {
            "owner": user,
            "file": body.file,
            "page": chunk.page,
            "label": chunk.label.strip()[:20],
            "chapter": chunk.chapter.strip()[:200],
            "upload_id": body.upload_id[:64],
        }
        for chunk in chunks
    ]
    documents = [
        Document(id=point_id, page_content=chunk.text, metadata=chunk_metadata)
        for point_id, chunk, chunk_metadata in zip(point_ids, chunks, metadata, strict=True)
    ]
    qdrant_vector_store().add_documents(documents, ids=point_ids, wait=True)
    return {"stored": len(documents)}


class Msg(BaseModel):
    role: str
    content: str


class ChatBody(BaseModel):
    messages: list[Msg]


class WebSearchBody(BaseModel):
    query: str


@app.post("/api/web-search")
def web_search(body: WebSearchBody, user: str = Depends(current_user)):
    """Search Tavily on explicit UI request; this endpoint is separate from the research agent tools."""
    query = body.query.strip()
    if not query:
        raise HTTPException(400, "A search query is required")
    results = tavily(query, timeout=10)
    return {
        "query": query,
        "results": [
            {key: result[key] for key in ("title", "url", "snippet")}
            for result in results[:3]
        ],
    }


@app.post("/api/chat")
def chat(body: ChatBody, user: str = Depends(current_user)):
    """Streams newline-delimited JSON while the agent works:
        {"type": "step", "text": "..."}     one per step, as it happens
        {"type": "ping"}                     keep-alive while a step is running
        {"type": "result", "data": {...}}    the answer (same shape as before)
        {"type": "error", "detail": "..."}   instead of a result when the run fails
    Auth and input errors still return normal HTTP status codes, before the stream starts."""

    history = [
        {
            "role": message.role, 
            "content": re.sub(r"\s*\[\d+\]", "", message.content)[:4000]
        }   for message in body.messages[-10:] if message.role in ("user", "assistant")
    ]

    if not history or history[-1]["role"] != "user" or not history[-1]["content"].strip():
        raise HTTPException(400, "Ask a question first")

    events: queue.Queue = queue.Queue()
    deadline = time.monotonic() + TIME_BUDGET

    def work():
        try:
            out = answer_question(
                history,
                user,
                deadline=deadline,
                on_step=lambda t: events.put({"type": "step", "text": t}),
            )
            out.pop("contexts")
            events.put({"type": "result", "data": out})
        except (openai.APITimeoutError, httpx.TimeoutException):
            events.put({"type": "error", "detail": "That took too long. Try again, or ask a narrower question."})
        except Exception:
            events.put({"type": "error", "detail": "Something went wrong while answering. Please try again."})
        finally:
            events.put(None)

    threading.Thread(target=work, daemon=True).start()

    def stream():
        while True:
            try:
                event = events.get(timeout=HEARTBEAT)
            except queue.Empty:
                yield '{"type": "ping"}\n'
                continue
            if event is None:
                return
            yield json.dumps(event) + "\n"

    return StreamingResponse(stream(), media_type="application/x-ndjson",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

@app.get("/graph/image")
async def get_graph_image():
  # Generate the PNG bytes using Mermaid
  png_bytes = GRAPH.get_graph().draw_mermaid_png()

  # Return the bytes with the image/png media type
  return Response(content=png_bytes, media_type="image/png")