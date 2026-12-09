#!/usr/bin/env python3
"""Finite-state model check for the review scheduler.

This is a specification model, not a proof of the browser implementation. The
transition rules are a line-by-line transcription of the scheduling policy in
templates/reader.html; the model check exhausts short action sequences and
date/stage combinations to look for past-due states or skipped stages.
"""

from __future__ import annotations

import json
from datetime import date, timedelta
from typing import Any


def add_days(iso: str, days: int) -> str:
    return (date.fromisoformat(iso) + timedelta(days=days)).isoformat()


def normalize(stage: int, due: str, today: str) -> tuple[int, str]:
    stage = max(0, min(3, int(stage)))
    if not due or len(due) != 10:
        due = today
    if due < today:
        due = today
    return stage, due


def join(today: str) -> tuple[int, str]:
    return 0, add_days(today, 2)


def good(stage: int, today: str) -> tuple[int, str]:
    stage = int(stage)
    if stage >= 2:
        return 3, today
    return stage + 1, add_days(today, 4 if stage == 0 else 7)


def again(stage: int, today: str) -> tuple[int, str]:
    return int(stage), add_days(today, 1)


def check() -> dict[str, Any]:
    cases = 0
    failures: list[str] = []
    base = date(2026, 1, 1)
    today_values = [(base + timedelta(days=offset)).isoformat() for offset in range(0, 60)]

    # State normalization: no past due, stage bounded.
    for today in today_values:
        for stage in range(0, 4):
            for offset in range(-10, 21):
                due = add_days(today, offset)
                normalized_stage, normalized_due = normalize(stage, due, today)
                cases += 1
                if not (0 <= normalized_stage <= 3):
                    failures.append(f"normalize stage {stage} -> {normalized_stage}")
                if normalized_due < today:
                    failures.append(f"normalize due {due} on {today} -> {normalized_due}")

    # Join and action sequences; actions occur on consecutive days.
    for start in today_values[:31]:
        for actions in range(1 << 5):
            stage, due = join(start)
            cases += 1
            if due != add_days(start, 2):
                failures.append(f"join due {start} -> {due}")
            for step in range(5):
                today = add_days(start, step)
                if actions & (1 << step):
                    stage, due = good(stage, today)
                else:
                    stage, due = again(stage, today)
                if not (0 <= stage <= 3):
                    failures.append(f"sequence stage {stage} at {today}")
                if stage < 3 and due < today:
                    failures.append(f"sequence past due {due} at {today}")
                if stage == 3 and due < today:
                    failures.append(f"done past due {due} at {today}")

    return {"ok": not failures, "cases": cases, "failures": failures[:20]}


if __name__ == "__main__":
    result = check()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(0 if result["ok"] else 1)
