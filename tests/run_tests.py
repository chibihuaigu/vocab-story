#!/usr/bin/env python3
"""Smoke tests for the vocab-story skill.

Run:
    python3 tests/run_tests.py
"""

from __future__ import annotations

import importlib.util
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import build_html as bh  # noqa: E402
import check_coverage as cc  # noqa: E402
import export_anki as ea  # noqa: E402
import pipeline  # noqa: E402


def load_module(path: Path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_self_test() -> None:
    assert cc.self_test() == 0


def test_daily_fixture_passes() -> None:
    words = cc.parse_words(ROOT / "tests/cases/daily-10.txt")
    session = (ROOT / "tests/fixtures/daily-10-session.md").read_text(encoding="utf-8")
    report = cc.analyze(words, cc.extract_body(session), session)
    assert report["pass"], report
    assert report["coverage"] == 1.0
    assert 0.03 <= report["density"] <= 0.06, report["density"]


def test_bad_fixture_fails() -> None:
    words = cc.parse_words(ROOT / "tests/cases/daily-10.txt")
    session = (ROOT / "tests/fixtures/bad-session.md").read_text(encoding="utf-8")
    report = cc.analyze(words, cc.extract_body(session), session)
    assert not report["pass"], report
    assert "borrow" in report["missing"]
    assert "**覆盖表：**" in report["structure_missing"]
    assert report["table_missing"]


def test_form_change_must_be_logged() -> None:
    words = ["run"]
    session = """
## 第 1 组：Test
**正文：**
She **ran** home.
---
**中文翻译：**
她跑回家了。
**覆盖表：**
| 单词 | 使用形式 | 所在句/段 | 语境义 | 形式调整 |
|---|---|---|---|---|
| run | ran | 第 1 段 | 跑 | 过去式 |
**学习任务：**
1. ...
"""
    report = cc.analyze(words, cc.extract_body(session), session, min_density=0.01, max_density=1.0)
    assert not report["pass"], report
    assert report["form_unlogged"] == ["run"], report


def test_micro_context_counts_for_coverage() -> None:
    words = ["commute", "serendipity"]
    session = """
## 第 1 组：Test
**正文：**
Maya had a **commute**.
---
**中文翻译：**
玛雅有一段通勤。
**微型语境：**
- serendipity: It was pure **serendipity** that they met.
**覆盖表：**
| 单词 | 使用形式 | 所在句/段 | 语境义 | 形式调整 |
|---|---|---|---|---|
| commute | commute | 第 1 段 | 通勤 | 无 |
| serendipity | serendipity | 微型语境 | 意外的好运 | 无 |
**学习任务：**
1. ...
"""
    body = cc.extract_body(session)
    micro = cc.extract_micro_context(session)
    report = cc.analyze(
        words,
        body,
        session_text=session,
        micro_context=micro,
        min_density=0.01,
        max_density=1.0,
    )
    assert report["pass"], report
    assert report["coverage"] == 1.0
    assert report["words"][1]["in_micro_context"] is True, report["words"][1]


def test_recycled_density_is_reported() -> None:
    words = ["bill", "stain"]
    session = """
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
    recycled = cc.extract_recycled_words(session, words)
    assert recycled == ["receipt"], recycled
    report = cc.analyze(
        words,
        cc.extract_body(session),
        session_text=session,
        min_density=0.01,
        max_density=0.2,
        recycled=recycled,
    )
    assert report["recycled_occurrences"] == 1, report
    assert report["density_with_recycled"] > 0.2 > report["density"], report
    assert report["pass"], report


def test_parse_words_with_gloss() -> None:
    words = cc.parse_words(ROOT / "tests/cases/errors-8.txt")
    normalized = [cc.normalize(w) for w in words]
    assert normalized == [
        "recieve",
        "enviroment",
        "prejudice",
        "bank",
        "available",
        "coastline",
        "laid-back ancient town",
        "make a decision",
    ], normalized

    session = """
## 第 1 组：Test
**正文：**
The **coastline** is long.
---
**中文翻译：**
海岸线很长。
**覆盖表：**
| 单词 | 使用形式 | 所在句/段 | 语境义 | 形式调整 |
|---|---|---|---|---|
| coastline | coastline | 第 1 段 | 海岸线 | 无 |
**学习任务：**
1. ...
"""
    report = cc.analyze(
        ["coastline | 海岸线"],
        cc.extract_body(session),
        session_text=session,
        min_density=0.01,
        max_density=1.0,
    )
    assert report["pass"], report


def test_polysemy_two_rows() -> None:
    words = ["bank", "coastline"]
    session = """
## 第 1 组：Test
**正文：**
We walked along the **coastline** and sat on the **bank** of the river. Later, I went to the **bank** to change money.
---
**中文翻译：**
我们沿着海岸线走，坐在河岸上。后来我去银行换钱。
**覆盖表：**
| 单词 | 使用形式 | 所在句/段 | 语境义 | 形式调整 |
|---|---|---|---|---|
| bank | bank | 第 1 段第 1 句 | 河岸 | 无 |
| bank | bank | 第 1 段第 2 句 | 银行 | 无 |
| coastline | coastline | 第 1 段第 1 句 | 海岸线 | 无 |
**学习任务：**
1. ...
"""
    report = cc.analyze(
        words,
        cc.extract_body(session),
        session_text=session,
        min_density=0.01,
        max_density=1.0,
    )
    assert report["pass"], report
    assert report["words"][0]["body_count"] == 2, report["words"][0]
    rows = cc.extract_table_rows(session, "**覆盖表：**")
    bank_rows = [row for row in rows if cc.normalize(row[0]) == "bank"]
    assert len(bank_rows) == 2, bank_rows


def test_new_rules_present() -> None:
    skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    prompt = (ROOT / "references/prompt.md").read_text(encoding="utf-8")
    lite = (ROOT / "references/prompt-lite.md").read_text(encoding="utf-8")
    template = (ROOT / "templates/session-card.md").read_text(encoding="utf-8")
    review = (ROOT / "references/review.md").read_text(encoding="utf-8")
    for text in (skill, prompt, template, review):
        assert "输入检查" in text
    assert "10 is the default, not a quota" in skill
    assert "Non-target words" in skill
    assert "Commonness and currency" in skill
    assert "默认一篇只教一个义项" in prompt
    assert "A 常用" in prompt
    assert "C 不建议" in prompt
    assert "D 待确认" in prompt
    assert "产出目标" in template
    assert "判定" in template
    assert "常用度" in lite
    assert "复习记录" in prompt
    assert "复习记录" in template
    assert "Day 3 = today + 2 days" in skill
    assert "写完自查" in template
    assert "复制给 AI 批改" in prompt
    assert "检索任务" in lite
    assert "写完自查" in lite
    assert "Word-list commonness" in review


def test_phrase_matching() -> None:
    text = "The follow-up email was clear."
    matches = cc.find_matches(text, "follow-up")
    assert len(matches) == 1, matches


def test_export_anki() -> None:
    rows = ea.export(ROOT / "tests/fixtures/daily-10-session.md")
    assert len(rows) == 10, len(rows)
    assert rows[0]["word"] == "commute", rows[0]


def test_skill_frontmatter() -> None:
    text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    assert text.startswith("---"), text[:20]
    assert "name: vocab-story" in text
    assert "description: Use when" in text


def test_real_sessions_pass() -> None:
    pairs = [
        ("tests/cases/daily-10.txt", "tests/real/v3-daily-10.md"),
        ("tests/cases/business-10.txt", "tests/real/v3-business-10.md"),
        ("tests/cases/mixed-12.txt", "tests/real/v3-mixed-12-ep2.md"),
        ("tests/cases/errors-8-corrected.txt", "tests/real/v3-errors-8.md"),
        ("tests/cases/polysemy-8.txt", "tests/real/v3-polysemy-8.md"),
        ("tests/cases/unrelated-8.txt", "tests/real/v3-unrelated-8.md"),
        ("tests/cases/hard-8.txt", "tests/real/v3-hard-8.md"),
    ]
    for words_path, session_path in pairs:
        words = cc.parse_words(ROOT / words_path)
        session = (ROOT / session_path).read_text(encoding="utf-8")
        report = cc.analyze(words, cc.extract_body(session), session, require_practice=True)
        assert report["pass"], f"{session_path}: {report}"


def test_practice_coverage_gate() -> None:
    words = ["laid-back ancient town", "laid-back"]
    session = """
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
"""
    report = cc.analyze(
        words,
        cc.extract_body(session),
        session_text=session,
        min_density=0.01,
        max_density=1.0,
        require_practice=True,
    )
    assert not report["pass"], report
    assert report["practice_missing"] == [], report
    assert report["practice_phrase_only"] == ["laid-back"], report

    covered = session.replace(
        "2. 回忆：用 laid-back ancient town 写一句。",
        "2. 回忆：用 laid-back ancient town 写一句。\n3. 改写：The weekend felt laid-back.",
    )
    report = cc.analyze(
        words,
        cc.extract_body(covered),
        session_text=covered,
        min_density=0.01,
        max_density=1.0,
        require_practice=True,
    )
    assert report["pass"], report


def test_multi_group_session_checks_all_bodies() -> None:
    session = """
## 学习计划

## 第 1 组：Coast
**正文：**
The **coastline** was long and quiet.
---
**中文翻译：**
海岸线很长，很安静。
**覆盖表：**
| 单词 | 使用形式 | 所在句/段 | 语境义 | 形式调整 |
|---|---|---|---|---|
| coastline | coastline | 第 1 段 | 海岸线 | 无 |
**学习任务：**
1. 完形：The ____ was long and quiet.
**答案：**
- 完形：coastline
**复习建议：**
- Day 3：回忆

## 第 2 组：Town
**正文：**
The **town** was small.
---
**中文翻译：**
镇子很小。
**覆盖表：**
| 单词 | 使用形式 | 所在句/段 | 语境义 | 形式调整 |
|---|---|---|---|---|
| town | town | 第 1 段 | 镇子 | 无 |
**学习任务：**
1. 完形：The ____ was small.
**答案：**
- 完形：town

## 单词总表
| 单词 | 词性 | 语境义 |
|---|---|---|
| coastline | n. | 海岸线 |
"""
    body = cc.extract_body(session)
    assert "coastline" in body and "town" in body, body
    report = cc.analyze(
        ["coastline", "town"],
        body,
        session_text=session,
        min_density=0.01,
        max_density=1.0,
        require_practice=True,
    )
    assert report["pass"], report
    assert report["practice_missing"] == [], report


def test_build_html() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "session.html"
        result = bh.build(
            ROOT / "tests/fixtures/daily-10-session.md",
            out,
            None,
            None,
            "Test Daily",
            "B1",
        )
        assert result["targets"] == 10, result
        assert result["groups"] == 1, result
        assert result["ok"] is True, result
        assert result["checks"]["cloze_inputs"] == 5, result
        assert result["checks"]["wordlist_rows"] == 10, result
        assert result["checks"]["review_queue"] is True, result
        text = out.read_text(encoding="utf-8")
        assert 'id="group-1"' in text
        assert 'id="story-1"' in text
        assert 'data-w="commute"' in text
        assert 'data-answer="commute"' in text
        assert 'class="segmented mode-switch"' in text
        assert 'id="review-queue"' in text
        assert "复习这 10 个词" in text
        assert 'id="output-1"' in text
        assert 'data-output-stats' in text
        assert '"commute": {"pos"' in text
        assert "<title>Test Daily · 词文串学</title>" in text
        assert "点任意英文词查有道词典" in text
        assert "vocab-story-dict-v2" in text
        assert "dict.youdao.com/suggest" in text
        assert "dictionaryapi.dev" not in text


def test_build_html_commonness_table() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        source = (ROOT / "tests/fixtures/daily-10-session.md").read_text(encoding="utf-8")
        section = """## 输入检查

| 原词 | 判定 | 问题/依据 | 建议 | 是否采用 |
|---|---|---|---|---|
| recieve | C | 拼写错误 | receive | 是 |
| commute | B | 通勤场景常用，通用度中等 | 保留 | 是 |

"""
        session_path = Path(tmp) / "session.md"
        session_path.write_text(source.replace("## 第 1 组", section + "## 第 1 组", 1), encoding="utf-8")
        out = Path(tmp) / "commonness.html"
        result = bh.build(session_path, out, None, None, "Test Daily", "B1")
        assert result["ok"] is True, result
        text = out.read_text(encoding="utf-8")
        assert "判定" in text
        assert "拼写错误" in text
        assert "通勤场景常用" in text

        legacy_section = """## 输入检查

| 原词 | 问题 | 建议 | 是否采用 |
|---|---|---|---|
| recieve | 拼写错误 | receive | 是 |

"""
        legacy_path = Path(tmp) / "legacy.md"
        legacy_path.write_text(source.replace("## 第 1 组", legacy_section + "## 第 1 组", 1), encoding="utf-8")
        legacy_out = Path(tmp) / "legacy.html"
        legacy_result = bh.build(legacy_path, legacy_out, None, None, "Test Daily", "B1")
        assert legacy_result["ok"] is True, legacy_result
        legacy_text = legacy_out.read_text(encoding="utf-8")
        assert "判定" not in legacy_text
        assert "拼写错误" in legacy_text


def test_build_html_background_glossary() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        glossary = Path(tmp) / "glossary.json"
        glossary.write_text('{"market": ["n.", "市场"]}', encoding="utf-8")
        out = Path(tmp) / "with-glossary.html"
        result = bh.build(
            ROOT / "tests/fixtures/daily-10-session.md",
            out,
            None,
            str(glossary),
            "Test Daily",
            "B1",
        )
        assert result["ok"] is True, result
        assert result["background"] == 1, result
        text = out.read_text(encoding="utf-8")
        assert "部分背景词也有内置简版卡" in text
        assert "点任意英文词查有道词典" in text
        assert '"market"' in text


def test_pipeline() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "pipeline.html"
        result = pipeline.run(
            ROOT / "tests/fixtures/daily-10-session.md",
            out,
            ROOT / "tests/cases/daily-10.txt",
            None,
            None,
            "Test Daily",
            "B1",
        )
        assert result["ok"] is True, result
        assert result["coverage"]["coverage"] == "10/10", result
        assert result["build"]["checks"]["cloze_inputs"] == 5, result
        assert result["timing_ms"]["total"] >= 0, result


def test_build_html_verify_catches_missing_output() -> None:
    source = (ROOT / "tests/fixtures/daily-10-session.md").read_text(encoding="utf-8")
    broken = re.sub(r"### 3\. 输出.*?(?=\*\*答案：\*\*)", "", source, flags=re.S)
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "broken.html"
        # Build the broken source through the same parser.
        broken_path = Path(tmp) / "broken.md"
        broken_path.write_text(broken, encoding="utf-8")
        result = bh.build(broken_path, out, None, None, "Broken", "B1")
        assert result["ok"] is False, result
        assert any("output" in error for error in result["checks"]["errors"]), result


def test_referenced_files_exist() -> None:
    paths = [
        "references/prompt.md",
        "references/prompt-lite.md",
        "references/learning-design.md",
        "references/cefr.md",
        "templates/session-card.md",
        "templates/reader.html",
        "scripts/build_html.py",
        "scripts/benchmark.py",
        "scripts/check_coverage.py",
        "scripts/export_anki.py",
        "scripts/fetch_ipa.py",
        "scripts/pipeline.py",
    ]
    for rel in paths:
        assert (ROOT / rel).exists(), rel


def main() -> int:
    tests = [
        test_self_test,
        test_daily_fixture_passes,
        test_bad_fixture_fails,
        test_form_change_must_be_logged,
        test_micro_context_counts_for_coverage,
        test_recycled_density_is_reported,
        test_parse_words_with_gloss,
        test_polysemy_two_rows,
        test_new_rules_present,
        test_phrase_matching,
        test_practice_coverage_gate,
        test_multi_group_session_checks_all_bodies,
        test_build_html,
        test_build_html_commonness_table,
        test_build_html_background_glossary,
        test_pipeline,
        test_build_html_verify_catches_missing_output,
        test_export_anki,
        test_skill_frontmatter,
        test_real_sessions_pass,
        test_referenced_files_exist,
    ]
    failed = 0
    for test in tests:
        try:
            test()
            print(f"PASS {test.__name__}")
        except AssertionError as exc:
            failed += 1
            print(f"FAIL {test.__name__}: {exc}")
        except Exception as exc:  # noqa: BLE001
            failed += 1
            print(f"ERROR {test.__name__}: {type(exc).__name__}: {exc}")
    print(f"\n{len(tests) - failed}/{len(tests)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
