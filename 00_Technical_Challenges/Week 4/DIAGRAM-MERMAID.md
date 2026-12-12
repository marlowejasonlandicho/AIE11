```mermaid
---
title: TECHNICAL CHALLENGE WEEK 4 - Diagram
---

flowchart LR

    user([User Ask Question])
    eval([User Eval Command])
    app["APP<br>__main__.py"]
    evaluate["EVAL<br>evaluate.py"]
    eval_cases["eval_cases.jsonl"]
    corpus["Corpus files"]

    user -- " " --> app
    eval -- " " --> app
    app -- "<b>Pass Retriever <br>and<br> Ask Message</b>" --> agent
    app -- "<b>Pass Retriever</b>" -->  evaluate
    app --> retriever_select{"Select Retriever"}

    retriever_select -- "dense" --> dense
    retriever_select -- "bm25" --> bm25
    retriever_select -- "hybrid" --> hybrid
    retriever_select -- "rerank" --> rerank

    evaluate -- "Recall @ k<br>and<br>Contextual Relevancy" -->  app
    evaluate --> RETRIEVERS
    evaluate --> eval_cases

    evaluate -- "Paid Call" -->  judge_model

    wellness_search -- "Paid Call" --> coach_model
    dense -- "Paid Call" --> embed_model
    agent -- "Response <br>to<br> User" --> app
    dense --> corpus
    bm25 --> corpus

    subgraph AGENT_LOOP["<br><b>AGENT LOOP</b>"]
        direction TB
        agent["AGENT"]
        wellness_search[wellness_search]
        agent --- wellness_search
    end

    subgraph OPEN_AI["<br><b>OpenAI</b>"]
        direction TB
        coach_model[COACH MODEL]
        judge_model[JUDGE MODEL]
        embed_model[EMBED MODEL]
    end

    subgraph RETRIEVERS["<br><b>RETRIEVERS</b>"]
        direction TB
        dense["Baseline - Dense"]
        bm25["BM25"]
        hybrid["Hybrid"]
        rerank["Rerank with RRF"]
    end

    %% Styling to match the diagram
    classDef agentStyle fill:#fff1f2,stroke:#fb7185,stroke-width:2px,color:#9f1239,rx:10,ry:10;
    classDef retriever fill:#e0f7fa,stroke:#00acc1,stroke-width:2px,color:#004d40,rx:10,ry:10;
    classDef retrieverElement fill:#ffffff,stroke:#00acc1,stroke-width:2px,color:#004d40,rx:10,ry:10;
    classDef agentLoop fill:#e0f2fe,stroke:#0ea5e9,stroke-width:2.5px,color:#0f172a,rx:10,ry:10;
    classDef agentLoopElement fill:#ffffff,stroke:#0ea5e9,stroke-width:2.5px,color:#0f172a,rx:10,ry:10;
    classDef model fill:#f3e8ff,stroke:#9333ea,stroke-width:2px,color:#3b0764,rx:10,ry:10;
    classDef modelElement fill:#ffffff,stroke:#9333ea,stroke-width:1.5px,color:#3b0764,rx:6,ry:6;
    classDef datasource fill:#fef9c3,stroke:#eab308,stroke-width:2px,color:#854d0e;

    class agent agentStyle;
    class RETRIEVERS retriever;
    class AGENT_LOOP agentLoop;
    class OPEN_AI model;
    class wellness_search agentLoopElement;
    class coach_model,judge_model,embed_model modelElement;
    class dense,bm25,hybrid,rerank retrieverElement;
    class eval_cases,corpus datasource;

```
