#!/usr/bin/env python3
"""Per-task pictures for Evals_and_Error_Analysis_v1.ipynb (v1-task-*.svg).

v1 drops and reorders tasks, so it reuses the drawings in build_svgs_de.py and only
changes each picture's file name and the task number in its title. Render + inline:

    python .claude/skills/build-session-notebook/scripts/render_diagrams.py \
        --folder 07_Evals_And_Error_Analysis --defs images/build_svgs_de_v1.py \
        --notebooks Evals_and_Error_Analysis_v1.ipynb
"""
import build_svgs_de as de

# drawing in build_svgs_de -> (v1 file name, v1 title)
V1 = {
    "t1":  ("v1-task-1", "Task 1 · The framework first: evaluate() in one call"),
    "t4":  ("v1-task-2", "Task 2 · Deterministic baselines: ExactMatch & PatternMatch"),
    "t2":  ("v1-task-3", "Task 3 · The golden set as a DeepEval EvaluationDataset"),
    "t3":  ("v1-task-4", "Task 4 · Grow the dataset: the Synthesizer"),
    "t5":  ("v1-task-6", "Task 6 · RAG metrics"),
    "t8":  ("v1-task-7", "Task 7 · Agent trajectory metrics"),
    "t9":  ("v1-task-8", "Task 8 · Multi-turn: the ConversationalTestCase"),
    "t12": ("v1-task-9", "Task 9 · Error analysis: slice the scores, read the traces"),
}

_frame = de.frame

if __name__ == "__main__":
    for fn, (name, title) in V1.items():
        de.frame = lambda _n, _t, *rest, name=name, title=title: _frame(name, title, *rest)
        getattr(de, fn)()
    de.frame = _frame
    print("done (v1-task-1..9, no picture for Task 5).")
