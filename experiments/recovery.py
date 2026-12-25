"""Force one missing argument, then retry once with the corrected input."""
import asyncio
import json
import subprocess
import sys

from compare import AGENT, direct, session, through_fs
from mount import ROOT, TEMPLATES, mounted

name = "suggest_template"
bad = {"changes_summary": "README.md"}
good = {**bad, "change_type": "docs"}


def verify(route, result):
    assert result["recommended_template"]["filename"] == "docs.md"
    assert result["template_content"] == (TEMPLATES / "docs.md").read_text()
    print(route, "rejected missing change_type; retry PASS")


async def main():
    async with session(ROOT) as (client, _):
        failure = await client.call_tool(name, bad)
        assert failure.isError and "change_type" in str(failure.content)
        verify("SDK", await direct(client, name, good))
    with mounted(AGENT, ROOT, "serve") as tools:
        for route, command in [("MCPFS", [tools / name]), ("CLI", [sys.executable, AGENT, name])]:
            failure = subprocess.run([*command, json.dumps(bad)], text=True,
                                     capture_output=True, timeout=15)
            assert failure.returncode and "change_type" in failure.stdout + failure.stderr
            if route == "CLI":
                result = json.loads(subprocess.check_output([*command, json.dumps(good)], timeout=15))
            else:
                result = through_fs(tools, name, good)
            verify(route, result)


if __name__ == "__main__":
    asyncio.run(main())
