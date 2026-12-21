"""LangChain tool factories for the research agent."""

from typing import Annotated, Any

from langchain_core.messages import ToolMessage
from langchain_core.tools import BaseTool, InjectedToolCallId, tool
from langgraph.prebuilt import InjectedState
from langgraph.types import Command

from app.clients import call_timeout, embed, library, tavily, embedding_model
from app.retrievers import Passage, build_bm25_retriever, build_dense_retriever, build_hybrid_retriever
from app.utility import add_passages, load_documents, load_user_query_data, finish_research, read_pages as read_book_pages, retrieve, show_passage

ToolState = Annotated[dict[str, Any], InjectedState]
ToolCallId = Annotated[str, InjectedToolCallId]


def _tool_command(
    content: str,
    tool_call_id: str,
    *,
    step: str | None = None,
    queries: list[str] | None = None,
    pool: dict[str, Passage] | None = None,
    state_updates: dict[str, Any] | None = None,
) -> Command:
    update: dict[str, Any] = {
        "messages": [ToolMessage(content=content, tool_call_id=tool_call_id)],
    }
    if step:
        update["steps"] = [step]
    if queries:
        update["queries"] = queries
    if pool is not None:
        update["pool"] = pool
    if state_updates:
        update.update(state_updates)
    return Command(update=update)


def make_search_books_tool() -> BaseTool:

    @tool(parse_docstring=True)
    def search_books(
        query: str,
        file: str | None = None,
        *,
        state: ToolState,
        tool_call_id: ToolCallId,
    ) -> Command:
        """Search the user's books for relevant passages.

        Args:
            query: What to look for, using terminology a book might use.
            file: Optional exact file name to search in one book only.
            state: Injected state for the current research request.
            tool_call_id: Injected ID of this tool call.

        Returns:
            A tool message with matching passages and updates to research state.
        """

        query = query.strip()
        file = file or None

        if not query:
            return _tool_command("Error: query is required.", tool_call_id)
        
        try:

            documents = load_documents(query, 6, state["user"], file)

            # for doc, score in documents:
            #     print(f"\nDoc Id:{str(doc.metadata["_id"])}, Score: {score}\nText: {doc.page_content}")
            
            scores = [score for _, score in documents]
            docs = [doc for doc, _, in documents] 

            dense_retrieve = build_dense_retriever(docs, embedding_model(state["deadline"], 30))
            bm25_retrieve = build_bm25_retriever(docs)
            hybrid_retrieve =  build_hybrid_retriever(dense_retrieve, bm25_retrieve)            
            # rerank_retrieve = build_rerank_retriever(hybrid_retrieve)

            # hits = bm25_retrieve(query, n=6)
            hits = hybrid_retrieve(query, n=6) 
            # hits = rerank_retrieve(query, n=6) 

            # filtered_hits = [hit for hit in hits if hit.score >= 0.7]
            # print(filtered_hits)
            
            
            for hit in hits:
                print(f"\n\nFINAL file: {hit.file} \nFINAL PAGE: {hit.page} \nFINAL Score: {hit.score} \nFINAL Doc Text:{hit.text}")

            pool = dict(state["pool"])
            
            ids = add_passages(pool, hits, "B")
            
            location = f" in {file}" if file else ""
            
            text = "\n\n".join(show_passage(pid, pool[pid]) for pid in ids) or f"No passages found{location}."

            return _tool_command(
                text,
                tool_call_id,
                step=f"Searched your books{location} for \u201c{query}\u201d: {len(ids)} passages",
                queries=[query],
                pool=pool,
            )
        except Exception as e:
            error_message = str(e)
            print(f"Error type: {type(e).__name__} in search_books")
            print(f"Message: {error_message}")
            return _tool_command(f"Error Message: {error_message}", tool_call_id)

    return search_books


def make_list_books_tool() -> BaseTool:

    @tool(parse_docstring=True)
    def list_books(*, state: ToolState, tool_call_id: ToolCallId) -> Command:
        """List the books in the user's library.

        Args:
            state: Injected state for the current research request.
            tool_call_id: Injected ID of this tool call.

        Returns:
            A tool message with the library listing and a progress update.
        """
        books = library(state["user"])
        text = "\n".join(f"- {book['file']} ({book['passages']} passages)" for book in books) or "The library is empty."
        return _tool_command(
            text,
            tool_call_id,
            step=f"Looked at your library: {len(books)} book{'s' if len(books) != 1 else ''}",
        )

    return list_books


def make_read_pages_tool() -> BaseTool:

    @tool(parse_docstring=True)
    def read_pages(
        file: str,
        from_page: int,
        to_page: int,
        *,
        state: ToolState,
        tool_call_id: ToolCallId,
    ) -> Command:
        """Read a short page range from one of the user's books.

        Args:
            file: Exact book file name to read.
            from_page: First PDF page number to read.
            to_page: Last PDF page number to read; at most three pages are returned.
            state: Injected state for the current research request.
            tool_call_id: Injected ID of this tool call.

        Returns:
            A tool message with the requested passages and a progress update.
        """
        last = min(to_page, from_page + 2)
        found = read_book_pages(state["user"], file, from_page, last)
        pool = dict(state["pool"])
        ids = add_passages(pool, found, "B")
        text = "\n\n".join(show_passage(pid, pool[pid], 900) for pid in ids)
        return _tool_command(
            text or f"No text found for {file}, pdf pages {from_page}-{last}.",
            tool_call_id,
            step=f"Read {file}, PDF pages {from_page}\u2013{last}",
            pool=pool,
        )

    return read_pages


def make_web_search_tool() -> BaseTool:

    @tool(parse_docstring=True)
    def web_search(query: str, *, state: ToolState, tool_call_id: ToolCallId) -> Command:
        """Search the web after a partly or unsupported fact-check and explicit user approval.

        Args:
            query: Search terms for the web query.
            state: Injected state for the current research request.
            tool_call_id: Injected ID of this tool call.

        Returns:
            A tool message with matching web results and updates to research state.
        """
        query = query.strip()
        if not query:
            return _tool_command("Error: query is required.", tool_call_id)
        verdict = state.get("verdict")
        if (
            not state["web_approved"]
            or not state["checked_now"]
            or not verdict
            or verdict["verdict"] not in ("partly", "unsupported")
            or state["web_search_used"]
        ):
            return _tool_command(
                "Web search is unavailable until the user approves after a partly or unsupported answer check.",
                tool_call_id,
            )
        results = tavily(query, call_timeout(state["deadline"], 10))
        web_passages = [
            Passage(
                id=result["id"],
                kind="web",
                file=result["title"],
                url=result["url"],
                page=None,
                label="",
                chapter="",
                text=result["content"] or result["snippet"],
                score=0.0,
            )
            for result in results
        ]
        pool = dict(state["pool"])
        ids = add_passages(pool, web_passages, "W")
        text = "\n\n".join(show_passage(pid, pool[pid]) for pid in ids) or "No web results."
        
        return _tool_command(
            text,
            tool_call_id,
            step=f"Searched the web for \u201c{query}\u201d: {len(ids)} results",
            queries=[query],
            pool=pool,
            state_updates={
                "sources": [*state["sources"], *web_passages],
                "web_search_used": True,
                "continue_research": False,
                "links": [
                    {key: result[key] for key in ("title", "url", "snippet")}
                    for result in results[:3]
                ],
            },
        )

    return web_search


def make_done_tool(max_evidence: int) -> BaseTool:

    @tool(parse_docstring=True)
    def done(
        question: str,
        evidence: list[str],
        *,
        state: ToolState,
        tool_call_id: ToolCallId,
    ) -> Command:
        """Finish research and select the passages the answer should use.

        Args:
            question: The user's latest message rewritten as a standalone question.
            evidence: Passage IDs in order of relevance, with no more than eight IDs.
            state: Injected state for the current research request.
            tool_call_id: Injected ID of this tool call.

        Returns:
            A tool message and updates marking research complete.
        """
        question, chosen = finish_research(
            {"question": question, "evidence": evidence},
            state,
            max_evidence,
        )
        sources = (
            [state["pool"][passage_id] for passage_id in chosen]
            if chosen is not None
            else list(state["pool"].values())[:6]
        )
        return _tool_command(
            f"Research complete. Selected {len(chosen or [])} evidence passages.",
            tool_call_id,
            step=(
                f"Finished researching: chose {len(chosen)} passage{'s' if len(chosen) != 1 else ''} as evidence"
                if chosen is not None
                else "Finished researching"
            ),
            state_updates={
                "continue_research": False,
                "sources": sources,
                "question": question,
            },
        )

    return done
