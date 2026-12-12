# Decisions

## Which retriever, and why

**What I shipped**

> I still chose the default of rerank.

**The number behind it**

> Although the recall@k seems to be equal among the retrievers. I chose rerank as it has the highest contextual relevancy.

**What would change my mind**

> The condition under which I would switch - speed and budget

---

## The improvement (answer this one too)

I didn't changed much except for the addition of a middleware that escalates when there is an emergency case eg: chest pain, difficulty breathing, etc.
