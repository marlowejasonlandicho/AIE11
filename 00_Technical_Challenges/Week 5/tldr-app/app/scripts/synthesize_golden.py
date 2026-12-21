"""
    Synthesize golden set

    # Run from the repository root.
    uv run --group evals python -m app.scripts.synthesize_golden synthesize
"""

from __future__ import annotations

import argparse
import os
import sys
import json
from pathlib import Path
from typing import Any
from dotenv import load_dotenv

from deepeval import evaluate
from deepeval.dataset import EvaluationDataset
from deepeval.synthesizer import Synthesizer
from deepeval.synthesizer.config import ContextConstructionConfig


ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

def cmd_synthesize_golden(args) -> None:
    synthesizer = Synthesizer()

    try:
        context_config = ContextConstructionConfig(
            chunk_size=1024,
            chunk_overlap=128,
            max_contexts_per_document=3,  # Default is 3, or set to 25
            max_context_length=3,  # Chunks grouped per context
            )

        goldens = synthesizer.generate_goldens_from_docs(
            document_paths=["data/Marcus-Aurelius-Meditations.pdf"],
            include_expected_output=True,
            max_goldens_per_context=1,  # 25 contexts * 2 = up to 50 test cases
            context_construction_config=context_config,)

        synthesizer.save_as(file_type="json", directory="./data")
        dataset = EvaluationDataset(goldens=goldens)

    except Exception as e:
        error_message = str(e)
        print(f"Error type: {type(e).__name__} in cmd_synthesize_golden")
        print(f"Message: {error_message}")
        
def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_cmp = sub.add_parser("synthesize", help="golden synthesizer")
    p_cmp.add_argument("--k", type=int, default=5)
    p_cmp.set_defaults(func=cmd_synthesize_golden)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
