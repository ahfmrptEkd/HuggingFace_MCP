"""Measure discovery text and fixed calls separately. No model or remote service."""
import asyncio
import csv
import json
import os
import subprocess
import sys
from pathlib import Path
from time import perf_counter_ns

from compare import AGENT, direct, session, through_fs
from mount import ROOT, TEMPLATES, mounted, run

HERE = Path(__file__).resolve().parent
TARGET = "suggest_template"
CASES = {p.stem: p.read_text() for p in sorted(TEMPLATES.glob("*.md"))}


def tokens(texts):
    return json.loads(subprocess.check_output(
        ["node", HERE / "tokenize.cjs"], input=json.dumps(texts), text=True
    ))


async def measure(size):
    os.environ["PR_TOOL_COUNT"] = str(size)
    async with session(ROOT, size) as (client, _), asyncio.timeout(180):
        catalog = (await client.list_tools()).tools
        names = sorted(t.name for t in catalog)
        assert len(names) == size
        listing = "\n".join(names)
        schemas = {t.name: t.model_dump_json(by_alias=True, exclude_none=True) for t in catalog}
        with mounted(AGENT, ROOT, "serve") as tools:
            assert sorted(p.name for p in tools.iterdir()) == names
            assert run(sys.executable, AGENT, "list").splitlines() == names
            descriptions = {
                "full": "[" + ",".join(schemas.values()) + "]",
                "select": listing + "\n" + schemas[TARGET],
                "mcpfs": listing + "\n" + run(tools / TARGET, "--help"),
                "cli": listing + "\n" + run(sys.executable, AGENT, "describe", TARGET),
            }
            counts = dict(zip(descriptions, tokens(list(descriptions.values())), strict=True))
            for index, (kind, content) in enumerate(CASES.items()):
                args = {"changes_summary": f"{kind}.md", "change_type": kind}
                order = ["sdk", "mcpfs", "cli"]
                for route in order[index % 3:] + order[:index % 3]:
                    start = perf_counter_ns()
                    if route == "sdk":
                        result = await direct(client, TARGET, args)
                    elif route == "mcpfs":
                        result = through_fs(tools, TARGET, args)
                    else:
                        result = json.loads(run(sys.executable, AGENT, TARGET, json.dumps(args)))
                    ms = (perf_counter_ns() - start) / 1e6
                    assert result["recommended_template"]["filename"] == f"{kind}.md"
                    assert result["template_content"] == content
                    yield [size, route, kind, round(ms, 3), "pass", *counts.values()]


async def main():
    rows = []
    for size in (3, 30, 100):
        rows.extend([row async for row in measure(size)])
        print(size, rows[-1][-4:], flush=True)
    with (HERE / "results.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow("size route kind ms status full select mcpfs cli".split())
        writer.writerows(rows)


if __name__ == "__main__":
    asyncio.run(main())
