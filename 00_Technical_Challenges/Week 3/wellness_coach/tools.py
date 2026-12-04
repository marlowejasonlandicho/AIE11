import os

from langchain_core.tools import BaseTool, tool

def build_web_search_tool() -> BaseTool | None:
    """
    Returns a Tavily search tool when `TAVILY_API_KEY` is set, else `None` 
    """
    if not os.environ.get("TAVILY_API_KEY"):
        return None
    from langchain_tavily import TavilySearch

    return TavilySearch(max_results=3)