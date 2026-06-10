from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from mineral_rights_agent.domain import fetch_article as fetch_article_impl
from mineral_rights_agent.domain import search_news

mcp = FastMCP("mining-news-mcp")


@mcp.tool()
def search(query: str, days: int = 7, limit: int = 5) -> list[dict]:
    """Search recent mining news by commodity, company, project, or jurisdiction."""
    return search_news(query=query, days=days, limit=limit)


@mcp.tool()
def fetch_article(url: str) -> dict:
    """Fetch a normalized article record by URL."""
    return fetch_article_impl(url=url)


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
