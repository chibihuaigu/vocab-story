#!/usr/bin/env python3
"""Repeatable benchmark for the deterministic HTML pipeline.

Measures coverage + build + verify only; model time is external.

Usage:
    python3 scripts/benchmark.py \
        --session SESSION.md --words WORDS.txt --ipa ipa.json --runs 5
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pipeline  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Benchmark the deterministic pipeline.")
    parser.add_argument("--session", required=True)
    parser.add_argument("--words")
    parser.add_argument("--ipa")
    parser.add_argument("--glossary")
    parser.add_argument("--title")
    parser.add_argument("--runs", type=int, default=5)
    args = parser.parse_args(argv)

    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "bench.html"
        results = []
        for _ in range(args.runs):
            result = pipeline.run(
                Path(args.session),
                out,
                Path(args.words) if args.words else None,
                args.ipa,
                args.glossary,
                args.title,
            )
            results.append(result)
    totals = [item["timing_ms"]["total"] for item in results]
    coverage = [item["timing_ms"]["coverage"] for item in results]
    build = [item["timing_ms"]["build_verify"] for item in results]
    summary = {
        "runs": args.runs,
        "all_ok": all(item["ok"] for item in results),
        "total_ms": {
            "min": round(min(totals), 1),
            "median": round(statistics.median(totals), 1),
            "max": round(max(totals), 1),
        },
        "coverage_ms": {
            "min": round(min(coverage), 1),
            "median": round(statistics.median(coverage), 1),
            "max": round(max(coverage), 1),
        },
        "build_verify_ms": {
            "min": round(min(build), 1),
            "median": round(statistics.median(build), 1),
            "max": round(max(build), 1),
        },
        "last": results[-1],
    }
    print(json.dumps(summary, ensure_ascii=False, separators=(",", ":")))
    return 0 if summary["all_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
