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


CLOZE_STOP = {
    "a", "an", "the", "and", "or", "but", "if", "of", "to", "in", "on", "at",
    "for", "with", "from", "by", "is", "are", "was", "were", "be", "been",
    "being", "she", "he", "it", "they", "we", "you", "i", "his", "her",
    "their", "our", "your", "this", "that", "these", "those", "as", "not",
    "no", "so", "then", "than",
}


def clue_tokens(value: str) -> set[str]:
    return {
        word.lower()
        for word in re.findall(r"[A-Za-z][A-Za-z'’-]*", value)
        if word.lower() not in CLOZE_STOP
    }


def high_overlap_sentence(body: list[str], question: str) -> tuple[str, float]:
    clauses = [part for paragraph in body for part in re.split(r"(?<=[.!?])\s+", paragraph) if part.strip()]
    wanted = clue_tokens(re.sub(r"_{3,}", " ", question))
    if not wanted or not clauses:
        return "", 0.0
    scored = [(len(wanted & clue_tokens(clause)) / len(wanted), clause) for clause in clauses]
    score, clause = max(scored, key=lambda pair: pair[0])
    return clause, score


def check_session(path: Path, require_future: bool = False) -> dict[str, Any]:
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

    pos_map = cc.extract_pos_map(text)
    coverage_words = set()
    coverage_by_word: dict[str, list[list[str]]] = {}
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
            coverage_by_word.setdefault(key, []).append(row)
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
            if used:
                allowed = set(cc.variants(word, cc.allows_comparative(pos_map.get(key, ""))))
                if cc.normalize(used) not in allowed:
                    issues.append(f"group {number}: unsupported form mapping: {word} -> {used}")
                    errors += 1
                for location in re.finditer(r"第\s*(\d+)\s*段", row[2] if len(row) > 2 else ""):
                    paragraph_index = int(location.group(1)) - 1
                    if paragraph_index >= len(group["body"]) or not cc.find_matches(
                        group["body"][paragraph_index], used
                    ):
                        issues.append(
                            f"group {number}: coverage location does not contain {used}: {row[2]}"
                        )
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
        for item in cloze:
            item_text = item.get("text", "")
            if not re.search(r"_{3,}", item_text):
                issues.append(f"group {number}: cloze item {item['n']} has no blank")
                errors += 1
            elif len(re.findall(r"[A-Za-z]+", re.sub(r"_{3,}", " ", item_text))) < 3:
                issues.append(f"group {number}: cloze item {item['n']} has too little context")
                errors += 1
            answer = item.get("answer", "").strip()
            source, overlap = high_overlap_sentence(group["body"], item_text)
            if answer and overlap >= 0.55 and not cc.find_matches(source, answer):
                issues.append(
                    f"group {number}: cloze item {item['n']} answer {answer!r} "
                    f"does not fit its closest body sentence"
                )
                errors += 1
        for item in recall:
            context = re.sub(r"_{3,}", "", item.get("text", "")).strip(" .;→")
            if len(context) < 2:
                issues.append(f"group {number}: recall item {item['n']} has no context")
                errors += 1
        output_keys = [cc.normalize(word) for word in output_words]
        if len({cc.normalize(row.get("单词", "")) for row in word_rows}) >= 3 and len(output_keys) != len(set(output_keys)):
            issues.append(f"group {number}: output word list contains duplicates")
            errors += 1
        for item in correction:
            if not item.get("answer", "").strip():
                issues.append(f"group {number}: correction item {item['n']} has no answer")
                errors += 1
        if not (3 <= len(output_words) <= 5):
            issues.append(f"group {number}: output has {len(output_words)} words, expected 3-5")
            errors += 1
        if correction and len(correction) not in (3, 4):
            warnings.append(f"group {number}: correction has {len(correction)} items (template says optional 3–4)")

    for word, rows in coverage_by_word.items():
        if len(rows) < 2:
            continue
        senses = [sense_core(row[3]) for row in rows if len(row) > 3]
        locations = [row[2] for row in rows if len(row) > 2]
        if len(set(senses)) < len(senses):
            issues.append(f"polysemy rows for {word} reuse the same sense")
            errors += 1
        if len(set(locations)) < len(locations):
            issues.append(f"polysemy rows for {word} reuse the same location")
            errors += 1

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
        day1 = re.search(r"Day\s*1[（(]\s*(\d{4}-\d{2}-\d{2})", text)
        if day1:
            d1 = date_cls.fromisoformat(day1.group(1))
            if (d3 - d1).days != 2 or (d7 - d1).days != 6 or (d14 - d1).days != 13:
                issues.append(f"review dates not +2/+6/+13 from Day 1: {dates}")
                errors += 1
        elif require_future:
            issues.append("day 1 date is missing")
            errors += 1
        if require_future:
            today = date_cls.today()
            past = {day: value for day, value in dates.items() if date_cls.fromisoformat(value) < today}
            if past:
                issues.append(f"review dates are in the past: {past}")
                errors += 1
    else:
        issues.append("review record is missing Day 3/7/14 dates")
        errors += 1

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
    parser.add_argument("--require-future", action="store_true", help="require Day 1/3/7/14 dates in the future")
    args = parser.parse_args(argv)
    results = [check_session(Path(path), require_future=args.require_future) for path in args.sessions]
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
