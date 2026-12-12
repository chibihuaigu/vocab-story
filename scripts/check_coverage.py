#!/usr/bin/env python3
"""Deterministic checks for a vocab-story session.

Checks:
- every target word appears in the story body (exact form or a simple inflection)
- target-word density is inside the configured range
- density including recycled words is reported (information only; it does not affect pass/fail)
- a session has the required sections
- every target word has a coverage-table row
- form changes are logged in the form-adjustment table
- every target word appears in a retrieval task (cloze/recall/output),
  not only in the story or coverage table; phrases only appearing inside a longer
  target phrase are reported (gate with --require-practice)

Standard library only. Python 3.9+.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

WORD_RE = re.compile(r"[A-Za-z][A-Za-z'’\-]*")
REQUIRED_SECTIONS = ["**正文：**", "**中文翻译：**", "**覆盖表：**", "**学习任务：**"]

IRREGULAR = {
    "be": ["am", "is", "are", "was", "were", "been", "being"],
    "have": ["has", "had", "having"],
    "do": ["does", "did", "done", "doing"],
    "go": ["goes", "went", "gone", "going"],
    "make": ["makes", "made", "making"],
    "take": ["takes", "took", "taken", "taking"],
    "come": ["comes", "came", "coming"],
    "see": ["sees", "saw", "seen", "seeing"],
    "get": ["gets", "got", "gotten", "getting"],
    "give": ["gives", "gave", "given", "giving"],
    "know": ["knows", "knew", "known", "knowing"],
    "think": ["thinks", "thought", "thinking"],
    "say": ["says", "said", "saying"],
    "find": ["finds", "found", "finding"],
    "tell": ["tells", "told", "telling"],
    "become": ["becomes", "became", "becoming"],
    "show": ["shows", "showed", "shown", "showing"],
    "leave": ["leaves", "left", "leaving"],
    "feel": ["feels", "felt", "feeling"],
    "put": ["puts", "putting"],
    "bring": ["brings", "brought", "bringing"],
    "begin": ["begins", "began", "begun", "beginning"],
    "keep": ["keeps", "kept", "keeping"],
    "hold": ["holds", "held", "holding"],
    "write": ["writes", "wrote", "written", "writing"],
    "stand": ["stands", "stood", "standing"],
    "hear": ["hears", "heard", "hearing"],
    "let": ["lets", "letting"],
    "mean": ["means", "meant", "meaning"],
    "set": ["sets", "setting"],
    "meet": ["meets", "met", "meeting"],
    "run": ["runs", "ran", "running"],
    "pay": ["pays", "paid", "paying"],
    "sit": ["sits", "sat", "sitting"],
    "speak": ["speaks", "spoke", "spoken", "speaking"],
    "lie": ["lies", "lay", "lain", "lying"],
    "lead": ["leads", "led", "leading"],
    "read": ["reads", "reading"],
    "grow": ["grows", "grew", "grown", "growing"],
    "lose": ["loses", "lost", "losing"],
    "fall": ["falls", "fell", "fallen", "falling"],
    "send": ["sends", "sent", "sending"],
    "build": ["builds", "built", "building"],
    "understand": ["understands", "understood", "understanding"],
    "draw": ["draws", "drew", "drawn", "drawing"],
    "break": ["breaks", "broke", "broken", "breaking"],
    "spend": ["spends", "spent", "spending"],
    "cut": ["cuts", "cutting"],
    "rise": ["rises", "rose", "risen", "rising"],
    "drive": ["drives", "drove", "driven", "driving"],
    "buy": ["buys", "bought", "buying"],
    "wear": ["wears", "wore", "worn", "wearing"],
    "choose": ["chooses", "chose", "chosen", "choosing"],
    "eat": ["eats", "ate", "eaten", "eating"],
    "drink": ["drinks", "drank", "drunk", "drinking"],
    "sing": ["sings", "sang", "sung", "singing"],
    "swim": ["swims", "swam", "swum", "swimming"],
    "fly": ["flies", "flew", "flown", "flying"],
}


def normalize(text: str) -> str:
    text = text.strip().lower().replace("’", "'")
    text = re.sub(r"^[^a-z0-9]+|[^a-z0-9']+$", "", text)
    text = re.sub(r"\s+", " ", text)
    return text


def parse_words(path: str | Path) -> list[str]:
    text = Path(path).read_text(encoding="utf-8")
    raw: list[str] = []
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        parts = re.split(r"[,;]", line) if ("," in line or ";" in line) else [line]
        for part in parts:
            part = part.strip().strip("`").strip()
            if part:
                raw.append(part)
    seen: set[str] = set()
    words: list[str] = []
    for word in raw:
        key = normalize(word)
        if key and key not in seen:
            seen.add(key)
            words.append(word)
    return words


IRREGULAR.update({
    "catch": ["catches", "caught", "catching"],
    "teach": ["teaches", "taught", "teaching"],
    "throw": ["throws", "threw", "thrown", "throwing"],
    "sell": ["sells", "sold", "selling"],
    "win": ["wins", "won", "winning"],
    "sleep": ["sleeps", "slept", "sleeping"],
    "fight": ["fights", "fought", "fighting"],
    "buy": ["buys", "bought", "buying"],
    "spend": ["spends", "spent", "spending"],
    "send": ["sends", "sent", "sending"],
    "build": ["builds", "built", "building"],
    "break": ["breaks", "broke", "broken", "breaking"],
    "choose": ["chooses", "chose", "chosen", "choosing"],
    "drive": ["drives", "drove", "driven", "driving"],
    "eat": ["eats", "ate", "eaten", "eating"],
    "fall": ["falls", "fell", "fallen", "falling"],
    "forget": ["forgets", "forgot", "forgotten", "forgetting"],
    "hit": ["hits", "hitting"],
    "hurt": ["hurts", "hurting"],
    "quit": ["quits", "quitting"],
    "shut": ["shuts", "shutting"],
    "cost": ["costs", "costing"],
    "cut": ["cuts", "cutting"],
})


def _plural(word: str) -> list[str]:
    out: list[str] = []
    if word.endswith(("s", "x", "z", "ch", "sh")):
        out.append(word + "es")
    elif len(word) > 1 and word.endswith("y") and word[-2] not in "aeiou":
        out.append(word[:-1] + "ies")
    elif word.endswith(("f", "fe")):
        out.append(re.sub(r"fe?$", "ves", word))
        out.append(word + "s")
    else:
        out.append(word + "s")
    return out


def _vowel_groups(word: str) -> int:
    return len(re.findall(r"[aeiouy]+", word))


def _past(word: str) -> list[str]:
    out: list[str] = []
    if word.endswith("e"):
        out.append(word + "d")
    elif len(word) > 1 and word.endswith("y") and word[-2] not in "aeiou":
        out.append(word[:-1] + "ied")
    elif (
        len(word) >= 3
        and _vowel_groups(word) == 1
        and word[-1] not in "aeiouwxy"
        and word[-2] in "aeiou"
        and word[-3] not in "aeiou"
    ):
        out.append(word + word[-1] + "ed")
    else:
        out.append(word + "ed")
    return out


def _ing(word: str) -> list[str]:
    out: list[str] = []
    if word.endswith("ie"):
        out.append(word[:-2] + "ying")
    elif word.endswith("e") and not word.endswith("ee"):
        out.append(word[:-1] + "ing")
    elif (
        len(word) >= 3
        and _vowel_groups(word) == 1
        and word[-1] not in "aeiouwxy"
        and word[-2] in "aeiou"
        and word[-3] not in "aeiou"
    ):
        out.append(word + word[-1] + "ing")
    else:
        out.append(word + "ing")
    return out


def _comparative(word: str) -> list[str]:
    out: list[str] = []
    if word.endswith("e"):
        out.extend([word + "r", word + "st"])
    elif len(word) > 1 and word.endswith("y") and word[-2] not in "aeiou":
        out.extend([word[:-1] + "ier", word[:-1] + "iest"])
    elif (
        len(word) >= 3
        and _vowel_groups(word) == 1
        and word[-1] not in "aeiouwxy"
        and word[-2] in "aeiou"
        and word[-3] not in "aeiou"
    ):
        out.extend([word + word[-1] + "er", word + word[-1] + "est"])
    else:
        out.extend([word + "er", word + "est"])
    return out


def variants(word: str, allow_comparative: bool = False, extra_forms: list[str] | None = None) -> list[str]:
    base = normalize(word)
    if not base:
        return []
    if " " in base or "-" in base:
        return [base]
    out = {base}
    out.update(IRREGULAR.get(base, []))
    out.update(_plural(base))
    out.update(_past(base))
    out.update(_ing(base))
    if allow_comparative:
        out.update(_comparative(base))
    if extra_forms:
        out.update(normalize(form) for form in extra_forms if normalize(form))
    return sorted(out, key=lambda x: (len(x), x))


def _pattern(phrase: str) -> re.Pattern[str]:
    parts = [p for p in re.split(r"[\s\-]+", phrase) if p]
    body = r"[\s\-]+".join(re.escape(p) for p in parts)
    return re.compile(rf"(?<![A-Za-z]){body}(?![A-Za-z])", re.IGNORECASE)


def find_matches(text: str, word: str, allow_comparative: bool = False, extra_forms: list[str] | None = None) -> list[tuple[int, int, str]]:
    text = text.replace("’", "'")
    matches: list[tuple[int, int, str]] = []
    for variant in variants(word, allow_comparative, extra_forms):
        for m in _pattern(variant).finditer(text):
            matches.append((m.start(), m.end(), m.group(0)))
    matches.sort(key=lambda x: (x[0], -(x[1] - x[0])))
    kept: list[tuple[int, int, str]] = []
    for m in matches:
        if any(not (m[1] <= k[0] or m[0] >= k[1]) for k in kept):
            continue
        kept.append(m)
    return kept


def extract_body(session_text: str) -> str:
    marker = "**正文：**"
    if marker not in session_text:
        return session_text
    chunks = []
    for rest in session_text.split(marker)[1:]:
        ends = []
        for end_marker in [
            "\n---",
            "**中文翻译：**",
            "**微型语境：**",
            "**覆盖表：**",
            "**学习任务：**",
        ]:
            pos = rest.find(end_marker)
            if pos != -1:
                ends.append(pos)
        chunks.append(rest[: min(ends)].strip() if ends else rest.strip())
    return "\n\n".join(chunks)


def extract_micro_context(session_text: str) -> str:
    marker = "**微型语境：**"
    if marker not in session_text:
        return ""
    chunks = []
    for rest in session_text.split(marker)[1:]:
        ends = []
        for end_marker in ["\n---", "\n**", "\n## "]:
            pos = rest.find(end_marker)
            if pos != -1:
                ends.append(pos)
        chunks.append(rest[: min(ends)].strip() if ends else rest.strip())
    return "\n\n".join(chunks)


def extract_practice_text(session_text: str) -> str:
    """Only the parts that require the learner to produce a target.

    Cloze/recall answers and the output word list count. Correction prompts,
    correction answers, and the output model answer do not: a target appearing
    as a prop or in a model answer is not retrieval.
    """
    if "**学习任务：**" not in session_text:
        return ""
    chunks: list[str] = []
    for rest in session_text.split("**学习任务：**")[1:]:
        task = rest.split("**答案：**", 1)[0]
        for output in re.finditer(r"(?m)^(?:###\s*)?3\.\s*输出[^\n]*", task):
            end = len(task)
            for marker in ("\n###", "**答案：**"):
                pos = task.find(marker, output.end())
                if pos != -1:
                    end = min(end, pos)
            section = task[output.start():end]
            chunks.extend(re.findall(r"`([^`]+)`", section))
    for rest in session_text.split("**答案：**")[1:]:
        answers = re.split(r"\n\*\*|\n## ", rest, maxsplit=1)[0]
        for label in ("完形", "回忆"):
            match = re.search(rf"- {label}：(.*?)(?=\n- [^\n]+：|\Z)", answers, re.S)
            if match:
                chunks.append(match.group(1))
    return "\n".join(chunks)


def practice_gaps(
    words: list[str],
    practice_text: str,
    pos_map: dict[str, str] | None = None,
    form_map: dict[str, set[str]] | None = None,
) -> tuple[list[str], list[str]]:
    """Return (missing from practice, only present inside a longer target phrase)."""
    if not practice_text:
        return list(words), []
    pos_map = pos_map or {}
    form_map = form_map or {}
    all_matches = {
        word: find_matches(
            practice_text,
            word,
            allows_comparative(pos_map.get(normalize(word), "")),
            sorted(form_map.get(normalize(word), set())),
        )
        for word in words
    }
    missing = [word for word in words if not all_matches[word]]
    phrase_only: list[str] = []
    for word in words:
        matches = all_matches[word]
        if not matches:
            continue
        inside = 0
        for start, end, _ in matches:
            contained = False
            for other in words:
                if other == word:
                    continue
                for other_start, other_end, _ in all_matches[other]:
                    if (
                        (other_end - other_start) > (end - start)
                        and other_start <= start
                        and end <= other_end
                    ):
                        contained = True
                        break
                if contained:
                    break
            if contained:
                inside += 1
        if inside == len(matches):
            phrase_only.append(word)
    return missing, phrase_only


def extract_table_rows(session_text: str, heading: str) -> list[list[str]]:
    if heading not in session_text:
        return []
    rows: list[list[str]] = []
    for section in session_text.split(heading)[1:]:
        section = re.split(r"\n\*\*|\n## ", section, maxsplit=1)[0]
        for line in section.splitlines():
            line = line.strip()
            if not line.startswith("|"):
                continue
            cells = [c.strip() for c in line.strip("|").split("|")]
            if not cells or all(re.fullmatch(r":?-+:?", c) for c in cells):
                continue
            rows.append(cells)
    return rows


def extract_recycled_words(session_text: str, current_words: list[str]) -> list[str]:
    """Read the first column of the `**跨集复现：**` table, minus current targets."""
    rows = extract_table_rows(session_text, "**跨集复现：**")
    current = {normalize(w) for w in current_words}
    out: list[str] = []
    seen: set[str] = set()
    for row in rows[1:]:  # rows[0] is the table header
        if not row:
            continue
        word = row[0].strip()
        key = normalize(word)
        if not key or key in current or key in seen:
            continue
        seen.add(key)
        out.append(word)
    return out


def numbered_questions(task_block: str, label: str) -> list[str]:
    match = re.search(
        rf"(?ms)^###\s*\d+\.\s*{label}.*?\n(.*?)(?=^###\s|\Z)", task_block
    )
    if not match:
        return []
    return re.findall(r"(?m)^\s*(\d+)\.\s", match.group(1))


def numbered_item_texts(task_block: str, label: str) -> dict[str, str]:
    match = re.search(
        rf"(?ms)^###\s*\d+\.\s*{label}.*?\n(.*?)(?=^###\s|\Z)", task_block
    )
    if not match:
        return {}
    out: dict[str, str] = {}
    for item in re.finditer(r"(?m)^\s*(\d+)\.\s*(.*)$", match.group(1)):
        out[item.group(1)] = item.group(2).strip()
    return out


def numbered_answers(answers_block: str, label: str) -> list[str]:
    match = re.search(rf"- {label}：(.*?)(?=\n- [^\n]+：|\Z)", answers_block, re.S)
    if not match:
        return []
    return re.findall(r"(?:^|\s)(\d+)\.\s*", match.group(1))


def numbered_answer_texts(answers_block: str, label: str) -> list[str]:
    match = re.search(rf"- {label}：(.*?)(?=\n- [^\n]+：|\Z)", answers_block, re.S)
    if not match:
        return []
    parts = re.split(r"(?:^|\s)\d+\.\s*", match.group(1))
    return [part.strip(" .;") for part in parts if part.strip(" .;")]


def valid_answer_text(
    text: str,
    words: list[str],
    form_map: dict[str, set[str]],
    extra_words: list[str] | None = None,
) -> bool:
    key = normalize(text)
    if not key:
        return False
    allowed = list(words) + list(extra_words or [])
    if key in {normalize(word) for word in allowed}:
        return True
    return any(key in form_map.get(normalize(word), set()) for word in allowed)


def output_shape(task_block: str) -> tuple[list[str], int, int, int]:
    match = re.search(
        r"(?ms)^###\s*\d+\.\s*输出.*?\n(.*?)(?=^###\s|\Z)", task_block
    )
    if not match:
        return [], 0, 0, 0
    section = match.group(1)
    quoted = re.findall(r"`([^`]+)`", section)
    candidate = max(quoted, key=lambda value: (value.count(","), len(value))) if quoted else ""
    words = [part.strip() for part in candidate.split(",") if part.strip()]
    stated = re.search(r"用下面\s*(\d+)\s*(?:[–\-~到至]\s*(\d+))?\s*个词", section)
    if stated:
        low = int(stated.group(1))
        high = int(stated.group(2) or stated.group(1))
    else:
        low, high = 3, 5
    return words, low, high, len(words)


def extract_pos_map(session_text: str) -> dict[str, str]:
    rows = extract_table_rows(session_text, "## 单词总表")
    out: dict[str, str] = {}
    for row in rows[1:]:
        if len(row) >= 2:
            key = normalize(row[0])
            if key:
                out[key] = row[1].strip()
    return out


def allows_comparative(pos: str) -> bool:
    value = pos.lower()
    return "adj" in value or "形容词" in value


def analyze(
    words: list[str],
    body: str,
    session_text: str | None = None,
    micro_context: str = "",
    min_density: float = 0.03,
    max_density: float = 0.06,
    recycled: list[str] | None = None,
    require_practice: bool = False,
) -> dict[str, Any]:
    tokens = WORD_RE.findall(body)
    total_words = len(tokens)
    coverage_text = body + "\n" + micro_context
    pos_map: dict[str, str] = {}
    form_map: dict[str, set[str]] = {}
    rows: list[list[str]] = []
    adjust_rows: list[list[str]] = []
    if session_text is not None:
        pos_map = extract_pos_map(session_text)
        rows = extract_table_rows(session_text, "**覆盖表：**")
        for row in rows[1:]:
            if len(row) >= 2:
                key = normalize(row[0])
                if key:
                    form_map.setdefault(key, set()).add(normalize(row[1]))
        adjust_rows = extract_table_rows(session_text, "## 形式调整说明")
        for row in adjust_rows[1:]:
            if len(row) >= 2:
                key = normalize(row[0])
                if key:
                    form_map.setdefault(key, set()).add(normalize(row[1]))
    if session_text is not None and not recycled:
        recycled = extract_recycled_words(session_text, words)
    recycled = recycled or []
    form_invalid: list[str] = []
    for key, forms in form_map.items():
        word = next((value for value in words if normalize(value) == key), None)
        if word is None:
            continue
        allowed = set(variants(word, allows_comparative(pos_map.get(key, ""))))
        for form in forms:
            if form and form not in allowed:
                form_invalid.append(f"{word}->{form}")
    results: list[dict[str, Any]] = []
    total_target_occurrences = 0
    total_target_tokens = 0

    for word in words:
        allow_comparative = allows_comparative(pos_map.get(normalize(word), ""))
        extra_forms = sorted(form_map.get(normalize(word), set()))
        body_matches = find_matches(body, word, allow_comparative, extra_forms)
        coverage_matches = find_matches(coverage_text, word, allow_comparative, extra_forms)
        token_count = sum(len(match[2].split()) for match in body_matches)
        total_target_occurrences += len(body_matches)
        total_target_tokens += token_count
        forms = sorted({m[2] for m in coverage_matches})
        exact = any(normalize(m[2]) == normalize(word) for m in coverage_matches)
        results.append(
            {
                "word": word,
                "count": len(coverage_matches),
                "body_count": len(body_matches),
                "token_count": token_count,
                "in_micro_context": bool(coverage_matches) and not body_matches,
                "forms": forms,
                "exact": exact,
                "form_changed": bool(coverage_matches) and not exact,
            }
        )

    recycled = recycled or []
    current_keys = {normalize(w) for w in words}
    recycled_results: list[dict[str, Any]] = []
    recycled_occurrences = 0
    recycled_tokens = 0
    for word in recycled:
        key = normalize(word)
        if not key or key in current_keys:
            continue
        body_matches = find_matches(body, word)
        recycled_occurrences += len(body_matches)
        recycled_tokens += sum(len(match[2].split()) for match in body_matches)
        recycled_results.append({"word": word, "body_count": len(body_matches)})
    recycled_missing = [r["word"] for r in recycled_results if r["body_count"] == 0]

    density = (total_target_tokens / total_words) if total_words else 0.0
    density_with_recycled = (
        (total_target_tokens + recycled_tokens) / total_words
        if total_words
        else 0.0
    )
    missing = [r["word"] for r in results if r["count"] == 0]
    form_changed = [r["word"] for r in results if r["form_changed"]]
    coverage = (len(words) - len(missing)) / len(words) if words else 0.0

    structure_missing: list[str] = []
    table_missing: list[str] = []
    form_unlogged: list[str] = []
    practice_missing: list[str] = []
    practice_phrase_only: list[str] = []
    practice_answer_mismatch: list[str] = []
    practice_answer_invalid: list[str] = []
    practice_bad_items: list[str] = []
    practice_output_count: list[str] = []
    practice_output_duplicate: list[str] = []
    practice_output_unknown: list[str] = []
    if session_text is not None:
        practice_text = extract_practice_text(session_text)
        practice_missing, practice_phrase_only = practice_gaps(words, practice_text, pos_map, form_map)
        for rest in session_text.split("**学习任务：**")[1:]:
            task = rest.split("**答案：**", 1)[0]
            answers = rest.split("**答案：**", 1)[1] if "**答案：**" in rest else ""
            answers = re.split(r"\n\*\*|\n## ", answers, maxsplit=1)[0]
            for label in ("完形", "回忆"):
                questions = numbered_questions(task, label)
                answer_numbers = numbered_answers(answers, label)
                item_texts = numbered_item_texts(task, label)
                if not questions:
                    practice_answer_mismatch.append(f"{label}: missing task")
                elif questions != answer_numbers:
                    practice_answer_mismatch.append(
                        f"{label}: questions {questions or 'none'} / answers {answer_numbers or 'none'}"
                    )
                for question_number in questions:
                    item_text = item_texts.get(question_number, "")
                    if label == "完形":
                        if not re.search(r"_{3,}", item_text):
                            practice_bad_items.append(f"完形 {question_number}: missing blank")
                        elif len(re.findall(r"[A-Za-z]+", re.sub(r"_{3,}", " ", item_text))) < 3:
                            practice_bad_items.append(f"完形 {question_number}: too little context")
                    else:
                        context = re.sub(r"_{3,}", "", item_text).strip(" .;→")
                        if len(context) < 2:
                            practice_bad_items.append(f"回忆 {question_number}: missing context")
                for answer_text in numbered_answer_texts(answers, label):
                    if not valid_answer_text(answer_text, words, form_map, recycled):
                        practice_answer_invalid.append(f"{label}: {answer_text}")
            output_words, low, high, actual = output_shape(task)
            if not output_words:
                practice_output_count.append("output task missing or has no word list")
            elif actual < 3 or actual > 5 or not (low <= actual <= high):
                practice_output_count.append(
                    f"output has {actual} words; allowed 3-5 (stated {low}-{high})"
                )
            output_keys = [normalize(word) for word in output_words]
            # Tiny two-target fixtures need a repeated word to reach the
            # documented 3-word output minimum; for normal sessions duplicates
            # are not a useful retrieval task.
            if len({normalize(word) for word in words}) >= 3 and len(output_keys) != len(set(output_keys)):
                practice_output_duplicate.append("output word list contains duplicates")
            known_output = {normalize(word) for word in list(words) + list(recycled)}
            for forms in form_map.values():
                known_output.update(forms)
            for output_word in output_words:
                if normalize(output_word) not in known_output:
                    practice_output_unknown.append(output_word)
        structure_missing = [s for s in REQUIRED_SECTIONS if s not in session_text]
        if require_practice and "**复习记录：**" not in session_text:
            structure_missing.append("**复习记录：**")
        table_words = {normalize(row[0]) for row in rows if row and row[0]}
        table_missing = [w for w in words if normalize(w) not in table_words]

        if form_changed:
            logged = {normalize(row[0]) for row in adjust_rows if row and row[0]}
            form_unlogged = [w for w in form_changed if normalize(w) not in logged]

    density_ok = min_density <= density <= max_density if total_words else False
    practice_ok = (
        not practice_missing
        and not practice_phrase_only
        and not practice_answer_mismatch
        and not practice_answer_invalid
        and not practice_bad_items
        and not practice_output_count
        and not practice_output_duplicate
        and not practice_output_unknown
    )
    passed = (
        not missing
        and density_ok
        and not structure_missing
        and not table_missing
        and not form_unlogged
        and not form_invalid
        and not recycled_missing
        and (practice_ok if require_practice else True)
    )

    return {
        "pass": passed,
        "coverage": round(coverage, 4),
        "coverage_count": f"{len(words) - len(missing)}/{len(words)}",
        "density": round(density, 4),
        "density_range": [min_density, max_density],
        "total_words": total_words,
        "target_occurrences": total_target_occurrences,
        "target_tokens": total_target_tokens,
        "density_with_recycled": round(density_with_recycled, 4),
        "recycled": recycled_results,
        "recycled_missing": recycled_missing,
        "recycled_occurrences": recycled_occurrences,
        "recycled_tokens": recycled_tokens,
        "missing": missing,
        "form_changed": form_changed,
        "form_unlogged": form_unlogged,
        "form_invalid": form_invalid,
        "structure_missing": structure_missing,
        "table_missing": table_missing,
        "practice_missing": practice_missing,
        "practice_phrase_only": practice_phrase_only,
        "practice_answer_mismatch": practice_answer_mismatch,
        "practice_answer_invalid": practice_answer_invalid,
        "practice_bad_items": practice_bad_items,
        "practice_output_count": practice_output_count,
        "practice_output_duplicate": practice_output_duplicate,
        "practice_output_unknown": practice_output_unknown,
        "words": results,
    }


def print_human(report: dict[str, Any]) -> None:
    status = "PASS" if report["pass"] else "FAIL"
    print(f"{status}")
    print(
        f"Coverage: {report['coverage_count']} "
        f"({report['coverage'] * 100:.1f}%)"
    )
    lo, hi = report["density_range"]
    print(
        f"Density: {report['density'] * 100:.2f}% "
        f"(target {lo * 100:.1f}%-{hi * 100:.1f}%)"
    )
    print(f"Words: {report['total_words']}; target occurrences: {report['target_occurrences']}; target tokens: {report['target_tokens']}")
    if report["recycled_missing"]:
        print("Recycled words missing from body: " + ", ".join(report["recycled_missing"]))
    recycled_used = [r["word"] for r in report["recycled"] if r["body_count"]]
    if recycled_used:
        print("Recycled: " + ", ".join(recycled_used))
        print(
            f"Density incl. recycled: {report['density_with_recycled'] * 100:.2f}% "
            f"(info only; {report['recycled_occurrences']} occurrence(s))"
        )
    if report["missing"]:
        print("Missing: " + ", ".join(report["missing"]))
    micro = [r["word"] for r in report["words"] if r.get("in_micro_context")]
    if micro:
        print("In micro-context: " + ", ".join(micro))
    if report["form_changed"]:
        print("Form changed: " + ", ".join(report["form_changed"]))
    if report["form_unlogged"]:
        print("Form change not logged: " + ", ".join(report["form_unlogged"]))
    if report["form_invalid"]:
        print("Invalid form mapping: " + ", ".join(report["form_invalid"]))
    if report["structure_missing"]:
        print("Missing sections: " + ", ".join(report["structure_missing"]))
    if report["table_missing"]:
        print("Missing coverage rows: " + ", ".join(report["table_missing"]))
    if report["practice_missing"]:
        print("Practice missing: " + ", ".join(report["practice_missing"]))
    if report["practice_phrase_only"]:
        print("Practice phrase-only: " + ", ".join(report["practice_phrase_only"]))
    if report["practice_bad_items"]:
        print("Practice bad items: " + ", ".join(report["practice_bad_items"]))
    if report["practice_output_duplicate"]:
        print("Practice output duplicate: " + ", ".join(report["practice_output_duplicate"]))
    if report["practice_missing"] or report["practice_phrase_only"]:
        print("Practice gaps (use --require-practice to gate)")
    if report["pass"]:
        print("OK")


def self_test() -> int:
    checks = 0

    assert "ran" in variants("run")
    assert "running" in variants("run")
    checks += 2

    assert "decide" not in variants("decision")
    assert "decisions" in variants("decision")
    checks += 2

    text = "She ran home and was running late."
    matches = find_matches(text, "run")
    assert len(matches) == 2, matches
    checks += 1

    body = "Maya paid the **bill** and left."
    report = analyze(["bill", "receipt"], body, min_density=0.01, max_density=1.0)
    assert report["missing"] == ["receipt"], report
    assert report["coverage"] == 0.5, report
    checks += 2

    session = """
## 第 1 组：Test
**正文：**
Maya paid the **bill**.
---
**中文翻译：**
玛雅付了账单。
**覆盖表：**
| 单词 | 使用形式 | 所在句/段 | 语境义 | 形式调整 |
|---|---|---|---|---|
| bill | bill | 第 1 段 | 账单 | 无 |
**学习任务：**
1. ...
"""
    report = analyze(["bill"], extract_body(session), session, min_density=0.01, max_density=1.0)
    assert report["pass"], report
    checks += 1

    recycled_session = """
## 第 2 组：Test
**正文：**
Maya paid the **bill**, fixed the **stain**, and kept the **receipt**.
---
**中文翻译：**
玛雅付了账单，处理了污渍，还留着小票。
**覆盖表：**
| 单词 | 使用形式 | 所在句/段 | 语境义 | 形式调整 |
|---|---|---|---|---|
| bill | bill | 第 1 段 | 账单 | 无 |
| stain | stain | 第 1 段 | 污渍 | 无 |
**跨集复现：**
| 旧词 | 第 1 集场景 | 本集新语境 |
|---|---|---|
| receipt | 小票 | 小票 |
**学习任务：**
1. ...
"""
    recycled = extract_recycled_words(recycled_session, ["bill", "stain"])
    assert recycled == ["receipt"], recycled
    assert extract_recycled_words(recycled_session, ["bill", "stain", "receipt"]) == []
    report = analyze(
        ["bill", "stain"],
        extract_body(recycled_session),
        session_text=recycled_session,
        min_density=0.01,
        max_density=0.2,
        recycled=recycled,
    )
    assert report["pass"], report
    assert report["recycled_occurrences"] == 1, report
    assert report["density_with_recycled"] > 0.2 > report["density"], report
    checks += 5

    practice_session = """
## 第 1 组：Test
**正文：**
She wandered through the **laid-back ancient town** and felt **laid-back**.
---
**中文翻译：**
她漫步在悠闲的古镇里，感到很放松。
**覆盖表：**
| 单词 | 使用形式 | 所在句/段 | 语境义 | 形式调整 |
|---|---|---|---|---|
| laid-back ancient town | laid-back ancient town | 第 1 段 | 悠闲的古镇 | 无 |
| laid-back | laid-back | 第 1 段 | 悠闲的 | 无 |
**学习任务：**
1. 完形：She loved the ____ ancient town.
2. 回忆：用 laid-back ancient town 写一句。
**答案：**
- 完形：laid-back ancient town
- 回忆：laid-back ancient town
**复习记录：**
| Day | 日期 | 任务 | 完成 |
"""
    missing, phrase_only = practice_gaps(
        ["laid-back ancient town", "laid-back"], extract_practice_text(practice_session)
    )
    assert missing == [], missing
    assert phrase_only == ["laid-back"], phrase_only
    report = analyze(
        ["laid-back ancient town", "laid-back"],
        extract_body(practice_session),
        session_text=practice_session,
        min_density=0.01,
        max_density=1.0,
        require_practice=True,
    )
    assert not report["pass"], report
    assert report["practice_phrase_only"] == ["laid-back"], report
    checks += 3

    assert practice_gaps(["bill"], "") == (["bill"], [])
    checks += 1

    print(f"self-test: {checks} checks passed")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check vocab-story coverage and density.")
    parser.add_argument("--words", help="word list file, one per line or comma-separated")
    parser.add_argument("--story", help="story-only file")
    parser.add_argument("--session", help="full session card; extracts the body and checks structure")
    parser.add_argument("--min-density", type=float, default=0.03)
    parser.add_argument("--max-density", type=float, default=0.06)
    parser.add_argument(
        "--require-practice",
        action="store_true",
        help="fail when a target is missing from the 学习任务 retrieval tasks",
    )
    parser.add_argument("--json", action="store_true", help="print JSON")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()

    if not args.words or not (args.story or args.session):
        parser.error("--words and one of --story/--session are required")

    words = parse_words(args.words)
    if not words:
        parser.error("word list is empty")

    session_text = None
    micro_context = ""
    if args.session:
        session_text = Path(args.session).read_text(encoding="utf-8")
        body = extract_body(session_text)
        micro_context = extract_micro_context(session_text)
        recycled = extract_recycled_words(session_text, words)
    else:
        body = Path(args.story).read_text(encoding="utf-8")
        recycled = []

    report = analyze(
        words,
        body,
        session_text=session_text,
        micro_context=micro_context,
        min_density=args.min_density,
        max_density=args.max_density,
        recycled=recycled,
        require_practice=args.require_practice,
    )

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print_human(report)

    return 0 if report["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
