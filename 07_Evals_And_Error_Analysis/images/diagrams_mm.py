#!/usr/bin/env python3
"""Diagram(s) for Evals_and_Error_Analysis_Mental_Model.ipynb.

Authored in the house DSL. Render + inline with the skill's pipeline:

    python .claude/skills/build-session-notebook/scripts/render_diagrams.py \
        --folder 07_Evals_And_Error_Analysis --defs images/diagrams_mm.py \
        --notebooks Evals_and_Error_Analysis_Mental_Model.ipynb

Each box carries the Box number of the matching section in the notebook, so the
picture is an index: see Box 5 on the board, scroll to Box 5 there.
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

    # ---- SCORERS container (1, 3, 4; captions 5, 6, 7) ----
    b.append(box(176, 80, 322, 176, [], "indigo", rx=12))
    b.append(label(192, 100, "SCORERS   ·   a metric is   (case) → [0, 1]",
                   fs=12, bold=True, fill="#3730a3", anchor="start"))
    b.append(chip(196, 116, 138, 34, "deterministic"))
    b.append(chip(352, 116, 130, 34, "LLM-judge (GEval)"))
    b.append(box(196, 162, 138, 32, "check the judge", "emerald", rx=9, fs=11))
    b.append(label(352, 172, "scored at three", fs=10, anchor="start"))
    b.append(label(352, 186, "scopes, two coaches", fs=10, anchor="start"))
    b.append(pill(196, 206, 90, 30, "3 scopes", "amber"))
    b.append(pill(294, 206, 96, 30, "multi-turn", "amber"))
    b.append(pill(398, 206, 86, 30, "RAG triad", "amber"))

    # ---- aggregate + gate (right) ----
    b.append(arrow(498, 150, 528, 134, "ah7"))
    b.append(box(528, 92, 208, 76, [], "amber", rx=12))
    b.append(label(544, 110, "AGGREGATE", fs=11.5, bold=True, fill="#92400e", anchor="start"))
    b.append(box(540, 120, 90, 34, "interval", "neutral", rx=8, fs=10.5))
    b.append(box(638, 120, 90, 34, "slice", "neutral", rx=8, fs=10.5))
    b.append(arrow(632, 168, 632, 186, "ah7"))
    b.append(box(528, 186, 208, 56, ["gate  +  committed baseline"], "rose", rx=12, fs=11.5))

    # ---- outputs + the loop (bottom) ----
    # pass: straight down from the gate to the stakeholder's page
    b.append(arrow(632, 242, 632, 266, "ah7"))
    b.append(label(648, 260, "pass", fs=10, anchor="start"))
    b.append(box(528, 266, 208, 50, "the stakeholder's page", "emerald", rx=12, fs=11.5))
    # fail: one diagonal to error analysis (sits under SCORERS), which loops back up
    b.append(curve("M528,216 C502,246 498,260 472,268", "ah7"))
    b.append(label(500, 252, "fail", fs=10, anchor="start"))
    b.append(box(180, 266, 292, 50, ["error analysis: read the worst trace -", "it becomes the next metric"],
                 "sky", rx=12, fs=10.5))
    b.append(curve("M180,291 C134,291 152,256 206,256", "ah7"))
    b.append(label(214, 334, "the loop  ·  a found failure becomes the next metric, fed back to the scorers",
                   fs=10.5, fill="#475569", anchor="start"))

    # ---- box-number badges (picture box -> notebook section) ----
    for x, y, n in [
        (196, 116, 1),   # deterministic
        (24, 162, 2),    # golden set
        (352, 116, 3),   # judge
        (196, 162, 4),   # check the judge
        (196, 206, 5),   # three scopes
        (294, 206, 6),   # multi-turn
        (398, 206, 7),   # RAG triad
        (540, 120, 8),   # interval
        (638, 120, 9),   # slice
        (528, 186, 10),  # gate + baseline
        (528, 266, 11),  # stakeholder / putting it together
    ]:
        b.append(badge(x, y, n))
    b.append(badge(180, 266, 9))   # error analysis is the same section as 'slice' (Box 9)

    frame("mm-harness",
          "The eval harness on one board — every numbered box is a section below",
          "Build it box by box: app + goldens → scorers (checked) → aggregate → gate → ship, with errors looping back.",
          346, "".join(b))


if __name__ == "__main__":
    harness()
    print("done (mm-harness).")
