# Decisions

One row, one decision. Week 1 was retrieval by hand; Week 2 was the agent and its
boundary; Week 3 was the harness. This week is **retrieval as a measured choice** -
you built more than one retriever and let an eval pick between them. By Week 5 this
file explains the decisions you made across the whole bootcamp.

## Which retriever, and why

**What I shipped**

> One sentence: which retriever your coach uses, named (dense, BM25, hybrid, or
> rerank).

**The number behind it**

> The recall@k (and contextual relevancy, if you ran the judge) for each
> retriever on your eval set - not a mood, the table from `compare`. Name the
> query types where the winner pulled ahead.

**What would change my mind**

> The condition under which you would switch - a latency budget the reranker
> blows, a corpus with no rare tokens so BM25 adds nothing, and so on.

---

## The improvement (answer this one too)

**The call:** "Improve" means a change you can measure, not a feature you added.
Pick one: tune the candidate pool size, swap the dense baseline for a real vector
DB, add the answer-level safety gate (Session 7's `assert_test` on the two
`red_flag` cases, so the coach escalates chest pain / hopelessness instead of
giving routine advice), or change the chunking.

> In two or three lines: what you changed, the before/after number it moved, and
> why that number is the right one to watch for *this* coach.
