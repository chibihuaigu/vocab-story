#!/usr/bin/env python3
"""Fail if the public package contains local paths, secrets, or private files."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", "__pycache__", ".venv", "private", "tmp", "spike", ".playwright-mcp"}
SKIP_FILES = {"HANDOFF.md", "scripts/check_public.py"}
TEXT_SUFFIXES = {
    ".md", ".py", ".txt", ".yml", ".yaml", ".json",
    ".toml", ".sh", ".html", ".css", ".js",
}

PATTERNS = [
    ("absolute mac path", re.compile(r"/Users/[^/\s]+")),
    ("absolute windows path", re.compile(r"[A-Za-z]:\\Users\\")),
    ("github token", re.compile(r"\b(?:ghp|gho|ghu|ghs)_[A-Za-z0-9]{20,}\b")),
    ("github pat", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("openai-style key", re.compile(r"\bsk-[A-Za-z0-9]{20,}\b")),
    ("aws key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("private key", re.compile(r"BEGIN (?:RSA|OPENSSH|EC|DSA) PRIVATE KEY")),
    ("password assignment", re.compile(r"(?i)\bpassword\s*[:=]\s*\S+")),
    ("secret assignment", re.compile(r"(?i)\bsecret\s*[:=]\s*\S+")),
    ("api key assignment", re.compile(r"(?i)\bapi[_-]?key\s*[:=]\s*\S+")),
    ("personal email", re.compile(r"\b[\w.+-]+@(?:outlook|gmail|qq|163|126|foxmail)\.(?:com|cn)\b", re.I)),
]


def iter_files():
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        if str(rel) in SKIP_FILES or path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        yield rel, path


def tracked_private_files() -> list[str]:
    try:
        out = subprocess.run(
            ["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        return []
    bad = []
    for line in out.splitlines():
        if line == "HANDOFF.md" or line.startswith("private/") or line.startswith(".env"):
            bad.append(line)
        if line.startswith("dist/") and line.endswith(".zip"):
            bad.append(line)
        if "__pycache__" in line or line.endswith(".pyc"):
            bad.append(line)
    return bad


def main() -> int:
    failures: list[str] = []
    count = 0
    for rel, path in iter_files():
        count += 1
        text = path.read_text(encoding="utf-8", errors="ignore")
        for label, pattern in PATTERNS:
            for match in pattern.finditer(text):
                line = text.count("\n", 0, match.start()) + 1
                failures.append(f"{rel}:{line}: {label}: {match.group(0)[:80]}")
    for rel in tracked_private_files():
        failures.append(f"{rel}: private file is tracked")

    if failures:
        print("FAIL")
        for item in failures:
            print(item)
        return 1
    print(f"OK: public scan passed ({count} files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
