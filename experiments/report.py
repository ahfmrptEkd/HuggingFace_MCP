"""Validate every case and regenerate the Markdown tables from the CSV."""
import csv
from pathlib import Path
from statistics import mean, median

if not __debug__:
    raise RuntimeError("Checks require Python without -O")

here = Path(__file__).resolve().parent
cases = {p.stem for p in (here.parent / "src/unit3/templates").glob("*.md")}
with (here / "results.csv").open() as f:
    rows = list(csv.DictReader(f))
assert len(rows) == 63 and all(r["status"] == "pass" for r in rows)
print("| 도구 수 | 전체 SDK | 선택 SDK | MCPFS | CLI |")
print("|---:|---:|---:|---:|---:|")
times = []
for size in ("3", "30", "100"):
    group = [r for r in rows if r["size"] == size]
    counts = {tuple(r[k] for k in ("full", "select", "mcpfs", "cli")) for r in group}
    assert len(counts) == 1
    print("|", size, "|", " | ".join(counts.pop()), "|")
    line = []
    for route in ("sdk", "mcpfs", "cli"):
        sample = [r for r in group if r["route"] == route]
        assert len(sample) == 7 and {r["kind"] for r in sample} == cases
        values = [float(r["ms"]) for r in sample]
        line.append(f"{mean(values):.2f} / {median(values):.2f}")
    times.append(f'| {size} | {" | ".join(line)} |')
print("\n호출 시간(ms) · 평균 / 중앙값\n")
print("| 도구 수 | SDK | MCPFS | CLI |")
print("|---:|---:|---:|---:|")
print(*times, sep="\n")
