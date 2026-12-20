"""Claim legacy books or upload the local test PDFs to one account.

Run from the repository root. Upload mode indexes PDFs from `data/` for the supplied account:

    uv run python -m app.scripts.claim_books --email you@example.com          # dry run: count only
    uv run python -m app.scripts.claim_books --email you@example.com --apply

To index the PDFs in `data/`, first inspect the plan, then explicitly apply it:

    uv run python -m app.scripts.claim_books --email you@example.com --upload-data
    uv run python -m app.scripts.claim_books --email you@example.com --upload-data --apply

Claimed passages keep their old IDs, so uploading the same book again later adds a second copy. If you
plan to re-upload anyway (for example, to get chapter names), delete the collection and re-upload instead.
"""
import argparse
import hashlib
import os
import uuid
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from qdrant_client.models import (
    FieldCondition,
    Filter,
    FilterSelector,
    IsEmptyCondition,
    MatchValue,
    PayloadField,
    PointStruct,
)

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

from app.clients import COLLECTION, qdrant

DATA_DIR = ROOT / "data"
CHUNK_SIZE = 1200
CHUNK_OVERLAP = 150
BATCH_SIZE = 40

UNOWNED = Filter(must=[IsEmptyCondition(is_empty=PayloadField(key="owner"))])


def read_pdf(path: Path) -> list[dict[str, Any]]:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    labels = reader.page_labels
    chunks = []
    for page_number, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        label = str(labels[page_number - 1] or "") if page_number <= len(labels) else ""
        for start in range(0, len(text), CHUNK_SIZE - CHUNK_OVERLAP):
            chunks.append(
                {
                    "page": page_number,
                    "label": label,
                    "chapter": "",
                    "text": text[start : start + CHUNK_SIZE],
                }
            )
    return chunks


def upload_pdf(path: Path, chunks: list[dict[str, Any]], email: str) -> int:
    from app.clients import embed

    upload_id = str(uuid.uuid4())
    stored = 0
    for start in range(0, len(chunks), BATCH_SIZE):
        batch = chunks[start : start + BATCH_SIZE]
        vectors = embed([chunk["text"] for chunk in batch])
        points = [
            PointStruct(
                id=str(
                    uuid.uuid5(
                        uuid.NAMESPACE_URL,
                        f"{email}|{path.name}|{chunk['page']}|{hashlib.sha256(chunk['text'].encode()).hexdigest()}",
                    )
                ),
                vector=vector,
                payload={
                    "owner": email,
                    "file": path.name,
                    "page": chunk["page"],
                    "label": chunk["label"][:20],
                    "chapter": chunk["chapter"],
                    "text": chunk["text"],
                    "upload_id": upload_id,
                },
            )
            for chunk, vector in zip(batch, vectors, strict=True)
        ]
        qdrant().upsert(COLLECTION, points=points)
        stored += len(points)

    book_filter = Filter(
        must=[
            FieldCondition(key="owner", match=MatchValue(value=email)),
            FieldCondition(key="file", match=MatchValue(value=path.name)),
        ],
        must_not=[FieldCondition(key="upload_id", match=MatchValue(value=upload_id))],
    )
    stale_count = qdrant().count(COLLECTION, count_filter=book_filter, exact=True).count
    if stale_count:
        qdrant().delete(
            COLLECTION,
            points_selector=FilterSelector(filter=book_filter),
            wait=True,
        )
    return stored


def upload_data(email: str, apply: bool) -> None:
    pdfs = sorted(DATA_DIR.glob("*.pdf"))
    if not pdfs:
        raise FileNotFoundError(f"No PDF files found in {DATA_DIR}")

    prepared = [(path, read_pdf(path)) for path in pdfs]
    if any(not chunks for _, chunks in prepared):
        empty_files = [path.name for path, chunks in prepared if not chunks]
        raise ValueError(f"No extractable text found in: {', '.join(empty_files)}")

    print(f"{'Uploading' if apply else 'Dry run'} for {email}:")
    for path, chunks in prepared:
        print(f"  {path.name}: {len(chunks)} passages")
    if not apply:
        print("No data written. Re-run with --upload-data --apply to index these PDFs.")
        return

    for path, chunks in prepared:
        stored = upload_pdf(path, chunks, email)
        print(f"  Indexed {stored} passages from {path.name}.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--email", required=True)
    ap.add_argument("--apply", action="store_true", help="write the change (default is a dry run)")
    ap.add_argument(
        "--upload-data",
        action="store_true",
        help="index every PDF in data/ for this account instead of claiming unowned passages",
    )
    args = ap.parse_args()
    email = args.email.strip().lower()
    if not email:
        ap.error("--email must not be empty")

    if args.upload_data:
        upload_data(email, args.apply)
        return

    n = qdrant().count(COLLECTION, count_filter=UNOWNED, exact=True).count
    if not args.apply:
        print(f"{n} passages have no owner. Re-run with --apply to give them to {email}.")
        return
    qdrant().set_payload(COLLECTION, payload={"owner": email}, points=UNOWNED, wait=True)
    print(f"Gave {n} passages to {email}.")


if __name__ == "__main__":
    main()
