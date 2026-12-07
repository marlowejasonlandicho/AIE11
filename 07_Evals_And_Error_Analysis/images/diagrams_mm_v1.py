#!/usr/bin/env python3
"""Diagram(s) for Evals_and_Error_Analysis_v1_Mental_Model.ipynb.

The SHORT-PATH board: the same whiteboard as `diagrams_mm.py`, trimmed to the
boxes the v1 build notebook (`Evals_and_Error_Analysis_v1.ipynb`) actually
builds. The short path stops at a number and its slice; it does NOT add the
interval, the gate + committed baseline, or the stakeholder's page - those live
in the full notebook and its mental model, and this board leaves them off on
purpose so the picture matches the path.

Render + inline with the skill's pipeline:

    python .claude/skills/build-session-notebook/scripts/render_diagrams.py \
        --folder 07_Evals_And_Error_Analysis --defs images/diagrams_mm_v1.py \
        --notebooks Evals_and_Error_Analysis_v1_Mental_Model.ipynb

Each box carries the Box number of the matching section in the notebook, so the
picture is an index: see Box 4 on the board, scroll to Box 4 there.
"""
from svg_diagrams import box, pill, chip, arrow, curve, cylinder, label, frame, badge


def harness():
    b = []

    # ---- inputs (left) ----
    b.append(cylinder(24, 92, 120, 40, "wellness coach", "neutral"))
    b.append(label(84, 150, "the app under test", fs=9.5))
    b.append(box(24, 162, 120, 44, "golden set", "sky", rx=10, fs=11.5))
    b.append(arrow(144, 112, 176, 150, "ah7"))
    b.append(arrow(144, 184, 176, 158, "ah7"))

    # ---- SCORERS container (1, 2, 3; captions 4, 5, 6) ----
    b.append(box(176, 80, 322, 176, [], "indigo", rx=12))
    b.append(label(192, 100, "SCORERS   ·   a metric is   (case) → [0, 1]",
                   fs=12, bold=True, fill="#3730a3", anchor="start"))
    b.append(chip(196, 116, 138, 34, "deterministic"))
    b.append(chip(352, 116, 130, 34, "LLM-judge (GEval)"))
    b.append(label(196, 172, "scored at three", fs=10, anchor="start"))
    b.append(label(196, 186, "scopes, two coaches", fs=10, anchor="start"))
    b.append(pill(196, 206, 90, 30, "3 scopes", "amber"))
    b.append(pill(294, 206, 96, 30, "multi-turn", "amber"))
    b.append(pill(398, 206, 86, 30, "RAG triad", "amber"))

    # ---- aggregate (right) - means + per-slice only; NO interval, NO gate ----
    b.append(arrow(498, 150, 528, 130, "ah7"))
    b.append(box(528, 92, 208, 72, [], "amber", rx=12))
    b.append(label(544, 112, "AGGREGATE", fs=11.5, bold=True, fill="#92400e", anchor="start"))
    b.append(box(540, 122, 188, 32, "means  +  per-slice", "neutral", rx=8, fs=10.5))
    b.append(arrow(632, 164, 632, 186, "ah7"))
    b.append(box(528, 186, 208, 56, ["a number you can defend —", "point it at your own coach"],
                 "emerald", rx=12, fs=11))

    # ---- error analysis + the loop (bottom) ----
    b.append(curve("M560,242 C520,258 500,262 472,268", "ah7"))
    b.append(label(498, 256, "read the", fs=10, anchor="start"))
    b.append(label(498, 268, "worst slice", fs=10, anchor="start"))
    b.append(box(180, 266, 292, 50, ["error analysis: read the worst trace —", "it becomes the next metric"],
                 "sky", rx=12, fs=10.5))
    b.append(curve("M180,291 C134,291 152,256 206,256", "ah7"))
    b.append(label(214, 334, "the loop  ·  a found failure becomes the next metric, fed back to the scorers",
                   fs=10.5, fill="#475569", anchor="start"))

    # ---- box-number badges (picture box -> notebook section) ----
    for x, y, n in [
        (196, 116, 1),   # deterministic metric
        (24, 162, 2),    # golden set / the loop
        (352, 116, 3),   # judge
        (196, 206, 4),   # three scopes
        (294, 206, 5),   # multi-turn
        (398, 206, 6),   # RAG triad
        (180, 266, 7),   # error analysis: slice
    ]:
        b.append(badge(x, y, n))

    frame("mm-harness-v1",
          "The short-path eval harness on one board — every numbered box is a section below",
          "Build it box by box: app + goldens → scorers (deterministic + judge) → aggregate + slice, "
          "with errors looping back.",
          346, "".join(b))


if __name__ == "__main__":
    harness()
    print("done (mm-harness-v1).")
