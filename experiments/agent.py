"""Reuse Unit 3 tools without changing the course server."""
import argparse
import asyncio
import json
import os
import sys

from mount import SERVER

sys.path.insert(0, str(SERVER.parent))
import server as pr

FUNCTIONS = {fn.__name__: fn for fn in (
    pr.analyze_file_changes, pr.get_pr_templates, pr.suggest_template
)}
size = int(os.environ.get("PR_TOOL_COUNT", "3"))
if size not in (3, 30, 100):
    raise ValueError("expected 3, 30 or 100 tools")
original = list(FUNCTIONS.values())
for index in range(size - 3):
    fn = original[index % 3]
    name = f"{fn.__name__}_alias_{index:03}"
    FUNCTIONS[name] = fn
    pr.mcp.add_tool(fn, name=name)


if __name__ == "__main__":
    if sys.argv[1:] == ["serve"]:
        pr.mcp.run()
    elif len(sys.argv) == 3 and sys.argv[1] == "describe":
        import inspect
        fn = FUNCTIONS[sys.argv[2]]
        print(fn.__name__, inspect.signature(fn))
        print(inspect.getdoc(fn))
    elif sys.argv[1:] == ["list"]:
        print("\n".join(sorted(FUNCTIONS)))
    else:
        parser = argparse.ArgumentParser()
        parser.add_argument("tool", choices=FUNCTIONS)
        parser.add_argument("arguments", help="JSON object")
        args = parser.parse_args()
        print(asyncio.run(FUNCTIONS[args.tool](**json.loads(args.arguments))))
