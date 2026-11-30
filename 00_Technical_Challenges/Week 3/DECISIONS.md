# Decisions

One row, one decision. Week 1 was retrieval; Week 2 was the agent and its boundary;
this week is the **harness** - the engineering around the loop that lets it run a long,
multi-step job without drowning in its own context. By Week 5 this file explains the
decisions you made across the whole bootcamp.

## Harness, week 3

**What I changed**

> One sentence. Your Step 4 augmentation (durable store, a tool/web-call budget,
> a checkpointer for short-term memory, a real retriever, the `mda` CLI, …).

**Why**

> Which of your test interactions it fixed, and the before/after - not a mood, an
> observation. ("Before: on a restart the coach re-asked my allergy. After: it
> recalled it from SQLite.")

**What would change my mind**

> The condition under which you would undo it.

---

## Spawn vs. route: why a deep agent? (answer this one too)

**The call:** Session 6 showed two routes to the same idea - a **deep agent** that
*spawns* subagents (the library manages their context), and a LangGraph **team** with a
**supervisor** that *routes* to specialists (you wire every edge). You built the spawn
version.

> In two or three lines: for this 30-day coach, what did spawning buy you over an
> explicit routed team, and where - if anywhere - would the routed version have been the
> better call? (If you built the supervisor version as your augmentation, answer it the
> other way round.)
