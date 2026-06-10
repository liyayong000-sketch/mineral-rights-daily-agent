from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol


class ToolClient(Protocol):
    async def call_tool(self, server_key: str, tool_name: str, arguments: dict[str, Any]) -> Any:
        ...


@dataclass(frozen=True)
class BriefingRequest:
    topic: str = "Pilbara lithium"
    days: int = 7
    project: str = "Pilgangoora"
    price_commodity: str = "lithium_carbonate"


async def generate_briefing(client: ToolClient, request: BriefingRequest) -> str:
    news = await client.call_tool(
        "news",
        "search",
        {"query": request.topic, "days": request.days, "limit": 5},
    )
    articles = []
    for item in news[:3]:
        articles.append(
            await client.call_tool("news", "fetch_article", {"url": item["url"]})
        )

    resources = await client.call_tool(
        "resources",
        "extract_resources",
        {"project": request.project, "pdf_url": ""},
    )
    trend = await client.call_tool(
        "prices",
        "get_trend",
        {"commodity": request.price_commodity, "days": request.days},
    )

    return render_markdown(request=request, articles=articles, resources=resources, trend=trend)


def render_markdown(
    request: BriefingRequest,
    articles: list[dict[str, Any]],
    resources: dict[str, Any],
    trend: dict[str, Any],
) -> str:
    title = f"# Mineral Rights Daily: {request.topic}"
    lines = [
        title,
        "",
        f"- Lookback window: {request.days} days",
        "- Generated from MCP tools: mining-news-mcp, mineral-pdf-mcp, lme-price-mcp",
        "",
        "## Executive Summary",
    ]

    if articles:
        lead = articles[0]
        lines.append(
            f"- {lead['title']}: {lead['summary']} [{lead['source']}]({lead['url']})"
        )
    lines.append(
        f"- {trend['commodity']} moved {trend['direction']} by {trend['change_pct']}% "
        f"from {trend['start_date']} to {trend['end_date']}."
    )
    if resources.get("status") == "extracted":
        lines.append(
            f"- Resource data extracted for {resources['project']} "
            f"({resources['report_standard']}, effective {resources['effective_date']})."
        )
    else:
        lines.append("- Resource extraction abstained because no reliable table was found.")

    lines.extend(["", "## News Signals"])
    for article in articles:
        lines.append(
            f"- **{article['published_at']} | {article['title']}**: {article['summary']} "
            f"[source]({article['url']})"
        )

    lines.extend(["", "## Resource Snapshot"])
    if resources.get("status") == "extracted":
        lines.append(f"- Issuer: {resources['issuer']}")
        lines.append(f"- Project: {resources['project']}")
        lines.append(f"- Source PDF: {resources['source_pdf']}")
        lines.append("")
        lines.append("| Class | Ore (Mt) | Grade | Contained metal | Confidence | Page |")
        lines.append("| --- | ---: | ---: | ---: | ---: | ---: |")
        for row in resources["tables"]:
            lines.append(
                f"| {row['resource_class']} | {row['ore_mt']} | "
                f"{row['grade']} {row['grade_unit']} | "
                f"{row['contained_metal']} {row['contained_metal_unit']} | "
                f"{row['confidence']} | {row['page']} |"
            )
    else:
        lines.append(f"- ABSTAIN: {resources.get('reason', 'Unknown reason')}")

    lines.extend(["", "## Price Trend"])
    lines.append(
        f"- {trend['commodity']}: {trend['start_price']} -> {trend['end_price']} "
        f"{trend['currency']}/{trend['unit']} ({trend['change_pct']}%)."
    )
    lines.append(
        f"- Average over window: {trend['average_price']} "
        f"{trend['currency']}/{trend['unit']}."
    )
    lines.append(f"- Source: {trend['source']}.")

    risk_items = _collect_risks(articles, trend, resources)
    lines.extend(["", "## Risk Notes"])
    for risk in risk_items:
        lines.append(f"- {risk}")

    lines.extend(["", "## Citations"])
    for article in articles:
        lines.append(f"- [{article['title']}]({article['url']})")
    if resources.get("status") == "extracted":
        lines.append(f"- [{resources['project']} resource statement]({resources['source_pdf']})")
    lines.append(f"- {trend['source']}")
    lines.append("")
    return "\n".join(lines)


def _collect_risks(
    articles: list[dict[str, Any]],
    trend: dict[str, Any],
    resources: dict[str, Any],
) -> list[str]:
    risks: list[str] = []
    for article in articles:
        for risk in article.get("risks", []):
            label = risk.strip()
            if label and label not in risks:
                risks.append(label)

    if abs(float(trend["change_pct"])) >= 3:
        risks.append("price volatility exceeded the daily briefing threshold")
    if resources.get("status") != "extracted":
        risks.append("resource table unavailable; manual review required")

    return risks[:6] or ["No material risk signal was detected in the available inputs."]
