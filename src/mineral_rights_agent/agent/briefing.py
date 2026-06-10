from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from mineral_rights_agent.agent.llm import LLMClient, LLMMode, maybe_generate_with_llm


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
    return await generate_briefing_with_llm(
        client=client,
        request=request,
        llm_mode="off",
    )


async def generate_briefing_with_llm(
    client: ToolClient,
    request: BriefingRequest,
    llm_mode: LLMMode = "auto",
    llm_client: LLMClient | None = None,
) -> str:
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

    fallback_markdown = render_markdown(
        request=request,
        articles=articles,
        resources=resources,
        trend=trend,
    )
    facts = {
        "request": {
            "topic": request.topic,
            "days": request.days,
            "project": request.project,
            "price_commodity": request.price_commodity,
        },
        "articles": articles,
        "resources": resources,
        "trend": trend,
    }
    return await maybe_generate_with_llm(
        mode=llm_mode,
        topic=request.topic,
        facts=facts,
        fallback_markdown=fallback_markdown,
        client=llm_client,
    )


def render_markdown(
    request: BriefingRequest,
    articles: list[dict[str, Any]],
    resources: dict[str, Any],
    trend: dict[str, Any],
) -> str:
    title = f"# 矿权日报：{request.topic}"
    lines = [
        title,
        "",
        f"- 回看窗口：近 {request.days} 天",
        "- 数据工具：mining-news-mcp、mineral-pdf-mcp、lme-price-mcp",
        "",
        "## 执行摘要",
    ]

    if articles:
        lead = articles[0]
        lines.append(
            f"- 新闻主线：{_article_title(lead)}。{_article_summary(lead)} "
            f"[{lead['source']}]({lead['url']})"
        )
    lines.append(
        f"- 价格走势：{_commodity_label(trend['commodity'])} 从 {trend['start_date']} "
        f"到 {trend['end_date']} {_direction_label(trend['direction'])} "
        f"{abs(float(trend['change_pct']))}%。"
    )
    if resources.get("status") == "extracted":
        lines.append(
            f"- 资源量：已抽取 {resources['project']} 的资源表，报告口径为 "
            f"{resources['report_standard']}，生效日期 {resources['effective_date']}。"
        )
    else:
        lines.append("- 资源量：未找到可信资源表，系统已 abstain，建议人工复核。")

    lines.extend(["", "## 新闻信号"])
    for article in articles:
        lines.append(
            f"- **{article['published_at']} | {_article_title(article)}**："
            f"{_article_summary(article)} "
            f"[来源]({article['url']})"
        )

    lines.extend(["", "## 资源量快照"])
    if resources.get("status") == "extracted":
        lines.append(f"- 发布方：{resources['issuer']}")
        lines.append(f"- 项目：{resources['project']}")
        lines.append(f"- 来源报告：{resources['source_pdf']}")
        lines.append("")
        lines.append("| 资源类别 | 矿石量 (Mt) | 品位 | 金属量 | 置信度 | 页码 |")
        lines.append("| --- | ---: | ---: | ---: | ---: | ---: |")
        for row in resources["tables"]:
            lines.append(
                f"| {_resource_class_label(row['resource_class'])} | {row['ore_mt']} | "
                f"{row['grade']} {row['grade_unit']} | "
                f"{row['contained_metal']} {row['contained_metal_unit']} | "
                f"{row['confidence']} | {row['page']} |"
            )
    else:
        lines.append(f"- ABSTAIN：{resources.get('reason', '未知原因')}")

    lines.extend(["", "## 价格走势"])
    lines.append(
        f"- {_commodity_label(trend['commodity'])}：{trend['start_price']} -> "
        f"{trend['end_price']} {trend['currency']}/{trend['unit']}，"
        f"变动 {trend['change_pct']}%。"
    )
    lines.append(
        f"- 窗口均价：{trend['average_price']} "
        f"{trend['currency']}/{trend['unit']}。"
    )
    lines.append(f"- 来源：{trend['source']}。")

    risk_items = _collect_risks(articles, trend, resources)
    lines.extend(["", "## 风险提示"])
    for risk in risk_items:
        lines.append(f"- {_risk_label(risk)}")

    lines.extend(["", "## 引用来源"])
    for article in articles:
        lines.append(f"- [{_article_title(article)}]({article['url']})")
    if resources.get("status") == "extracted":
        lines.append(f"- [{resources['project']} 资源报告]({resources['source_pdf']})")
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


def _article_title(article: dict[str, Any]) -> str:
    return article.get("title_zh") or article["title"]


def _article_summary(article: dict[str, Any]) -> str:
    return article.get("summary_zh") or article["summary"]


def _commodity_label(value: str) -> str:
    labels = {
        "lithium_carbonate": "碳酸锂",
        "spodumene": "锂辉石精矿",
        "nickel": "镍",
    }
    return labels.get(value, value)


def _direction_label(value: str) -> str:
    labels = {
        "up": "上涨",
        "down": "下跌",
        "flat": "持平",
    }
    return labels.get(value, value)


def _resource_class_label(value: str) -> str:
    labels = {
        "Indicated": "控制资源量",
        "Inferred": "推断资源量",
    }
    return labels.get(value, value)


def _risk_label(value: str) -> str:
    labels = {
        "short pricing windows": "定价窗口缩短，合同价格波动传导更快",
        "China converter demand": "中国锂盐加工厂需求仍是短期核心变量",
        "margin sensitivity": "锂辉石价格和加工成本变化会放大利润敏感性",
        "permitting execution": "审批提速仍存在落地执行风险",
        "environmental assessment": "环保评估可能影响项目推进节奏",
        "heritage consultation": "原住民遗产和社区协商仍需持续跟进",
        "price volatility exceeded the daily briefing threshold": "价格波动超过日报阈值",
        "resource table unavailable; manual review required": "资源表不可用，需要人工复核",
        "No material risk signal was detected in the available inputs.": (
            "当前输入未发现重大风险信号"
        ),
    }
    return labels.get(value, value)
