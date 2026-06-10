# Mineral Rights Daily Agent

MCP-based interview project for building a "mineral rights daily" Agent. The system exposes three MCP servers and one client-side Agent orchestrator:

- `mining-news-mcp`: `search(query, days)` and `fetch_article(url)`
- `mineral-pdf-mcp`: `extract_resources(pdf_url, project)`
- `lme-price-mcp`: `get_price(commodity, date)` and `get_trend(commodity, days)`

The Agent accepts a prompt such as:

```text
Generate a daily briefing about Pilbara lithium.
```

It returns a Markdown brief with news summary, resource data, price trend, risk notes, and citations.

## LLM Layer

The Agent has an optional LLM generation layer. The execution order is:

```text
MCP servers -> structured facts -> deterministic baseline Markdown -> optional LLM rewrite
```

Without an API key, the CLI falls back to the deterministic Chinese Markdown template. With an OpenAI-compatible API configured, the LLM rewrites the brief while being instructed to preserve facts, numbers, dates, and citations.

```powershell
$env:LLM_API_KEY="sk-..."
$env:LLM_BASE_URL="https://api.openai.com/v1"
$env:LLM_MODEL="gpt-4o-mini"
python -m mineral_rights_agent.agent.cli --topic "Pilbara 锂矿" --days 7 --llm-mode auto
```

For DeepSeek/Qwen-compatible endpoints, set `LLM_BASE_URL` and `LLM_MODEL` to the provider's OpenAI-compatible values.

## Quick Start

```powershell
cd D:\mineral-rights-daily-agent
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
python -m mineral_rights_agent.agent.cli --topic "Pilbara 锂矿" --days 7 --llm-mode off
```

Docker:

```powershell
cd D:\mineral-rights-daily-agent
docker compose up --build
```

## Claude Desktop / Cursor MCP Config

Use `mcp-config.json` after installing the package or setting `PYTHONPATH` to `D:\mineral-rights-daily-agent\src`.

## Engineering Notes

- The protocol boundary is isolated in `src/mineral_rights_agent/servers/*` and `agent/mcp_client.py`.
- Domain logic is testable without MCP subprocesses in `domain.py`.
- Fixtures are bundled so the project is deterministic during a 5-minute interview review.
- The LLM layer is optional and isolated in `agent/llm.py`, so the project remains runnable without API credentials.
- Real crawlers or paid price APIs can be added behind the same domain functions without changing MCP tool contracts.
