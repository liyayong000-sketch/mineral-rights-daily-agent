from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Literal

import httpx
from dotenv import find_dotenv, load_dotenv

LLMMode = Literal["auto", "off", "required"]


@dataclass(frozen=True)
class LLMSettings:
    api_key: str | None = None
    base_url: str = "https://api.openai.com/v1"
    model: str = "gpt-4o-mini"
    timeout_seconds: float = 45.0

    @classmethod
    def from_env(cls) -> LLMSettings:
        dotenv_path = find_dotenv(usecwd=True)
        if dotenv_path:
            load_dotenv(dotenv_path)
        return cls(
            api_key=os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY"),
            base_url=os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/"),
            model=os.getenv("LLM_MODEL", "gpt-4o-mini"),
            timeout_seconds=float(os.getenv("LLM_TIMEOUT_SECONDS", "45")),
        )

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)


class LLMClient:
    def __init__(self, settings: LLMSettings | None = None) -> None:
        self.settings = settings or LLMSettings.from_env()

    async def generate_markdown(
        self,
        *,
        topic: str,
        facts: dict[str, Any],
        fallback_markdown: str,
    ) -> str:
        if not self.settings.api_key:
            raise RuntimeError("LLM_API_KEY or OPENAI_API_KEY is required for LLM generation.")

        payload = {
            "model": self.settings.model,
            "temperature": 0.2,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "你是矿业投研日报 Agent。只基于用户提供的结构化事实写中文 Markdown，"
                        "不得编造事实、价格、日期或链接。必须保留引用链接。"
                        "只输出 Markdown 正文，第一行必须是一级标题，不要寒暄、解释或添加前言。"
                    ),
                },
                {
                    "role": "user",
                    "content": _build_prompt(
                        topic=topic,
                        facts=facts,
                        fallback_markdown=fallback_markdown,
                    ),
                },
            ],
        }

        async with httpx.AsyncClient(timeout=self.settings.timeout_seconds) as client:
            response = await client.post(
                f"{self.settings.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.settings.api_key}"},
                json=payload,
            )
            response.raise_for_status()

        data = response.json()
        content = data["choices"][0]["message"]["content"].strip()
        return _normalize_markdown(content) if content else fallback_markdown


def _build_prompt(*, topic: str, facts: dict[str, Any], fallback_markdown: str) -> str:
    return (
        f"主题：{topic}\n\n"
        "结构化事实如下。请生成中文矿权日报，包含：执行摘要、新闻信号、资源量快照、"
        "价格走势、风险提示、引用来源。\n\n"
        f"事实：\n{facts}\n\n"
        "下面是规则模板生成的基线版本。你可以润色表达和调整重点，但不能删除引用、"
        "不能新增事实，不能改变数值。\n\n"
        f"{fallback_markdown}"
    )


def _normalize_markdown(content: str) -> str:
    marker = "# "
    if content.startswith(marker):
        return content

    index = content.find(f"\n{marker}")
    if index >= 0:
        return content[index + 1 :].strip()
    return content


async def maybe_generate_with_llm(
    *,
    mode: LLMMode,
    topic: str,
    facts: dict[str, Any],
    fallback_markdown: str,
    client: LLMClient | None = None,
) -> str:
    if mode == "off":
        return fallback_markdown

    llm = client or LLMClient()
    if not llm.settings.is_configured:
        if mode == "required":
            raise RuntimeError("LLM mode is required, but no API key is configured.")
        return fallback_markdown

    try:
        return await llm.generate_markdown(
            topic=topic,
            facts=facts,
            fallback_markdown=fallback_markdown,
        )
    except Exception:
        if mode == "required":
            raise
        return fallback_markdown
