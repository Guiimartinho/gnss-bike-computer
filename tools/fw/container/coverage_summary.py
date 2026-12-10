"""Summarize the JSON summary of gcovr.

Usage: coverage_summary.py <coverage.json> [path regex]

Prints the totals. With a regular expression, prints the line and branch
coverage of every file whose path matches it; without one, the count of
files below 100 % and the fifteen lowest.
"""
import json
import re
import sys


def percent(covered, total):
    return 100.0 if total == 0 else 100.0 * covered / total


def main():
    with open(sys.argv[1], encoding="utf-8") as f:
        data = json.load(f)
    pattern = re.compile(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2] else None
    files = data.get("files", [])
    lines = percent(data.get("line_covered", 0), data.get("line_total", 0))
    branches = percent(data.get("branch_covered", 0), data.get("branch_total", 0))
    print(f"coverage: lines {lines:.1f} %, branches {branches:.1f} % in {len(files)} files")
    rows = []
    for entry in files:
        name = entry["filename"]
        lc, lt = entry.get("line_covered", 0), entry.get("line_total", 0)
        bc, bt = entry.get("branch_covered", 0), entry.get("branch_total", 0)
        lp, bp = percent(lc, lt), percent(bc, bt)
        if pattern and pattern.search(name):
            print(f"  {name}: lines {lp:.1f} % ({lc}/{lt}), branches {bp:.1f} % ({bc}/{bt})")
        if lp < 100.0 or bp < 100.0:
            rows.append((lp + bp, name, lp, bp))
    if not pattern:
        print(f"  {len(rows)} files below 100 %; the lowest:")
        for _, name, lp, bp in sorted(rows)[:15]:
            print(f"  {name}: lines {lp:.1f} %, branches {bp:.1f} %")


if __name__ == "__main__":
    main()
