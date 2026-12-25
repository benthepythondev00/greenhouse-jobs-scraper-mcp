"""Connect OpenAI Agents SDK to the local MIT Greenhouse Jobs Scraper MCP server."""
from __future__ import annotations

import asyncio
import os
import pathlib

from agents import Agent, Runner
from agents.mcp import MCPServerStdio

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]


async def main() -> None:
    token = os.environ.get("APIFY_TOKEN", "").strip()
    if not token:
        raise RuntimeError("Set APIFY_TOKEN in your environment first.")

    async with MCPServerStdio(
        name="greenhouse-jobs-scraper",
        params={
            "command": "node",
            "args": [str(REPO_ROOT / "src" / "server.mjs")],
            "env": {"APIFY_TOKEN": token},
        },
    ) as server:
        agent = Agent(
            name="Greenhouse Tech Hiring Analyst",
            instructions=(
                "Use the Greenhouse Jobs Scraper MCP tools to query public Greenhouse ATS job boards, "
                "filter remote eligibility via remote_scope, is_hybrid, and visa_sponsorship, "
                "and summarize open hiring by company and department."
            ),
            mcp_servers=[server],
        )
        result = await Runner.run(
            agent,
            "Search Greenhouse jobs for companies ['stripe', 'cloudflare'] with keywords ['engineer'] "
            "(maxResults=10, includeDescription=true) and return title, company, departments, location, "
            "remote_scope, posted_date, and job_url.",
        )
        print(result.final_output)


if __name__ == "__main__":
    asyncio.run(main())
