# RUN

## 5-minute local verification

```powershell
cd D:\mineral-rights-daily-agent
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
pytest
python -m mineral_rights_agent.agent.cli --topic "Pilbara lithium" --days 7 --out outputs\pilbara-brief.md
```

Open `outputs\pilbara-brief.md` to inspect the generated Markdown briefing.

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
