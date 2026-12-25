"""Run the original Unit 3 server through a temporary OpenAI mcpfs mount."""
import json
import os
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

if not __debug__:
    raise RuntimeError("Checks require Python without -O")

ROOT = Path(__file__).resolve().parents[1]
SERVER = ROOT / "src/unit3/build-mcp-server/starter/server.py"
TEMPLATES = ROOT / "src/unit3/templates"


@contextmanager
def mounted(server=SERVER, cwd=ROOT, *args):
    with tempfile.TemporaryDirectory(prefix="pr-agent-") as directory:
        path = Path(directory)
        proc = subprocess.Popen(
            ["mcpfs-fusefs", "mount", "stdio://", directory, "--",
             sys.executable, str(server), *args], cwd=cwd
        )
        try:
            for _ in range(300):
                if proc.poll() is not None:
                    raise RuntimeError(f"mount failed ({proc.returncode})")
                if (path / "tools/suggest_template").is_file():
                    yield path / "tools"
                    return
                time.sleep(0.05)
            raise TimeoutError("MCPFS tools did not appear within 15 seconds")
        finally:
            if os.path.ismount(path):
                subprocess.run(["fusermount3", "-uz", "--", directory], check=True)
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


def run(*args):
    return subprocess.check_output(args, text=True, timeout=15)


if __name__ == "__main__":
    with mounted() as tools:
        print(sorted(p.name for p in tools.iterdir()))
        print(run(tools / "suggest_template", "--help"))
        result = json.loads(run(tools / "suggest_template", "--changes_summary",
                                "README.md", "--change_type", "docs"))
        result = json.loads(result["result"])
        assert result["recommended_template"]["filename"] == "docs.md"
        assert result["template_content"] == (TEMPLATES / "docs.md").read_text()
        print("PASS: docs.md")
