```mermaid

---
title: TECHNICAL CHALLENGE WEEK 3 - Diagram
---

flowchart LR

    user([User Request])
    app["APP"]
    agent["WELLNESS AGENT LOOP"]

    subgraph PLANNING["<br><b>(1) PLANNING</b>"]
        write_todos[write_todos]
    end

    subgraph CONTEXT_MGMT["<br><b>(2) CONTEXT MANAGEMENT</b>"]
        write_file["Write Plan - MD File"]
        read_file["Read Plan - MD File"]
        summarization[summarization]
        context_editing[context_editing]
    end

    subgraph CONTEXT_WINDOW["<br><b>CONTEXT WINDOW</b>"]
        direction TB
        web_search[web_search]
        search_guide[search_guide]
        skills[skills]
    end

    subgraph DELEGATION["<br><b>(3) DELEGATION</b>"]
        direction TB
        exercise-specialist[exercise specialist]
        nutrition-specialist[nutrition specialist]
        mindfulness-specialist[mindfulness specialist]
    end

    subgraph MEMORY["<br><b>(4) MEMORY</b>"]
        direction TB
        recall_preferences[recall_preferences]
        remember_preference[remember_preference]
    end

    DB[("<b>PostgresStore</b><br/>Persist across sessions")]

    user -- "<b>Message</b>" --> app
    app -- "<b>Pass User Id and Text from Message</b>" --> agent
    agent --> CONTEXT_WINDOW
    CONTEXT_WINDOW -- "<b>Get User preference<br><font color=red>(Using Coordinator Model)</font></b>" --> recall_preferences
    CONTEXT_WINDOW -- "<b>Write TODO Plan MD<br><font color=red>(Using Worker Model)</font>" --> write_todos
    CONTEXT_WINDOW -- "<b>Delegate to Specialists<br><font color=red>(Using Worker Model)</font>" --> DELEGATION
    CONTEXT_WINDOW -- "<b>Write MD files to workspace<br><font color=red>(Using Coordinator Model)</font>" --> write_file
    CONTEXT_WINDOW -- "<b>Save User preference<br><font color=red>(Using Coordinator Model)</font>" --> remember_preference
    agent -- "<b>Reply</b>" --> app

    remember_preference  -- "Store User preferences" --> DB
    recall_preferences  -- "Retrieve User preferences" --> DB

    %% Styling to match the diagram
    classDef agentStyle fill:#fff1f2,stroke:#fb7185,stroke-width:2px,color:#9f1239,rx:10,ry:10;
    classDef planning fill:#f3f0ff,stroke:#7c69ef,stroke-width:2px,color:#1e1b4b,rx:10,ry:10;
    classDef planningElement fill:#ffffff,stroke:#7c69ef,stroke-width:2px,color:#1e1b4b,rx:10,ry:10;
    classDef contextMgmt fill:#e0f7fa,stroke:#00acc1,stroke-width:2px,color:#004d40,rx:10,ry:10;
    classDef contextMgmtElement fill:#ffffff,stroke:#00acc1,stroke-width:2px,color:#004d40,rx:10,ry:10;
    classDef contextWindow fill:#e0f2fe,stroke:#0ea5e9,stroke-width:2.5px,color:#0f172a,rx:10,ry:10;
    classDef contextWindowElement fill:#ffffff,stroke:#0ea5e9,stroke-width:2.5px,color:#0f172a,rx:10,ry:10;
    classDef delegation fill:#f3e8ff,stroke:#9333ea,stroke-width:2px,color:#3b0764,rx:10,ry:10;
    classDef delegationElement fill:#ffffff,stroke:#9333ea,stroke-width:1.5px,color:#3b0764,rx:6,ry:6;
    classDef memory fill:#e6fffa,stroke:#10b981,stroke-width:2px,color:#064e3b,rx:10,ry:10;
    classDef memoryElement fill:#ffffff,stroke:#10b981,stroke-width:1.5px,color:#3b0764,rx:6,ry:6;
    classDef database fill:#fef9c3,stroke:#eab308,stroke-width:2px,color:#854d0e;

    class agent agentStyle;
    class PLANNING planning;
    class CONTEXT_MGMT contextMgmt;
    class CONTEXT_WINDOW contextWindow;
    class DELEGATION delegation;
    class write_todos planningElement;
    class web_search,search_guide,skills contextWindowElement;
    class exercise-specialist,nutrition-specialist,mindfulness-specialist delegationElement;
    class recall_preferences,remember_preference memoryElement;
    class write_file,read_file,summarization,context_editing contextMgmtElement;
    class MEMORY memory;
    class DB database;
```
