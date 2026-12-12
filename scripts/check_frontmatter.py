#!/usr/bin/env python3
"""Validate the SKILL.md frontmatter.

PyYAML is used when available; the stdlib fallback still rejects the
unquoted ``": "`` form that made v1.1.0 invalid YAML. The script is
deliberately strict about the fields this project relies on.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def _frontmatter(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        raise ValueError("SKILL.md must start with ---")
    parts = text.split("---", 2)
    if len(parts) < 3:
        raise ValueError("SKILL.md frontmatter is not closed")
    return parts[1]


def check(path: Path) -> dict[str, Any]:
    errors: list[str] = []
    front = _frontmatter(path)

    # Always run a small schema check. It catches unquoted ": " even when
    # PyYAML is not installed, which is the regression this check exists for.
    for lineno, line in enumerate(front.splitlines(), start=2):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not re.match(r"^[A-Za-z_][\w-]*:", line):
            if line.startswith((" ", "\t")):
                continue
            errors.append(f"line {lineno}: expected a top-level key")
            continue
        key, _, value = line.partition(":")
        value = value.strip()
        if value and value[0] not in "\"'|>" and ": " in value:
            errors.append(f"line {lineno}: unquoted ': ' in {key.strip()}")

    parser = "schema"
    data: Any = None
    try:
        import yaml  # type: ignore
    except ImportError:
        yaml = None
    if yaml is not None:
        parser = "pyyaml"
        try:
            data = yaml.safe_load(front)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"YAML parse failed: {type(exc).__name__}: {exc}")
    if isinstance(data, dict):
        if data.get("name") != "vocab-story":
            errors.append("name must be vocab-story")
        if not data.get("description"):
            errors.append("description is required")
        metadata = data.get("metadata")
        if not isinstance(metadata, dict):
            errors.append("metadata must be a mapping")
        else:
            if not metadata.get("version"):
                errors.append("metadata.version is required")
            if "display_name" in metadata:
                errors.append("display_name must not be set")

    if "词文串学" in front or "词文篡学" in front:
        errors.append("removed Chinese display name is present")

    return {
        "ok": not errors,
        "path": str(path),
        "parser": parser,
        "errors": errors,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate SKILL.md frontmatter.")
    parser.add_argument("path", nargs="?", default=str(ROOT / "SKILL.md"))
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        result = check(Path(args.path))
    except Exception as exc:  # noqa: BLE001
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("PASS" if result["ok"] else "FAIL")
        for error in result["errors"]:
            print("  - " + error)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
