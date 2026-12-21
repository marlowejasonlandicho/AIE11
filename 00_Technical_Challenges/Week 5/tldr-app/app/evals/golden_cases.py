"""Loader for the checked-in synthetic agent evaluation cases."""

import json
from pathlib import Path
from typing import Any


GOLDEN_SET_PATH = Path(__file__).resolve().parents[2] / "data" / "eval_golden_set.json"


def load_golden_cases() -> list[dict[str, Any]]:
    """Load cases with the fields required by both behavior harnesses."""

    cases = json.loads(GOLDEN_SET_PATH.read_text(encoding="utf-8"))
    if not isinstance(cases, list) or not cases:
        raise ValueError(f"Expected a non-empty JSON list in {GOLDEN_SET_PATH}")

    for index, case in enumerate(cases):
        if (
            not isinstance(case, dict)
            or not isinstance(case.get("input"), str)
            or not case["input"].strip()
            or not isinstance(case.get("expected_output"), str)
            or not case["expected_output"].strip()
            or not isinstance(case.get("context"), list)
            or not case["context"]
            or not all(isinstance(context, str) and context.strip() for context in case["context"])
            or not isinstance(case.get("source_file"), str)
            or not case["source_file"].strip()
        ):
            raise ValueError(
                f"Golden case at index {index} is missing valid input, expected_output, "
                "context, or source_file fields"
            )

    return cases
