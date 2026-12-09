"""A tiny retry wrapper for chat calls.

The shared model server unloads idle models and reloads on demand, so an occasional
request errors with "Model unloaded" (or a transient timeout/5xx) before recovering.
A long warm run — building the LLM graph over every Article, then judging every
answer — would otherwise die on a single blip. We retry transient failures with a
short backoff and let real errors surface.
"""
from __future__ import annotations

import time

_TRANSIENT = ("model unloaded", "model not found", "timeout", "timed out", "connection",
              "502", "503", "overloaded", "unavailable", "temporarily")


def chat_retry(client, *, retries: int = 4, backoff: float = 4.0, **kwargs):
    last = None
    for i in range(retries):
        try:
            return client.chat.completions.create(**kwargs)
        except Exception as e:  # noqa: BLE001
            last = e
            if any(t in str(e).lower() for t in _TRANSIENT):
                time.sleep(backoff * (i + 1))
                continue
            raise
    raise last
