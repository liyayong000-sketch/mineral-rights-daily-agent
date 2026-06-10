from typing import Any

import pytest

from mineral_rights_agent.agent.briefing import (
    BriefingRequest,
    generate_briefing,
    generate_briefing_with_llm,
)
from mineral_rights_agent.agent.llm import LLMSettings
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


class FakeLLMClient:
    settings = LLMSettings(api_key="test-key")

    async def generate_markdown(self, *, topic, facts, fallback_markdown):
        assert topic == "Pilbara lithium"
        assert facts["articles"]
        assert fallback_markdown.startswith("# 矿权日报")
        return "# LLM 中文矿权日报\n\n- 已由 LLM 层生成。"


@pytest.mark.asyncio
async def test_generate_briefing_contains_required_sections():
    markdown = await generate_briefing(
        FakeToolClient(),
        BriefingRequest(topic="Pilbara lithium", days=7),
    )

    assert "# 矿权日报：Pilbara lithium" in markdown
    assert "## 新闻信号" in markdown
    assert "## 资源量快照" in markdown
    assert "## 价格走势" in markdown
    assert "## 风险提示" in markdown
    assert "## 引用来源" in markdown


@pytest.mark.asyncio
async def test_generate_briefing_auto_mode_falls_back_without_llm_key(monkeypatch):
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    markdown = await generate_briefing_with_llm(
        FakeToolClient(),
        BriefingRequest(topic="Pilbara lithium", days=7),
        llm_mode="auto",
    )

    assert markdown.startswith("# 矿权日报")


@pytest.mark.asyncio
async def test_generate_briefing_uses_llm_when_client_is_configured():
    markdown = await generate_briefing_with_llm(
        FakeToolClient(),
        BriefingRequest(topic="Pilbara lithium", days=7),
        llm_mode="auto",
        llm_client=FakeLLMClient(),
    )

    assert markdown == "# LLM 中文矿权日报\n\n- 已由 LLM 层生成。"
