"""Compare a fixed, repository-backed PR workflow across three transports."""
import asyncio
import json
import subprocess
import sys
import tempfile
from contextlib import asynccontextmanager
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from mount import ROOT, TEMPLATES, mounted, run

AGENT = Path(__file__).with_name("agent.py").resolve()


@asynccontextmanager
async def session(cwd, count=3):
    params = StdioServerParameters(command=sys.executable, args=[str(AGENT), "serve"],
                                  cwd=str(cwd), env={"PR_TOOL_COUNT": str(count)})
    async with stdio_client(params) as streams, ClientSession(*streams) as client:
        info = await client.initialize()
        yield client, info.protocolVersion


async def direct(client, name, args):
    result = await client.call_tool(name, args)
    if result.isError:
        raise RuntimeError(result.content)
    return json.loads(result.structuredContent["result"])


def through_fs(tools, name, args):
    return json.loads(json.loads(run(tools / name, json.dumps(args)))["result"])


async def workflow(call):
    changes = await call("analyze_file_changes", {
        "base_branch": "8ae54a3", "working_directory": "."
    })
    assert changes["files_changed"] == ["M\tREADME.md"]
    assert "README.md" in changes["stats"] and "+# " in changes["diff"]
    templates = await call("get_pr_templates", {})
    assert {t["filename"]: t["content"] for t in templates} == {
        p.name: p.read_text() for p in TEMPLATES.glob("*.md")
    }
    filename = changes["files_changed"][0].split("\t")[1]
    result = await call("suggest_template", {
        "changes_summary": filename, "change_type": "docs" if filename.endswith(".md") else "feature"
    })
    assert result["recommended_template"]["filename"] == "docs.md"
    assert result["template_content"] == (TEMPLATES / "docs.md").read_text()
    return changes, templates, result


async def main():
    with tempfile.TemporaryDirectory() as repo:
        run("git", "clone", "-q", "--local", "--no-checkout", ROOT, repo)
        run("git", "-C", repo, "checkout", "-q", "--detach", "af9a960")

        async def cli(name, args):
            return json.loads(subprocess.check_output(
                [sys.executable, AGENT, name, json.dumps(args)], cwd=repo, timeout=15
            ))

        async with session(repo) as (client, version):
            baseline = await workflow(lambda name, args: direct(client, name, args))
            print("MCP", version, "PASS")
        assert await workflow(cli) == baseline
        print("CLI PASS")
        with mounted(AGENT, repo, "serve") as tools:
            async def filesystem(name, args):
                return through_fs(tools, name, args)

            assert await workflow(filesystem) == baseline
            print("MCPFS PASS · README.md → docs.md")


if __name__ == "__main__":
    asyncio.run(main())
