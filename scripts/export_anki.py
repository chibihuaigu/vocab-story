#!/usr/bin/env python3
"""Export a vocab-story session's glossary to an Anki-friendly CSV.

Usage:
    python3 scripts/export_anki.py --session session.md --out anki.csv

The CSV has a UTF-8 BOM so Excel and Anki import it without mojibake.
Columns: word, part_of_speech, meaning, collocation, example
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path


def table_rows(text: str, heading: str) -> list[list[str]]:
    if heading not in text:
        return []
    section = text.split(heading, 1)[1]
    section = re.split(r"\n\*\*|\n## ", section, maxsplit=1)[0]
    rows: list[list[str]] = []
    for line in section.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if not cells or all(re.fullmatch(r":?-+:?", c) for c in cells):
            continue
        rows.append(cells)
    return rows


def export(session_path: str | Path) -> list[dict[str, str]]:
    text = Path(session_path).read_text(encoding="utf-8")
    rows = table_rows(text, "## 单词总表")
    out: list[dict[str, str]] = []

    if rows:
        for row in rows[1:]:
            row = row + [""] * (5 - len(row))
            out.append(
                {
                    "word": row[0],
                    "part_of_speech": row[1],
                    "meaning": row[2],
                    "collocation": row[3],
                    "example": row[4],
                }
            )
        return out

    rows = table_rows(text, "**覆盖表：**")
    for row in rows[1:]:
        row = row + [""] * (5 - len(row))
        out.append(
            {
                "word": row[0],
                "part_of_speech": "",
                "meaning": row[3],
                "collocation": "",
                "example": row[2],
            }
        )
    return out


def write_csv(rows: list[dict[str, str]], out_path: str | Path) -> None:
    with Path(out_path).open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["word", "part_of_speech", "meaning", "collocation", "example"],
        )
        writer.writeheader()
        writer.writerows(rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export a vocab-story session to CSV.")
    parser.add_argument("--session", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    rows = export(args.session)
    if not rows:
        print("No glossary or coverage table found.", file=sys.stderr)
        return 1
    write_csv(rows, args.out)
    print(f"Wrote {len(rows)} rows to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
