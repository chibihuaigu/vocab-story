#!/usr/bin/env python3
"""Syntax-check the inline JavaScript in the HTML template.

This is a development gate, not a runtime dependency: the generated page does
not need Node. It catches the class of typo that every Python/static HTML check
would otherwise miss.
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check inline JavaScript syntax.")
    parser.add_argument("--template", default=str(ROOT / "templates/reader.html"))
    args = parser.parse_args(argv)
    node = shutil.which("node")
    if not node:
        print("FAIL: node is required for the JavaScript syntax check", file=sys.stderr)
        return 1
    text = Path(args.template).read_text(encoding="utf-8")
    blocks = re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", text, re.S)
    if not blocks:
        print("FAIL: no inline script found", file=sys.stderr)
        return 1
    with tempfile.TemporaryDirectory() as tmp:
        js = Path(tmp) / "inline.js"
        js.write_text("\n".join(blocks), encoding="utf-8")
        result = subprocess.run([node, "--check", str(js)], capture_output=True, text=True)
    if result.returncode != 0:
        print("FAIL: " + (result.stderr or result.stdout).strip()[-500:], file=sys.stderr)
        return 1
    print(f"PASS: {len(blocks)} inline script block(s) parse")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
