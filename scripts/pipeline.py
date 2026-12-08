#!/usr/bin/env python3
"""One deterministic pipeline: coverage check + HTML build + structure verify.

This is the fast path. It never calls a model and never re-reads the generated
HTML into the agent context. Use it once after the session Markdown is final.

Usage:
    python3 scripts/pipeline.py \
        --session SESSION.md \
        --words WORDS.txt \
        --out SESSION.html \
        --ipa ipa.json
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_html as bh  # noqa: E402
import check_coverage as cc  # noqa: E402


def run(
    session_path: Path,
    out_path: Path,
    words_path: Path | None = None,
    ipa_path: str | None = None,
    glossary_path: str | None = None,
    title: str | None = None,
    level: str = "B1–B2",
) -> dict[str, Any]:
    started = time.perf_counter()
    session_text = session_path.read_text(encoding="utf-8")
    if words_path is not None:
        words = cc.parse_words(words_path)
    else:
        words = bh.target_keys(bh.parse_session(session_text)["word_rows"])
    if not words:
        raise ValueError("no target words found")

    coverage_started = time.perf_counter()
    coverage = cc.analyze(
        words,
        cc.extract_body(session_text),
        session_text=session_text,
        micro_context=cc.extract_micro_context(session_text),
        recycled=cc.extract_recycled_words(session_text, words),
        require_practice=True,
    )
    coverage_ms = (time.perf_counter() - coverage_started) * 1000

    build_started = time.perf_counter()
    built = bh.build(session_path, out_path, ipa_path, glossary_path, title, level)
    build_ms = (time.perf_counter() - build_started) * 1000

    ok = bool(coverage["pass"] and built["ok"])
    result = {
        "ok": ok,
        "session": str(session_path),
        "out": str(out_path),
        "coverage": {
            "pass": coverage["pass"],
            "coverage": coverage["coverage_count"],
            "density": round(coverage["density"], 4),
            "missing": coverage["missing"],
            "practice_missing": coverage["practice_missing"],
            "practice_phrase_only": coverage["practice_phrase_only"],
            "form_unlogged": coverage["form_unlogged"],
        },
        "build": {
            "targets": built["targets"],
            "groups": built["groups"],
            "background": built["background"],
            "ipa": built["ipa"],
            "warnings": built["warnings"],
            "checks": built["checks"],
        },
        "timing_ms": {
            "coverage": round(coverage_ms, 1),
            "build_verify": round(build_ms, 1),
            "total": round((time.perf_counter() - started) * 1000, 1),
        },
    }
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run coverage + HTML build + verify in one deterministic command.")
    parser.add_argument("--session", required=True, help="session Markdown file")
    parser.add_argument("--out", required=True, help="output HTML file")
    parser.add_argument("--words", help="word list file; omit to derive from the word table")
    parser.add_argument("--ipa", help="IPA JSON map")
    parser.add_argument("--glossary", help="optional background glossary JSON")
    parser.add_argument("--title", help="override page title")
    parser.add_argument("--level", default="B1–B2")
    args = parser.parse_args(argv)

    try:
        result = run(
            Path(args.session),
            Path(args.out),
            Path(args.words) if args.words else None,
            args.ipa,
            args.glossary,
            args.title,
            args.level,
        )
    except Exception as exc:  # noqa: BLE001
        print(f"PIPELINE FAILED: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
