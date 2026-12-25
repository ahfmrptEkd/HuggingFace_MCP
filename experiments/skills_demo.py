"""Compare one PR decision through plain MCP, a skill resource and FUSE."""
import asyncio
import sys
import tempfile
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from agent import pr
from compare import direct, through_fs
from mount import ROOT, TEMPLATES, mounted, run

URI = "skill://pr-template/SKILL.md"
SKILL = ROOT / "skills/pr-template/SKILL.md"


@pr.mcp.resource(URI, mime_type="text/markdown")
def instructions() -> str:
    return SKILL.read_text(encoding="utf-8")


async def exercise(label, call, skill=None):
    if skill is not None:
        if skill != instructions():
            raise ValueError("Unexpected skill content")
        print(label, "verified", URI, len(skill.encode()), "bytes")
    changes = await call("analyze_file_changes", {
        "base_branch": "8ae54a3", "working_directory": ".", "include_diff": False
    })
    if changes.get("files_changed") != ["M\tREADME.md"]:
        raise ValueError("Review change type manually")
    result = await call("suggest_template", {
        "changes_summary": "README.md", "change_type": "docs"
    })
    assert result["recommended_template"]["filename"] == "docs.md"
    assert result["template_content"] == (TEMPLATES / "docs.md").read_text()
    print(label, "PASS  README.md -> docs.md  (2 tool calls)")
    return result


async def main():
    with tempfile.TemporaryDirectory() as repo:
        run("git", "clone", "-q", "--local", "--no-checkout", ROOT, repo)
        run("git", "-C", repo, "checkout", "-q", "--detach", "af9a960")
        script = Path(__file__).resolve()
        params = StdioServerParameters(command=sys.executable, args=[str(script), "serve"], cwd=repo)
        async with stdio_client(params) as streams, ClientSession(*streams) as client:
            info = await client.initialize()
            print("SDK protocol", info.protocolVersion)

            async def sdk(name, args):
                return await direct(client, name, args)

            baseline = await exercise("MCP", sdk)
            assert URI in {str(r.uri) for r in (await client.list_resources()).resources}
            skill = (await client.read_resource(URI)).contents[0].text
            second = await exercise("Skill + MCP", sdk, skill)
        with mounted(script, repo, "serve") as tools:
            async def fuse(name, args):
                return through_fs(tools, name, args)

            path = tools.parent / "skills/pr-template/SKILL.md"
            print("FUSE", path.relative_to(tools.parent))
            third = await exercise("Skill + MCPFS", fuse, path.read_text())
        assert baseline == second == third
        print("PASS  3/3 matching results")


if __name__ == "__main__":
    if sys.argv[1:] == ["serve"]:
        pr.mcp.run()
    else:
        asyncio.run(main())
