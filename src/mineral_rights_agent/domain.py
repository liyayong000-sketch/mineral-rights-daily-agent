from __future__ import annotations

from datetime import date, datetime, timedelta
from statistics import mean
from typing import Any

from mineral_rights_agent.data_loader import load_json


def _today() -> date:
    return date.today()


def _parse_date(value: str) -> date:
    return datetime.strptime(value, "%Y-%m-%d").date()


def _terms(query: str) -> set[str]:
    terms = {token.lower() for token in query.replace("-", " ").replace("_", " ").split() if token}
    if "锂" in query:
        terms.update({"lithium", "spodumene"})
    if "镍" in query:
        terms.add("nickel")
    if "澳" in query or "西澳" in query:
        terms.update({"australia", "western"})
    if "关键矿产" in query:
        terms.update({"critical", "minerals"})
    if "政策" in query:
        terms.add("policy")
    if "审批" in query or "许可" in query:
        terms.update({"approval", "approvals", "permitting"})
    if "风险" in query:
        terms.add("risk")
    return terms


def search_news(query: str, days: int = 7, limit: int = 5) -> list[dict[str, Any]]:
    items = load_json("news.json")
    since = _today() - timedelta(days=max(days, 0))
    terms = _terms(query)

    scored: list[tuple[int, dict[str, Any]]] = []
    for item in items:
        published = _parse_date(item["published_at"])
        if published < since:
            continue

        haystack = " ".join(
            [
                item.get("title", ""),
                item.get("summary", ""),
                " ".join(item.get("commodities", [])),
                " ".join(item.get("jurisdictions", [])),
            ]
        ).lower()
        score = sum(1 for term in terms if term in haystack)
        if score or not terms:
            scored.append((score, item))

    scored.sort(key=lambda row: (row[0], row[1]["published_at"]), reverse=True)
    return [
        {
            "id": item["id"],
            "title": item["title"],
            "url": item["url"],
            "source": item["source"],
            "published_at": item["published_at"],
            "summary": item["summary"],
            "title_zh": item.get("title_zh", item["title"]),
            "summary_zh": item.get("summary_zh", item["summary"]),
            "commodities": item["commodities"],
            "jurisdictions": item["jurisdictions"],
        }
        for _, item in scored[:limit]
    ]


def fetch_article(url: str) -> dict[str, Any]:
    for item in load_json("news.json"):
        if item["url"] == url:
            return item
    raise ValueError(f"Article not found: {url}")


def extract_resources(pdf_url: str = "", project: str = "Pilgangoora") -> dict[str, Any]:
    resources = load_json("resources.json")
    normalized_project = project.lower()
    normalized_url = pdf_url.lower()

    for item in resources:
        if normalized_project in item["project"].lower() or (
            normalized_url and normalized_url in item.get("source_pdf", "").lower()
        ):
            return {
                "status": "extracted",
                "project": item["project"],
                "issuer": item["issuer"],
                "report_standard": item["report_standard"],
                "source_pdf": item["source_pdf"],
                "effective_date": item["effective_date"],
                "tables": item["tables"],
                "notes": item["notes"],
            }

    return {
        "status": "abstain",
        "reason": "No matching NI 43-101/JORC resource table fixture was found.",
        "project": project,
        "source_pdf": pdf_url,
        "tables": [],
    }


def get_price(commodity: str, on_date: str | None = None) -> dict[str, Any]:
    commodity_key = commodity.lower().replace(" ", "_")
    prices = load_json("prices.json")
    if commodity_key not in prices:
        raise ValueError(f"Unsupported commodity: {commodity}")

    rows = prices[commodity_key]
    if on_date:
        for row in rows:
            if row["date"] == on_date:
                return {"commodity": commodity_key, **row}
        raise ValueError(f"No price for {commodity_key} on {on_date}")

    return {"commodity": commodity_key, **rows[-1]}


def get_trend(commodity: str, days: int = 7) -> dict[str, Any]:
    commodity_key = commodity.lower().replace(" ", "_")
    prices = load_json("prices.json")
    if commodity_key not in prices:
        raise ValueError(f"Unsupported commodity: {commodity}")

    rows = prices[commodity_key][-max(days, 1) :]
    first = rows[0]["price"]
    last = rows[-1]["price"]
    change_pct = round(((last - first) / first) * 100, 2) if first else 0.0
    direction = "up" if change_pct > 0 else "down" if change_pct < 0 else "flat"

    return {
        "commodity": commodity_key,
        "unit": rows[-1]["unit"],
        "currency": rows[-1]["currency"],
        "days": len(rows),
        "start_date": rows[0]["date"],
        "end_date": rows[-1]["date"],
        "start_price": first,
        "end_price": last,
        "average_price": round(mean(row["price"] for row in rows), 2),
        "change_pct": change_pct,
        "direction": direction,
        "series": rows,
        "source": rows[-1]["source"],
    }
