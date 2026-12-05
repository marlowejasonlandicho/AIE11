"""Pillar ④ - Memory: remember the user across conversations.  ✏️ YOURS TO WRITE.

This is the Session 5 store, now living inside the harness (Deep Agents, Task 8).
The checkpointer gives memory *within* one conversation; the **store** gives
memory *across* conversations - so when Sam starts a fresh chat tomorrow, the
coach still knows about the bad knee and the peanut allergy without being told
again. You expose that store to the agent as two tools it can call.

Two functions:

    build_store()                 -> a semantic InMemoryStore (embeddings on)
    make_memory_tools(store, user_id) -> [remember_preference, recall_preferences]

Reference: Session 5 ``aimakerspace/stores.py`` (``create_memory_store``) and the
Deep Agents notebook, Task 8 (``remember_fact`` / ``recall_facts``). Read them,
then write your own - pasting them in is not the assignment.
"""

from __future__ import annotations
import uuid
import os
from langchain_core.tools import tool

from langchain_openai import OpenAIEmbeddings
from langgraph.store.memory import InMemoryStore

from langchain.embeddings import init_embeddings
from langgraph.store.postgres import PostgresStore

from typing import Optional
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool
from langgraph.store.postgres import PostgresStore

EMBED_MODEL = "text-embedding-3-small"
EMBED_DIMS = 1536

_pool: Optional[ConnectionPool] = None
_store: Optional[PostgresStore] = None

def init_store(db_uri: str, index_config: dict | None = None) -> PostgresStore:
    """Call once at application startup to initialize the PostgresStore. Create the long-term memory PostgresStore, with semantic (embedding) search on.
    Returns:
        A ``PostgresStore`` configured with an ``index`` of ``{"embed": <an
        OpenAIEmbeddings over EMBED_MODEL>, "dims": EMBED_DIMS}``.
    """
    global _pool, _store

    # Configure index for semantic search (omit 'index' if you only need exact/filter lookups)
    index_config = {
        "dims": EMBED_DIMS,
        "embed": init_embeddings(model=f"openai:{EMBED_MODEL}"),
        "fields": ["preferences", "text"], 
    }

    if _store is None:
        _pool = ConnectionPool(
            conninfo=db_uri,
            max_size=20,
            kwargs={"autocommit": True, "row_factory": dict_row},
        )
        _store = PostgresStore(_pool, index=index_config)
        _store.setup()
        
    return _store

def close_store() -> None:
    """Call on application shutdown."""
    global _pool, _store
    if _pool is not None:
        _pool.close()
        _pool = None
        _store = None

def build_postgres_store() -> PostgresStore:
    """Retrieve the initialized PostgresStore.
    Returns:
        A ``PostgresStore`` configured with an ``index`` of ``{"embed": <an
        OpenAIEmbeddings over EMBED_MODEL>, "dims": EMBED_DIMS}``.
    """
    if _store is None:
        return init_store(os.environ["POSTGRES_URL"])
    
    return _store

def build_store() -> InMemoryStore:
    """Create the long-term memory store, with semantic (embedding) search on.

    The coach recalls preferences *by meaning* ("suggest a snack" should surface
    "allergic to peanuts"), which needs an embedding index, not exact-key lookup.

    Returns:
        An ``InMemoryStore`` configured with an ``index`` of ``{"embed": <an
        OpenAIEmbeddings over EMBED_MODEL>, "dims": EMBED_DIMS}``.

    Hint:
        One ``OpenAIEmbeddings(...)`` and one ``InMemoryStore(index={...})``.
        See ``create_memory_store`` in Session 5's ``aimakerspace/stores.py``.

    ⚠️  In-memory means it is forgotten when the process exits. That's fine for
        the core challenge (one run, many conversations); making it survive a
        restart - SqliteStore / PostgresStore - is the headline Step 4 swap.
    """
    embeddings = OpenAIEmbeddings(model=EMBED_MODEL)
    store = InMemoryStore(index={"embed": embeddings, "dims": EMBED_DIMS})
    
    return store


def make_memory_tools(store: InMemoryStore, user_id: str) -> list:
    """Build the two tools that let the coach write and read the store.

    Both tools must close over ``store`` and a per-user namespace (so one
    person's preferences never leak into another's - e.g. ``(user_id,
    "preferences")``).

    Args:
        store: the store from ``build_store``.
        user_id: whose memory this is - scopes the namespace.

    Returns:
        A list of exactly two ``@tool`` functions:

        - ``remember_preference(preference: str) -> str`` - save one durable fact
          about the user (a goal, constraint, injury, allergy, or preference)
          under this user's namespace, then confirm it.
        - ``recall_preferences(query: str) -> str`` - semantic-search this user's
          namespace and return what relates to the query (or a clear "nothing
          yet" string).

    Hint:
        ``store.put(namespace, key, {"text": ...})`` to save (a ``uuid`` makes a
        fine key); ``store.search(namespace, query=..., limit=...)`` to recall -
        each hit's ``.value["text"]`` is what you stored. This is Deep Agents
        Task 8's ``remember_fact`` / ``recall_facts``, scoped to ``user_id``.
    """
    user_preferences_ns = (user_id, "preferences")

    @tool
    def remember_preference(preference: str) -> str:
        """Save one durable fact about the user (a goal, preference, or constraint)."""        
        store.put(user_preferences_ns, str(uuid.uuid4()), {"text": preference})
        
        return f"Remembered: {preference}"

    @tool
    def recall_preferences(query: str) -> str:
        """Recall durable facts about the user that relate to the query, by meaning."""
        hits = store.search(user_preferences_ns, query=query, limit=5)
        return "\n".join(f"- {h.value['text']}" for h in hits) or "(nothing remembered yet)"

    return [remember_preference, recall_preferences]
