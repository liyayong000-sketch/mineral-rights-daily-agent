from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from mineral_rights_agent.domain import extract_resources as extract_resources_impl

mcp = FastMCP("mineral-pdf-mcp")


@mcp.tool()
def extract_resources(pdf_url: str = "", project: str = "Pilgangoora") -> dict:
    """Extract Indicated/Inferred mineral resource rows from a report PDF or fixture."""
    return extract_resources_impl(pdf_url=pdf_url, project=project)


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
