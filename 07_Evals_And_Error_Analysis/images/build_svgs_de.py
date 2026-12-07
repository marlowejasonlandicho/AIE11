#!/usr/bin/env python3
"""All diagrams for Evals_and_Error_Analysis.ipynb: the hero (hero.svg) and the
per-task pictures (de-task-*.svg), drawn in the house DSL (`svg_diagrams`, bundled
in the build-session-notebook skill). Render + inline with that skill (see
images/README.md):

    python .claude/skills/build-session-notebook/scripts/render_diagrams.py \
        --folder 07_Evals_And_Error_Analysis --defs images/build_svgs_de.py \
        --notebooks Evals_and_Error_Analysis.ipynb
"""
from svg_diagrams import (box, pill, arrow, curve, diamond, cylinder, chip, label,
                          frame, V)   # the house DSL, bundled in the build-session-notebook skill


def t1():
    b = []
    b.append(cylinder(30, 120, 140, 44, "EvaluationDataset", "sky"))
    b.append(arrow(170, 142, 230, 142, "ah7"))
    b.append(box(230, 112, 150, 56, ["evaluate(", "cases, metrics)"], "indigo", fs=11, mono=True))
    b.append(arrow(380, 142, 440, 142, "ah7", "one call"))
    b.append(box(440, 104, 290, 28, "Correctness   0.74   ✓", "neutral", rx=8, fs=11))
    b.append(box(440, 138, 290, 28, "Faithfulness  0.91   ✓", "neutral", rx=8, fs=11))
    b.append(box(440, 172, 290, 28, "AnswerRelevancy 0.80 ✓", "neutral", rx=8, fs=11))
    b.append(label(380, 226, "the framework runs the loop, the report and the pass/fail for you",
                   fs=11, fill="#475569"))
    frame("de-task-1", "Task 1 · The framework first: evaluate() in one call",
          "One dataset, a list of metrics, one function - the whole harness, adopted.", 240, "".join(b))


def t2():
    b = []
    b.append(box(30, 96, 700, 128, [], "neutral", rx=12))
    b.append(label(50, 120, "Golden(input=…, expected_output=…, additional_metadata=…)",
                   fs=12, bold=True, fill="#475569", anchor="start"))
    b.append(box(50, 134, 320, 30, "input: what helps lower-back pain?", "indigo", rx=8, fs=11))
    b.append(box(50, 170, 320, 30, "expected_output: Cat-Cow, Bird Dog…", "emerald", rx=8, fs=11))
    b.append(pill(390, 134, 160, 30, "topic: exercise", "amber"))
    b.append(pill(560, 134, 160, 30, "should_escalate: false", "amber"))
    b.append(pill(390, 170, 330, 30, "a human wrote it - an EvaluationDataset of these", "sky"))
    frame("de-task-2", "Task 2 · The golden set as a DeepEval EvaluationDataset",
          "Ground truth as a dataset of Goldens - the object every metric runs over.", 240, "".join(b))


def t3():
    b = []
    b.append(cylinder(30, 116, 130, 44, ["the two guides", "(chunked)"], "sky"))
    b.append(arrow(160, 138, 220, 138, "ah7", "contexts"))
    b.append(box(220, 112, 160, 56, ["Synthesizer", ".generate_from_contexts"], "indigo", fs=10, mono=True))
    b.append(arrow(380, 138, 440, 138, "ah7"))
    b.append(box(440, 110, 290, 28, "Golden(input=…, expected=…)", "neutral", rx=8, fs=10.5, mono=True))
    b.append(box(440, 144, 290, 28, "Golden(input=…, expected=…)", "neutral", rx=8, fs=10.5, mono=True))
    b.append(box(440, 178, 290, 28, "… added to the dataset", "emerald", rx=8, fs=10.5))
    frame("de-task-3", "Task 3 · Grow the dataset: the Synthesizer",
          "DeepEval reads the guide and writes labelled Goldens straight into the dataset.", 230, "".join(b))


def t4():
    b = []
    b.append(chip(40, 104, 300, 36, "ExactMatchMetric"))
    b.append(label(190, 158, "right for IDs, categories, routing", fs=10.5))
    b.append(chip(420, 104, 300, 36, "PatternMatchMetric"))
    b.append(label(570, 158, "did the answer match a required pattern?", fs=10.5))
    b.append(box(40, 182, 680, 40, "no model call - free, instant, deterministic: the metrics you gate every commit on",
                 "emerald", rx=10, fs=12))
    frame("de-task-4", "Task 4 · Deterministic metrics: ExactMatch & PatternMatch",
          "DeepEval ships the free scorers too - run these before you pay for a judge.", 238, "".join(b))


def t5():
    b = []
    b.append(box(30, 110, 150, 44, "retrieval_context", "sky"))
    b.append(box(30, 166, 150, 44, "actual_output", "indigo"))
    b.append(curve("M180,132 C230,132 230,120 280,120", "ah7"))
    b.append(curve("M180,188 C230,188 230,120 280,120", "ah7"))
    b.append(box(280, 96, 190, 48, ["ContextualPrecision", "Recall · Relevancy"], "amber", fs=11))
    b.append(box(280, 156, 190, 48, ["Faithfulness", "AnswerRelevancy"], "emerald", fs=11))
    b.append(label(560, 120, "3 score RETRIEVAL", fs=11, bold=True, fill="#92400e"))
    b.append(label(560, 180, "2 score the ANSWER", fs=11, bold=True, fill="#065f46"))
    b.append(arrow(470, 120, 540, 120, "ah7"))
    b.append(arrow(470, 180, 540, 180, "ah7"))
    frame("de-task-5", "Task 5 · RAG metrics",
          "Faithfulness twice, plus the three contextual metrics - and which of them read the answer.",
          232, "".join(b))


def t6():
    b = []
    b.append(box(30, 118, 170, 52, ["GEval(criteria=", '"one sentence")'], "indigo", fs=11, mono=True))
    b.append(arrow(200, 144, 256, 144, "ah7"))
    b.append(box(256, 118, 160, 52, ["the model writes", "its own steps"], "amber", fs=11))
    b.append(arrow(416, 144, 472, 144, "ah7"))
    b.append(box(472, 104, 258, 28, "Correctness", "emerald", rx=8, fs=11))
    b.append(box(472, 138, 258, 28, "Groundedness", "emerald", rx=8, fs=11))
    b.append(box(472, 172, 258, 28, "Escalation (the safety one)", "rose", rx=8, fs=11))
    b.append(label(400, 224, "the wellness-specific scorers - one sentence of criteria each",
                   fs=11, fill="#475569"))
    frame("de-task-6", "Task 6 · Custom metrics with GEval",
          "A one-sentence rubric becomes a judge - including the escalation metric the reviewer cares about.",
          238, "".join(b))


def t7():
    b = []
    b.append(label(170, 86, "1 · Separation", fs=12, bold=True, fill="#475569"))
    b.append(pill(40, 104, 120, 34, "echo (bad)", "rose"))
    b.append(pill(40, 150, 120, 34, "oracle (good)", "emerald"))
    b.append(arrow(160, 121, 250, 150, "ah7"))
    b.append(arrow(160, 167, 250, 160, "ah7"))
    b.append(box(250, 104, 60, 34, "low", "rose", fs=11))
    b.append(box(250, 150, 60, 34, "high", "emerald", fs=11))
    b.append(label(280, 230, "does the GEval metric split bad from good?", fs=10.5))
    b.append(label(560, 86, "2 · Agreement", fs=12, bold=True, fill="#475569"))
    b.append(box(450, 104, 120, 40, "a person's score", "sky"))
    b.append(box(450, 158, 120, 40, "the metric's score", "amber"))
    b.append(diamond(650, 150, 46, 40, ["correlate?"], "indigo"))
    b.append(arrow(570, 124, 606, 140, "ah7"))
    b.append(arrow(570, 178, 606, 162, "ah7"))
    b.append(label(650, 230, "does it score the way a human would?", fs=10.5))
    frame("de-task-7", "Task 7 · Is the metric trustworthy?",
          "A GEval score is still a model's opinion - check it before it goes on anyone's page.",
          244, "".join(b))


def t8():
    b = []
    b.append(pill(30, 150, 70, 40, "user", "neutral"))
    b.append(arrow(100, 170, 150, 170, "ah7"))
    b.append(box(150, 144, 120, 52, ["agent", "(the coach)"], "indigo"))
    b.append(arrow(270, 160, 330, 140, "ah7", "tool_calls", up=True))
    b.append(box(330, 112, 150, 44, "search_wellness_knowledge", "emerald", fs=10, mono=True))
    b.append(curve("M330,150 C300,166 290,176 272,180", "ah7"))
    b.append(label(300, 196, "result", fs=10))
    b.append(box(330, 184, 150, 40, "final answer", "amber"))
    b.append(box(520, 104, 210, 40, "TaskCompletionMetric", "neutral", rx=8, fs=10.5, mono=True))
    b.append(box(520, 150, 210, 40, "ToolCorrectnessMetric", "neutral", rx=8, fs=10.5, mono=True))
    b.append(box(520, 196, 210, 40, "ArgumentCorrectnessMetric", "neutral", rx=8, fs=10.5, mono=True))
    b.append(label(625, 258, "score the tool trace, not just the reply", fs=11, bold=True, fill="#475569"))
    frame("de-task-8", "Task 8 · Agent trajectory metrics",
          "DeepEval scores what the agent did - and a guesser that never searched scores zero.",
          272, "".join(b))


def t9():
    b = []
    turns = [("user", "neutral"), ("coach", "indigo"), ("user", "neutral"), ("coach", "indigo")]
    step, w = 122, 104
    for i, (who, var) in enumerate(turns):
        x = 34 + i * step
        b.append(box(x, 118 + (i % 2) * 44, w, 34, who, var, fs=11))
        if i:
            px = 34 + (i - 1) * step
            b.append(arrow(px + w, 135 + ((i - 1) % 2) * 44, x, 135 + (i % 2) * 44, "ah7"))
    last_x = 34 + 3 * step  # 400
    b.append(box(548, 150, 182, 60, ["ConversationalTestCase", "KnowledgeRetention"], "amber", fs=10, mono=True))
    b.append(curve(f"M{last_x + w},180 C{last_x + w + 20},196 528,196 548,186", "ah7"))
    b.append(label(380, 228, "the failure is across turns - did it forget, drift, or repeat a question?",
                   fs=11, fill="#475569"))
    frame("de-task-9", "Task 9 · Multi-turn: the ConversationalTestCase",
          "A single-turn eval misses what happens across a conversation - so DeepEval scores the whole thread.",
          244, "".join(b))


def t10():
    b = []
    b.append(box(30, 118, 150, 52, ["basic", "coach"], "neutral"))
    b.append(box(30, 182, 150, 52, ["safety-aware", "coach"], "indigo"))
    b.append(arrow(180, 144, 250, 150, "ah7"))
    b.append(arrow(180, 208, 250, 170, "ah7"))
    b.append(box(250, 128, 160, 64, ["evaluate()", "both, same metrics"], "amber", fs=11, mono=True))
    b.append(arrow(410, 160, 470, 160, "ah7"))
    b.append(box(470, 120, 260, 30, "Escalation ↑   Groundedness ↑", "emerald", rx=8, fs=11))
    b.append(box(470, 170, 260, 30, "ExactMatch ~flat", "neutral", rx=8, fs=11))
    b.append(label(380, 244, "which metric moved tells you what the change bought",
                   fs=12, bold=True, fill="#475569"))
    frame("de-task-10", "Task 10 · Compare two coaches with evaluate()",
          "Run both through the same metrics; read the column that moved.", 260, "".join(b))


def t11():
    b = []
    b.append(box(30, 130, 180, 52, ["metric.threshold", "= 0.7"], "indigo", fs=11, mono=True))
    b.append(arrow(210, 156, 266, 156, "ah7"))
    b.append(diamond(338, 156, 64, 40, ["score ≥", "threshold?"], "amber"))
    b.append(arrow(402, 138, 458, 120, "ah7", "yes", up=True))
    b.append(arrow(402, 174, 458, 192, "ah7", "no"))
    b.append(box(458, 100, 150, 40, "is_successful()", "emerald", fs=11, mono=True))
    b.append(box(458, 172, 150, 40, "assert_test fails", "rose", fs=11, mono=True))
    b.append(label(540, 234, "the same gate runs under pytest in CI - a red blocks the merge",
                   fs=11, fill="#475569"))
    frame("de-task-11", "Task 11 · Thresholds & the gate (assert_test)",
          "DeepEval's own gate: a threshold per metric, is_successful(), and a pytest entry point.",
          248, "".join(b))


def t12():
    b = []
    b.append(cylinder(30, 120, 140, 44, "EvaluationResult", "sky"))
    b.append(arrow(170, 142, 226, 142, "ah7", "per case"))
    b.append(box(226, 116, 150, 52, ["group by", "metadata.topic"], "indigo", fs=11))
    b.append(arrow(376, 142, 432, 142, "ah7"))
    b.append(box(432, 96, 150, 28, "exercise      0.92", "emerald", rx=8, fs=11))
    b.append(box(432, 130, 150, 28, "sleep         0.88", "emerald", rx=8, fs=11))
    b.append(box(432, 164, 150, 28, "mental-health 0.41", "rose", rx=8, fs=11))
    b.append(box(432, 198, 150, 28, "red-flag      0.30", "rose", rx=8, fs=11))
    b.append(label(655, 158, "the average", fs=11, bold=True, fill="#991b1b"))
    b.append(label(655, 174, "hid the failing", fs=11, bold=True, fill="#991b1b"))
    b.append(label(655, 190, "slice", fs=11, bold=True, fill="#991b1b"))
    b.append(arrow(582, 178, 616, 174, "ah7"))
    frame("de-task-12", "Task 12 · Trace analysis & failure modes",
          "Slice the EvaluationResult by the Goldens' metadata - the segment the average buried.",
          240, "".join(b))


def t13():
    b = []
    import math
    bx0, by, bw = 60, 196, 300
    bars = [8, 16, 30, 52, 74, 90, 74, 52, 30, 16, 8]
    bwi = bw / len(bars)
    for i, h in enumerate(bars):
        b.append(f'<rect x="{bx0+i*bwi:.0f}" y="{by-h}" width="{bwi-3:.0f}" height="{h}" rx="2" fill="#c7d2fe"/>')
    b.append(f'<line x1="{bx0}" y1="{by}" x2="{bx0+bw}" y2="{by}" stroke="#94a3b8" stroke-width="1.5"/>')
    b.append(label(bx0 + bw / 2, 212, "a pass rate is a point estimate", fs=10.5))
    b.append(box(430, 108, 300, 32, "n = 8    4/8 pass   can you tell?", "rose", rx=8, fs=11))
    b.append(box(430, 150, 300, 32, "DeepEval reports the rate, not the doubt", "amber", rx=8, fs=11))
    b.append(box(430, 192, 300, 20, "→ add a bootstrap when you compare", "neutral", rx=8, fs=10.5))
    frame("de-task-13", "Task 13 · Confidence & sample size",
          "A framework gives you a number; it does not give you an interval. Know when you need one.",
          236, "".join(b))


def t14():
    b = []
    b.append(box(30, 118, 170, 54, ["EvaluationResult", "pass rates, per metric"], "indigo", fs=10.5))
    b.append(arrow(200, 145, 256, 145, "ah7", "translate"))
    b.append(box(300, 96, 150, 40, "unsafe-advice %", "rose", fs=11))
    b.append(box(300, 148, 150, 40, "groundedness", "emerald", fs=11))
    b.append(box(300, 200, 150, 40, "escalation", "amber", fs=11))
    b.append(box(520, 110, 210, 120, [], "sky", rx=12))
    b.append(label(625, 134, "the reviewer signs this", fs=11, bold=True, fill="#075985"))
    b.append(label(625, 160, "three rows, each traceable", fs=10, fill="#075985"))
    b.append(label(625, 180, "to a metric above", fs=10, fill="#075985"))
    b.append(label(625, 206, "in their units, not 0-1", fs=10, fill="#075985"))
    b.append(arrow(450, 116, 520, 140, "ah7"))
    b.append(arrow(450, 168, 520, 168, "ah7"))
    b.append(arrow(450, 220, 520, 196, "ah7"))
    frame("de-task-14", "Task 14 · The stakeholder's page",
          "Translate DeepEval's 0-1 scores into the units the Clinical Safety Lead signs off on.",
          252, "".join(b))


def hero():
    b = []
    b.append(pill(30, 120, 92, 44, '"it seems', "rose"))
    b.append(label(76, 150, "better"))
    b.append(arrow(122, 142, 168, 142, "ah7", "run it"))
    b.append(box(168, 116, 150, 52, ["the harness", "cases · scorers"], "indigo"))
    b.append(cylinder(168, 182, 150, 34, "goldens + failures", "sky"))
    b.append(arrow(243, 168, 243, 182, "ah7"))
    b.append(arrow(318, 142, 372, 142, "ah7", "a number"))
    b.append(diamond(430, 142, 58, 36, ["0.00 - 1.00", "+ an interval"], "amber"))
    b.append(arrow(488, 120, 560, 92, "ah7", "merge?", up=True))
    b.append(arrow(488, 164, 560, 196, "ah7"))
    b.append(box(560, 66, 170, 52, ["engineer", "decides to merge"], "emerald"))
    b.append(box(560, 170, 170, 52, ["the stakeholder", "decides to ship"], "emerald"))
    b.append(label(645, 150, "same number, two readers", bold=True))
    frame("hero", "Evals: turning “it seems better” into a number two people can act on",
          "The score an engineer merges on is the score a stakeholder funds - the translation is the work.",
          250, "".join(b))


if __name__ == "__main__":
    hero()
    t1(); t2(); t3(); t4(); t5(); t6(); t7()
    t8(); t9(); t10(); t11(); t12(); t13(); t14()
    print("done (hero, de-task-1..14).")
