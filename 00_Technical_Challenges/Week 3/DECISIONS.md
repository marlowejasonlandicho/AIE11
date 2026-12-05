# Decisions

One row, one decision. Week 1 was retrieval; Week 2 was the agent and its boundary;
this week is the **harness** - the engineering around the loop that lets it run a long,
multi-step job without drowning in its own context. By Week 5 this file explains the
decisions you made across the whole bootcamp.

## Harness, week 3

**What I changed**

> I use a durable PostgreSQL store to persist user preferences. This enables the harness to recall those settings from PostgresStore on every run and can survive application restarts.

**Why**

> It fixed 2 things: 1 - The User's preferences survives restarts of the app. 2 - I can tell the harness to add as many preferences that I want and it will recall it every run.

**What would change my mind**

> The lack of infrastructure to support a persistent storage.

---

## Spawn vs. route: why a deep agent? (answer this one too)

**The call:** Session 6 showed two routes to the same idea - a **deep agent** that
_spawns_ subagents (the library manages their context), and a LangGraph **team** with a
**supervisor** that _routes_ to specialists (you wire every edge). You built the spawn
version.

> In two or three lines: for this 30-day coach, what did spawning buy you over an
> explicit routed team, and where - if anywhere - would the routed version have been the
> better call? (If you built the supervisor version as your augmentation, answer it the
> other way round.)

> Spawning subagents allows me to dynamically adapt logic at runtime, while routing to specialists guarantees predictable execution.
> Spawning subagents on the fly allows scalability (at a cost though) to unpredictable task.
> Routing to specialist is the better call when workflows follow known, repeatable paths where you want deterministic behavior and controlled token budgets.
