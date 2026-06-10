# RUN

## 5-minute local verification

```powershell
cd D:\mineral-rights-daily-agent
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
pytest
python -m mineral_rights_agent.agent.cli --topic "Pilbara 锂矿" --days 7 --llm-mode off --out outputs\pilbara-brief.md
```

Open `outputs\pilbara-brief.md` to inspect the generated Markdown briefing.

## Optional LLM generation

The LLM layer uses OpenAI-compatible Chat Completions. If no API key is configured, `--llm-mode auto` falls back to deterministic template output.

```powershell
$env:LLM_API_KEY="sk-..."
$env:LLM_BASE_URL="https://api.openai.com/v1"
$env:LLM_MODEL="gpt-4o-mini"
python -m mineral_rights_agent.agent.cli --topic "Pilbara 锂矿" --days 7 --llm-mode auto --out outputs\pilbara-brief.md
```

Use `--llm-mode required` when you want the command to fail instead of falling back.

## Docker

```powershell
cd D:\mineral-rights-daily-agent
docker compose up --build
```

## MCP server smoke checks

Each MCP server is stdio-based and intended to be launched by an MCP client:

```powershell
python -m mineral_rights_agent.servers.mining_news
python -m mineral_rights_agent.servers.mineral_pdf
python -m mineral_rights_agent.servers.lme_price
```

For Claude Desktop or Cursor, copy the server entries from `mcp-config.json`.
