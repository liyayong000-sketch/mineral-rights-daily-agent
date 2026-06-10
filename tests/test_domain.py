from mineral_rights_agent.domain import extract_resources, get_price, get_trend, search_news


def test_search_news_returns_recent_pilbara_items():
    results = search_news("Pilbara lithium", days=7, limit=3)

    assert results
    assert any("Pilbara" in item["title"] for item in results)
    assert all("url" in item for item in results)


def test_extract_resources_returns_indicated_and_inferred_rows():
    result = extract_resources(project="Pilgangoora")

    assert result["status"] == "extracted"
    classes = {row["resource_class"] for row in result["tables"]}
    assert {"Indicated", "Inferred"} <= classes


def test_get_price_returns_latest_when_date_is_missing():
    result = get_price("lithium_carbonate")

    assert result["date"] == "2026-06-10"
    assert result["price"] == 83100


def test_get_trend_calculates_percent_change():
    result = get_trend("spodumene", days=7)

    assert result["direction"] == "up"
    assert result["change_pct"] > 0
    assert len(result["series"]) == 7
