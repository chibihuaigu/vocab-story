#!/usr/bin/env python3
"""Mechanical consistency checks for session cards.

This checks whether the story, translation, coverage table, word list,
exercises, and review dates agree with each other. It does not judge style or
teaching quality; those stay with the independent reviewer.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_html as bh  # noqa: E402
import check_coverage as cc  # noqa: E402


def sense_core(value: str) -> str:
    return re.split(r"[；;（(]", value.strip(), maxsplit=1)[0].strip()


def check_session(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    data = bh.parse_session(text)
    word_rows = data["word_rows"]
    groups = data["groups"]
    issues: list[str] = []
    warnings: list[str] = []
    errors = 0

    if not word_rows:
        issues.append("no word table")
        return {"file": str(path), "ok": False, "issues": issues, "warnings": warnings}

    recycled = cc.extract_recycled_words(text, [])
    recycled_keys = {cc.normalize(word) for word in recycled}
    word_map: dict[str, list[dict[str, str]]] = {}
    for row in word_rows:
        key = cc.normalize(row.get("单词", ""))
        if not key:
            continue
        word_map.setdefault(key, []).append(row)

    coverage_words = set()
    for group in groups:
        number = group["number"]
        body = "\n\n".join(group["body"])
        micro = group.get("micro", "")
        coverage_text = body + "\n" + micro
        translation = group["translation"]

        if len(group["body"]) != len(translation):
            issues.append(f"group {number}: body paragraphs {len(group['body'])} != translation {len(translation)}")
            errors += 1

        for row in group["coverage"]:
            if len(row) < 5:
                continue
            word, used, sense = row[0].strip(), row[1].strip(), row[3].strip()
            key = cc.normalize(word)
            coverage_words.add(key)
            rows = word_map.get(key, [])
            if not rows:
                issues.append(f"group {number}: coverage word not in word table: {word}")
                errors += 1
                continue
            word_senses = [sense_core(item.get("语境义", "")) for item in rows]
            if sense and sense_core(sense) not in word_senses:
                issues.append(f"group {number}: {word} sense differs from word table: {sense}")
                errors += 1
            if used and not cc.find_matches(coverage_text, used):
                issues.append(f"group {number}: used form not found in body/micro: {word} -> {used}")
                errors += 1

        tasks = group["tasks"]
        cloze = tasks["cloze"]
        recall = tasks["recall"]
        output_words = tasks["output_words"]
        correction = tasks["correction"]
        if len(cloze) != 5:
            issues.append(f"group {number}: cloze has {len(cloze)} items, expected 5")
            errors += 1
        if len(recall) < 3:
            issues.append(f"group {number}: recall has {len(recall)} items, expected at least 3")
            errors += 1
        if not (3 <= len(output_words) <= 5):
            issues.append(f"group {number}: output has {len(output_words)} words, expected 3-5")
            errors += 1
        if correction and len(correction) not in (3, 4):
            warnings.append(f"group {number}: correction has {len(correction)} items (template says optional 3–4)")

    expected = {
        cc.normalize(row.get("单词", ""))
        for row in word_rows
        if cc.normalize(row.get("单词", "")) not in recycled_keys
    }
    missing = sorted(expected - coverage_words)
    extra = sorted(coverage_words - expected)
    if missing:
        issues.append("word table targets missing from coverage: " + ", ".join(missing))
        errors += 1
    if extra:
        issues.append("coverage words not in current word table: " + ", ".join(extra))
        errors += 1

    # Word-list examples must actually contain the word/form.
    for row in word_rows:
        word = row.get("单词", "").strip()
        example = row.get("故事中的例句", "").strip()
        if not example:
            issues.append(f"word table example empty: {word}")
            errors += 1
        elif not cc.find_matches(example, word):
            issues.append(f"word table example does not contain target: {word}")
            errors += 1

    # Review dates: Day 7 - Day 3 = 4, Day 14 - Day 7 = 7.
    dates = {}
    for day, date_value in re.findall(r"\|\s*Day\s*(3|7|14)\s*\|\s*(\d{4}-\d{2}-\d{2})\s*\|", text):
        dates[int(day)] = date_value
    if len(dates) == 3:
        from datetime import date as date_cls
        d3 = date_cls.fromisoformat(dates[3])
        d7 = date_cls.fromisoformat(dates[7])
        d14 = date_cls.fromisoformat(dates[14])
        if (d7 - d3).days != 4 or (d14 - d7).days != 7:
            issues.append(f"review dates not +4/+7: {dates}")
            errors += 1
    else:
        warnings.append("review record is missing Day 3/7/14 dates")

    return {
        "file": str(path),
        "ok": errors == 0,
        "issues": issues,
        "warnings": warnings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check session consistency.")
    parser.add_argument("sessions", nargs="+", help="session Markdown files")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    results = [check_session(Path(path)) for path in args.sessions]
    ok = all(item["ok"] for item in results)
    if args.json:
        print(json.dumps({"ok": ok, "results": results}, ensure_ascii=False, indent=2))
    else:
        print("PASS" if ok else "FAIL")
        for item in results:
            print(("OK " if item["ok"] else "FAIL ") + item["file"])
            for issue in item["issues"]:
                print("  - " + issue)
            for warning in item["warnings"]:
                print("  ! " + warning)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
