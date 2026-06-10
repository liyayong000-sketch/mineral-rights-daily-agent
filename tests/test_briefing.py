from typing import Any

import pytest

from mineral_rights_agent.agent.briefing import BriefingRequest, generate_briefing
from mineral_rights_agent.domain import extract_resources, fetch_article, get_trend, search_news


class FakeToolClient:
    async def call_tool(self, server_key: str, tool_name: str, arguments: dict[str, Any]) -> Any:
        if server_key == "news" and tool_name == "search":
            return search_news(**arguments)
        if server_key == "news" and tool_name == "fetch_article":
            return fetch_article(**arguments)
        if server_key == "resources" and tool_name == "extract_resources":
            return extract_resources(**arguments)
        if server_key == "prices" and tool_name == "get_trend":
            return get_trend(**arguments)
        raise AssertionError(f"Unexpected tool call: {server_key}.{tool_name}")


@pytest.mark.asyncio
async def test_generate_briefing_contains_required_sections():
    markdown = await generate_briefing(
        FakeToolClient(),
        BriefingRequest(topic="Pilbara lithium", days=7),
    )

    assert "# Mineral Rights Daily: Pilbara lithium" in markdown
    assert "## News Signals" in markdown
    assert "## Resource Snapshot" in markdown
    assert "## Price Trend" in markdown
    assert "## Risk Notes" in markdown
    assert "## Citations" in markdown
