#!/usr/bin/env python3
"""Run the verifiable release contract for vocab-story.

This script makes the release standard executable: it runs the deterministic
suite, the public scan, the HTML pipeline on representative sessions, and the
static checks that protect privacy, escaping, and the demo.

It never calls a model. Usage:
    python3 scripts/verify_release.py
    python3 scripts/verify_release.py --json
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable


def run(command: list[str], timeout: int = 180) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def add(checks: list[dict[str, Any]], name: str, ok: bool, detail: str = "") -> None:
    checks.append({"name": name, "ok": bool(ok), "detail": detail.strip()})


def check_tests(checks: list[dict[str, Any]]) -> None:
    result = run([PYTHON, "tests/run_tests.py"], timeout=180)
    add(
        checks,
        "unit-and-session-tests",
        result.returncode == 0,
        (result.stdout + result.stderr).strip().splitlines()[-1] if result.stdout or result.stderr else "",
    )


def check_public(checks: list[dict[str, Any]]) -> None:
    result = run([PYTHON, "scripts/check_public.py"], timeout=120)
    add(
        checks,
        "public-scan",
        result.returncode == 0,
        (result.stdout + result.stderr).strip().splitlines()[-1] if result.stdout or result.stderr else "",
    )


def check_frontmatter(checks: list[dict[str, Any]]) -> None:
    result = run([PYTHON, "scripts/check_frontmatter.py"], timeout=30)
    add(
        checks,
        "frontmatter-valid",
        result.returncode == 0,
        (result.stdout + result.stderr).strip()[-300:],
    )


def check_js(checks: list[dict[str, Any]]) -> None:
    result = run([PYTHON, "scripts/check_js.py"], timeout=60)
    add(
        checks,
        "inline-js-syntax",
        result.returncode == 0,
        (result.stdout + result.stderr).strip()[-300:],
    )


def check_pipeline(
    checks: list[dict[str, Any]],
    name: str,
    session: str,
    out_name: str,
    words: str | None = None,
    ipa: str | None = None,
    title: str | None = None,
) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        command = [
            PYTHON,
            "scripts/pipeline.py",
            "--session",
            session,
            "--out",
            str(Path(tmp) / out_name),
        ]
        if words:
            command.extend(["--words", words])
        if ipa:
            command.extend(["--ipa", ipa])
        if title:
            command.extend(["--title", title])
        result = run(command, timeout=120)
        detail = ""
        try:
            payload = json.loads(result.stdout)
            detail = (
                f"coverage={payload.get('coverage', {}).get('coverage')} "
                f"density={payload.get('coverage', {}).get('density')} "
                f"ok={payload.get('ok')}"
            )
            ok = result.returncode == 0 and bool(payload.get("ok"))
        except json.JSONDecodeError:
            ok = False
            detail = (result.stdout + result.stderr).strip()[-300:]
        add(checks, name, ok, detail)


def check_version(checks: list[dict[str, Any]]) -> None:
    skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    skill_match = re.search(r"^\s+version:\s*[\"']?(\d+\.\d+\.\d+)", skill, re.M)
    readme_match = re.search(r"版本：\*\*v(\d+\.\d+\.\d+)", readme)
    changelog_match = re.search(r"^## v(\d+\.\d+\.\d+)", changelog, re.M)
    versions = {
        "SKILL.md": skill_match.group(1) if skill_match else "",
        "README.md": readme_match.group(1) if readme_match else "",
        "CHANGELOG.md": changelog_match.group(1) if changelog_match else "",
    }
    ok = bool(all(versions.values())) and len(set(versions.values())) == 1
    add(checks, "release-version-consistency", ok, json.dumps(versions, ensure_ascii=False))


def check_demo_fresh(checks: list[dict[str, Any]]) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "demo.html"
        result = run(
            [
                PYTHON,
                "scripts/pipeline.py",
                "--session",
                "tests/real/current-daily-10.md",
                "--words",
                "tests/cases/daily-10.txt",
                "--out",
                str(out),
                "--ipa",
                "docs/demo.ipa.json",
                "--title",
                "Daily 10 · 日常 10 词",
            ],
            timeout=120,
        )
        same = result.returncode == 0 and out.exists() and out.read_bytes() == (ROOT / "docs/demo.html").read_bytes()
        add(
            checks,
            "demo-byte-identical",
            same,
            "docs/demo.html matches a fresh build" if same else "docs/demo.html is stale or the build failed",
        )


def check_static(checks: list[dict[str, Any]]) -> None:
    required = [
        "QUALITY.md",
        "EXCELLENCE.md",
        "docs/demo.html",
        "docs/index.html",
        "docs/robots.txt",
        "docs/semantic-review.md",
        "docs/demo.ipa.json",
        "docs/efficacy-protocol.md",
        "docs/privacy.md",
        "docs/accessibility.md",
        "tests/real/current-daily-10.md",
        ".github/workflows/pages.yml",
        "templates/reader.html",
        "scripts/build_html.py",
        "scripts/check_frontmatter.py",
        "scripts/check_js.py",
        "scripts/fuzz_contract.py",
        "scripts/model_review.py",
        "scripts/check_consistency.py",
        "scripts/make_study_pack.py",
        "docs/review-state-machine.md",
    ]
    missing = [path for path in required if not (ROOT / path).exists()]
    add(checks, "required-public-files", not missing, "missing: " + ", ".join(missing) if missing else "")

    template = (ROOT / "templates/reader.html").read_text(encoding="utf-8")
    demo = (ROOT / "docs/demo.html").read_text(encoding="utf-8")
    add(
        checks,
        "review-storage-is-local",
        "window.name" not in template and "window.name" not in demo,
        "review state must not use window.name",
    )
    add(
        checks,
        "per-session-review-queue",
        "vocab-story-review-v2:" in template and "vocab-story-review-v2:" in demo,
        "per-session localStorage key",
    )
    add(
        checks,
        "review-calendar-export",
        "rq-ics" in template and "rq-ics" in demo,
        "ICS export control",
    )
    add(
        checks,
        "cloze-word-bank",
        "cloze-bank" in demo,
        "cloze exercises name the allowed word bank",
    )
    add(
        checks,
        "demo-is-current",
        "const TARGET_COUNT = 10" in demo and "Daily 10 · 日常 10 词" in demo,
        "demo built from tests/real/current-daily-10.md",
    )
    add(
        checks,
        "privacy-cache-control",
        "cache-clear" in template and "cache-clear" in demo,
        "user can clear the local dictionary cache",
    )
    add(
        checks,
        "accessibility-meta-and-labels",
        'name="description"' in demo and 'aria-label="A− 缩小字号"' in demo and 'aria-label="A+ 放大字号"' in demo,
        "meta description and visible/accessible label match",
    )

    quality = (ROOT / "QUALITY.md").read_text(encoding="utf-8")
    add(
        checks,
        "release-contract-present",
        "可验证发布标准" in quality and "证据等级" in quality,
        "QUALITY.md defines properties and evidence levels",
    )
    review = (ROOT / "docs/semantic-review.md").read_text(encoding="utf-8")
    add(
        checks,
        "semantic-review-artifact",
        "AI-adjudicated PASS" in review and "Blockers: none" in review and "Majors: none" in review,
        "semantic review records no blockers/majors",
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify the vocab-story release contract.")
    parser.add_argument("--json", action="store_true", help="print machine-readable JSON")
    args = parser.parse_args(argv)

    checks: list[dict[str, Any]] = []
    check_tests(checks)
    check_public(checks)
    check_frontmatter(checks)
    check_js(checks)
    fuzz = run([PYTHON, "scripts/fuzz_contract.py", "--all-ascii"], timeout=120)
    add(checks, "html-escaping-fuzz", fuzz.returncode == 0, fuzz.stdout.strip()[-200:])
    model = run([PYTHON, "scripts/model_review.py"], timeout=60)
    add(checks, "review-state-model", model.returncode == 0, model.stdout.strip()[-200:])
    consistency_current = run(
        [
            PYTHON,
            "scripts/check_consistency.py",
            "tests/real/current-daily-10.md",
        ],
        timeout=60,
    )
    add(
        checks,
        "session-consistency-current",
        consistency_current.returncode == 0,
        consistency_current.stdout.strip()[-200:],
    )
    consistency_history = run(
        [
            PYTHON,
            "scripts/check_consistency.py",
            "tests/fixtures/daily-10-session.md",
            "tests/real/v3-business-10.md",
            "tests/real/v3-daily-10.md",
            "tests/real/v3-errors-8.md",
            "tests/real/v3-hard-8.md",
            "tests/real/v3-mixed-12-ep2.md",
            "tests/real/v3-polysemy-8.md",
            "tests/real/v3-unrelated-8.md",
        ],
        timeout=60,
    )
    add(
        checks,
        "session-consistency-history",
        consistency_history.returncode == 0,
        consistency_history.stdout.strip()[-200:],
    )
    check_pipeline(
        checks,
        "pipeline-current",
        "tests/real/current-daily-10.md",
        "current.html",
        "tests/cases/daily-10.txt",
        "docs/demo.ipa.json",
        "Daily 10 · 日常 10 词",
    )
    check_pipeline(
        checks,
        "pipeline-daily-fixture",
        "tests/fixtures/daily-10-session.md",
        "daily.html",
        "tests/cases/daily-10.txt",
    )
    check_pipeline(
        checks,
        "pipeline-mixed-no-words",
        "tests/real/v3-mixed-12-ep2.md",
        "mixed.html",
    )
    check_static(checks)
    check_demo_fresh(checks)
    check_version(checks)

    ok = all(item["ok"] for item in checks)
    if args.json:
        print(json.dumps({"ok": ok, "checks": checks}, ensure_ascii=False, indent=2))
    else:
        print("PASS" if ok else "FAIL")
        for item in checks:
            print(f"[{'ok' if item['ok'] else 'FAIL'}] {item['name']}: {item['detail']}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
