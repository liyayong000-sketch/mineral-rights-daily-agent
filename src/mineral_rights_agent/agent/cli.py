from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from mineral_rights_agent.agent.briefing import BriefingRequest, generate_briefing_with_llm
from mineral_rights_agent.agent.mcp_client import MCPToolClient


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate a mineral rights daily briefing.")
    parser.add_argument("--topic", default="Pilbara lithium", help="Briefing topic.")
    parser.add_argument("--days", type=int, default=7, help="Lookback window in days.")
    parser.add_argument("--project", default="Pilgangoora", help="Resource project name.")
    parser.add_argument(
        "--commodity",
        default="lithium_carbonate",
        help="Commodity key for price trend, for example lithium_carbonate or nickel.",
    )
    parser.add_argument(
        "--llm-mode",
        choices=["auto", "off", "required"],
        default="auto",
        help=(
            "LLM generation mode. auto uses LLM only when an API key is configured; "
            "off always uses deterministic template; required fails without LLM."
        ),
    )
    parser.add_argument("--out", type=Path, help="Optional Markdown output path.")
    return parser


async def run(args: argparse.Namespace) -> str:
    request = BriefingRequest(
        topic=args.topic,
        days=args.days,
        project=args.project,
        price_commodity=args.commodity,
    )
    markdown = await generate_briefing_with_llm(
        MCPToolClient(),
        request,
        llm_mode=args.llm_mode,
    )
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(markdown, encoding="utf-8")
    return markdown


def main() -> None:
    args = build_parser().parse_args()
    markdown = asyncio.run(run(args))
    print(markdown)


if __name__ == "__main__":
    main()
