from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass, field
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


@dataclass(frozen=True)
class ServerConfig:
    name: str
    module: str
    command: str = field(default_factory=lambda: sys.executable)
    env: dict[str, str] = field(default_factory=dict)

    @property
    def args(self) -> list[str]:
        return ["-m", self.module]


def default_servers() -> dict[str, ServerConfig]:
    base_env = {
        "PYTHONPATH": os.environ.get("PYTHONPATH", ""),
    }
    return {
        "news": ServerConfig(
            name="mining-news-mcp",
            module="mineral_rights_agent.servers.mining_news",
            env=base_env,
        ),
        "resources": ServerConfig(
            name="mineral-pdf-mcp",
            module="mineral_rights_agent.servers.mineral_pdf",
            env=base_env,
        ),
        "prices": ServerConfig(
            name="lme-price-mcp",
            module="mineral_rights_agent.servers.lme_price",
            env=base_env,
        ),
    }


class MCPToolClient:
    def __init__(self, servers: dict[str, ServerConfig] | None = None) -> None:
        self.servers = servers or default_servers()

    async def call_tool(self, server_key: str, tool_name: str, arguments: dict[str, Any]) -> Any:
        config = self.servers[server_key]
        params = StdioServerParameters(
            command=config.command,
            args=config.args,
            env={**os.environ, **config.env},
        )

        with open(os.devnull, "w", encoding="utf-8") as errlog:
            async with stdio_client(params, errlog=errlog) as (read_stream, write_stream):
                async with ClientSession(read_stream, write_stream) as session:
                    await session.initialize()
                    result = await session.call_tool(tool_name, arguments=arguments)
                    return decode_tool_result(result)


def decode_tool_result(result: Any) -> Any:
    structured = getattr(result, "structuredContent", None) or getattr(
        result, "structured_content", None
    )
    if structured is not None:
        if isinstance(structured, dict) and set(structured) == {"result"}:
            return structured["result"]
        return structured

    texts: list[str] = []
    for item in getattr(result, "content", []) or []:
        text = getattr(item, "text", None)
        if text is not None:
            texts.append(text)

    raw = "\n".join(texts).strip()
    if not raw:
        return None

    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        return raw

    if isinstance(parsed, dict) and set(parsed) == {"result"}:
        return parsed["result"]
    return parsed
