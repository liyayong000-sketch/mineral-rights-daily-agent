from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from mineral_rights_agent.domain import get_price as get_price_impl
from mineral_rights_agent.domain import get_trend as get_trend_impl

mcp = FastMCP("lme-price-mcp")


@mcp.tool()
def get_price(commodity: str, date: str | None = None) -> dict:
    """Return the latest or date-specific commodity price."""
    return get_price_impl(commodity=commodity, on_date=date)


@mcp.tool()
def get_trend(commodity: str, days: int = 7) -> dict:
    """Return a short commodity price trend with percent change and series data."""
    return get_trend_impl(commodity=commodity, days=days)


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
