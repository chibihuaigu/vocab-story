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
import check_consistency as cci  # noqa: E402
import check_coverage as cc  # noqa: E402
import check_frontmatter as cfm  # noqa: E402
import export_anki as ea  # noqa: E402
import pipeline  # noqa: E402
import make_study_pack as sp  # noqa: E402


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

    logged = session.replace(
        "| run | ran | 第 1 段 | 跑 | 过去式 |",
        "| open | opened | 第 1 段 | 打开 | -en + -ed |",
    ).replace("**正文：**\nShe **ran** home.", "**正文：**\nShe **opened** the door.").replace(
        "## 第 1 组：Test", "## 第 1 组：Test"
    )
    logged = logged.replace(
        "**学习任务：**",
        "## 形式调整说明\n\n| 原词 | 使用形式 | 原因 |\n|---|---|---|\n| open | opened | 规则动词过去式 |\n\n**学习任务：**",
    )
    logged = logged.replace("| run | ran |", "| open | opened |")
    report = cc.analyze(["open"], cc.extract_body(logged), logged, min_density=0.01, max_density=1.0)
    assert report["pass"], report
    assert report["coverage_count"] == "1/1", report


def test_rejects_unrelated_form_mapping() -> None:
    source = (ROOT / "tests/fixtures/daily-10-session.md").read_text(encoding="utf-8")
    text = source.replace("**commute**", "**dog**", 1)
    text = text.replace(
        "| commute | commute | 第 1 段第 1 句 | 通勤 | 无 |",
        "| commute | dog | 第 1 段第 1 句 | 通勤 | 无 |",
        1,
    )
    text += "\n## 形式调整说明\n\n| 原词 | 使用形式 | 说明 |\n|---|---|---|\n| commute | dog | test |\n"
    words = cc.parse_words(ROOT / "tests/cases/daily-10.txt")
    report = cc.analyze(
        words,
        cc.extract_body(text),
        text,
        min_density=0.03,
        max_density=0.06,
        require_practice=True,
    )
    assert not report["pass"], report
    assert "commute->dog" in report["form_invalid"], report
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "wrong-form.md"
        path.write_text(text, encoding="utf-8")
        assert not cci.check_session(path)["ok"]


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

    missing = session.replace("| receipt | 小票 | 小票 |", "| umbrella | 雨伞 | 雨伞 |")
    missing_report = cc.analyze(
        words,
        cc.extract_body(missing),
        session_text=missing,
        min_density=0.01,
        max_density=0.2,
        recycled=cc.extract_recycled_words(missing, words),
    )
    assert not missing_report["pass"], missing_report
    assert missing_report["recycled_missing"] == ["umbrella"], missing_report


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
    result = cfm.check(ROOT / "SKILL.md")
    assert result["ok"], result


def test_real_sessions_pass() -> None:
    pairs = [
        ("tests/cases/daily-10.txt", "tests/real/current-daily-10.md"),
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
        with tempfile.TemporaryDirectory() as tmp:
            built = bh.build(
                ROOT / session_path,
                Path(tmp) / "out.html",
                None,
                None,
                None,
                "B1",
            )
            assert built["ok"], f"{session_path}: {built}"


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
### 1. 完形填空（1 题）
1. She loved the ____ ancient town.
### 2. 回忆（1 题）
1. 用 laid-back ancient town 写一句。
**答案：**
- 完形：1. laid-back ancient town
- 回忆：1. laid-back ancient town
**复习记录：**
| Day | 日期 | 任务 | 完成 |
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
        "1. 用 laid-back ancient town 写一句。",
        "1. 用 laid-back ancient town 写一句。\n### 3. 输出（1 题）\n用下面 3 个词写一句：\n\n`laid-back, laid-back ancient town, laid-back`",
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


def test_rejects_bad_review_dates() -> None:
    source = (ROOT / "tests/real/current-daily-10.md").read_text(encoding="utf-8")
    shifted = source.replace("| Day 3 | 2026-12-14 |", "| Day 3 | 2026-12-13 |", 1)
    blank = source.replace("| Day 3 | 2026-12-14 |", "| Day 3 |  |", 1)
    assert shifted != source and blank != source
    with tempfile.TemporaryDirectory() as tmp:
        for name, text in (("shifted.md", shifted), ("blank.md", blank)):
            path = Path(tmp) / name
            path.write_text(text, encoding="utf-8")
            assert not cci.check_session(path)["ok"], name


def test_rejects_bad_coverage_location() -> None:
    source = (ROOT / "tests/real/current-daily-10.md").read_text(encoding="utf-8")
    broken = source.replace(
        "| borrow | borrow | 第 2 段第 3 句 |",
        "| borrow | borrow | 第 3 段第 2 句 |",
        1,
    )
    assert broken != source
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "location.md"
        path.write_text(broken, encoding="utf-8")
        result = cci.check_session(path)
        assert not result["ok"], result
        assert any("coverage location" in issue for issue in result["issues"]), result


def test_rejects_wrong_cloze_answer() -> None:
    source = (ROOT / "tests/real/current-daily-10.md").read_text(encoding="utf-8")
    broken = source.replace("- 完形：1. commute", "- 完形：1. groceries", 1)
    assert broken != source
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "wrong-cloze.md"
        path.write_text(broken, encoding="utf-8")
        result = cci.check_session(path)
        assert not result["ok"], result
        assert any("closest body sentence" in issue for issue in result["issues"]), result


def test_rejects_empty_drills() -> None:
    source = (ROOT / "tests/fixtures/daily-10-session.md").read_text(encoding="utf-8")
    start = source.index("### 1. 完形填空")
    end = source.index("### 2. 回忆", start)
    empty_cloze = "### 1. 完形填空（5 题）\n\n1. ______\n2. ______\n3. ______\n4. ______\n5. ______\n\n"
    source = source[:start] + empty_cloze + source[end:]
    start = source.index("### 2. 回忆")
    end = source.index("### 3. 输出", start)
    empty_recall = "### 2. 回忆（4 题）\n\n1. ______\n2. ______\n3. ______\n4. ______\n\n"
    source = source[:start] + empty_recall + source[end:]
    source = source.replace(
        "`commute, groceries, laundry, cozy, leftover`",
        "`commute, commute, commute, commute, commute`",
        1,
    )
    words = cc.parse_words(ROOT / "tests/cases/daily-10.txt")
    report = cc.analyze(
        words,
        cc.extract_body(source),
        source,
        min_density=0.03,
        max_density=0.06,
        require_practice=True,
    )
    assert not report["pass"], report
    assert report["practice_bad_items"], report
    assert report["practice_output_duplicate"], report
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "empty.md"
        path.write_text(source, encoding="utf-8")
        built = bh.build(path, Path(tmp) / "empty.html", None, None, None, "B1")
        assert not built["ok"], built
        assert built["checks"]["cloze_short_context"], built["checks"]
        assert built["checks"]["recall_empty"], built["checks"]


def test_practice_gate_strictness() -> None:
    assert cc.find_matches("The banker smiled.", "bank") == []
    assert cc.find_matches("The worker fixed it.", "work") == []
    assert cc.find_matches("She caught it.", "catch")
    assert cc.find_matches("The cheaper one.", "cheap") == []
    assert cc.find_matches("The cheaper one.", "cheap", True)
    missing, _ = cc.practice_gaps(["work"], "The worker fixed it.")
    assert missing == ["work"]
    missing, _ = cc.practice_gaps(["catch"], "caught")
    assert missing == []
    answer_only = """
**学习任务：**
1. 改错：The banker smiled.
**答案：**
- 改错：The banker smiled.
"""
    assert "bank" not in cc.extract_practice_text(answer_only)


def test_practice_answer_shape() -> None:
    words = cc.parse_words(ROOT / "tests/cases/daily-10.txt")
    source = (ROOT / "tests/fixtures/daily-10-session.md").read_text(encoding="utf-8")
    base = cc.analyze(
        words,
        cc.extract_body(source),
        session_text=source,
        require_practice=True,
    )
    assert base["pass"], base
    extra_answer = source.replace(
        "- 完形：1. commute 2. receipt 3. neighbor 4. overdue 5. cozy",
        "- 完形：1. commute 2. receipt 3. neighbor 4. overdue 5. cozy 6. shelf",
        1,
    )
    report = cc.analyze(
        words,
        cc.extract_body(extra_answer),
        session_text=extra_answer,
        require_practice=True,
    )
    assert not report["pass"], report
    assert report["practice_answer_mismatch"], report
    assert report["practice_answer_invalid"], report
    extra_token = source.replace(
        "- 完形：1. commute 2. receipt 3. neighbor 4. overdue 5. cozy",
        "- 完形：1. commute shelf 2. receipt 3. neighbor 4. overdue 5. cozy",
        1,
    )
    report = cc.analyze(
        words,
        cc.extract_body(extra_token),
        session_text=extra_token,
        require_practice=True,
    )
    assert not report["pass"], report
    assert report["practice_answer_invalid"], report
    extra_output = source.replace(
        "`commute, groceries, laundry, cozy, leftover`",
        "`commute, groceries, laundry, cozy, leftover, shelf`",
        1,
    )
    report = cc.analyze(
        words,
        cc.extract_body(extra_output),
        session_text=extra_output,
        require_practice=True,
    )
    assert not report["pass"], report
    assert report["practice_output_count"], report
    assert report["practice_output_unknown"], report
    no_output = re.sub(r"### 3\. 输出.*?(?=\*\*答案：\*\*)", "", source, flags=re.S)
    report = cc.analyze(
        words,
        cc.extract_body(no_output),
        session_text=no_output,
        require_practice=True,
    )
    assert not report["pass"], report
    assert report["practice_output_count"], report
    two_words = source.replace(
        "用下面 5 个词写 3–5 句，围绕你的一个普通周末：\n\n`commute, groceries, laundry, cozy, leftover`",
        "用下面 2 个词写 3–5 句，围绕你的一个普通周末：\n\n`commute, groceries`",
        1,
    )
    report = cc.analyze(
        words,
        cc.extract_body(two_words),
        session_text=two_words,
        require_practice=True,
    )
    assert not report["pass"], report
    assert report["practice_output_count"], report
    no_recall = re.sub(r"### 2\. 回忆.*?(?=\*\*答案：\*\*)", "", source, flags=re.S)
    report = cc.analyze(
        words,
        cc.extract_body(no_recall),
        session_text=no_recall,
        require_practice=True,
    )
    assert not report["pass"], report
    assert report["practice_answer_mismatch"], report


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
### 1. 完形填空（1 题）
1. The ____ was long and quiet.
### 2. 回忆（1 题）
1. 海岸线 → ______
### 3. 输出（1 题）
用下面 3 个词写一句：

`coastline, town, coastline`

**答案：**
- 完形：1. coastline
- 回忆：1. coastline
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
### 1. 完形填空（1 题）
1. The ____ was small.
### 2. 回忆（1 题）
1. 镇子 → ______
### 3. 输出（1 题）
用下面 3 个词写一句：

`town, coastline, town`

**答案：**
- 完形：1. town
- 回忆：1. town

**复习记录：**
| Day | 日期 | 任务 | 完成 |
|---|---|---|---|
| Day 3 | 2026-12-11 | 回忆题 | ☐ |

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
        assert "<td>第 1 组</td>" in text
        assert 'data-answer="commute"' in text
        assert 'class="segmented mode-switch"' in text
        assert 'id="review-queue"' in text
        assert "复习这 10 个词" in text
        assert 'id="output-1"' in text
        assert 'data-output-stats' in text
        assert '"commute": {"pos"' in text
        assert "<title>Test Daily · vocab-story</title>" in text
        assert "点任意英文词查有道词典" in text
        assert "vocab-story-dict-v2" in text
        assert "dict.youdao.com/suggest" in text
        assert "dictionaryapi.dev" not in text
        assert "vocab-story-review-v2:" in text
        assert "vocab-story-review-v1" not in text
        assert 'id="rq-ics"' in text
        assert "其他课程到期" in text
        assert 'const SESSION_ID = "' in text
        assert "window.name" not in text


def test_build_html_commonness_table() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        source = (ROOT / "tests/fixtures/daily-10-session.md").read_text(encoding="utf-8")
        source = re.sub(r"## 输入检查.*?(?=## 第 1 组)", "", source, flags=re.S)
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


def test_build_html_validation_edges() -> None:
    source = (ROOT / "tests/fixtures/daily-10-session.md").read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory() as tmp:
        # XSS: a crafted output word must not break out of data-targets.
        evil = source.replace(
            "`commute, groceries, laundry, cozy, leftover`",
            '`commute" onmouseover="alert(1)" data-x, groceries, laundry, cozy, leftover`',
            1,
        )
        evil_path = Path(tmp) / "evil.md"
        evil_path.write_text(evil, encoding="utf-8")
        evil_out = Path(tmp) / "evil.html"
        evil_result = bh.build(evil_path, evil_out, None, None, "Evil Test", "B1")
        assert evil_result["ok"] is True, evil_result
        evil_text = evil_out.read_text(encoding="utf-8")
        assert 'data-targets="commute&quot; onmouseover=&quot;alert(1)&quot; data-x|' in evil_text
        assert 'onmouseover="alert(1)"' not in evil_text

        # Missing cloze answer must fail.
        no_answer = source.replace("- 完形：1. commute 2. receipt 3. neighbor 4. overdue 5. cozy\n", "", 1)
        no_answer_path = Path(tmp) / "no-answer.md"
        no_answer_path.write_text(no_answer, encoding="utf-8")
        no_answer_out = Path(tmp) / "no-answer.html"
        no_answer_result = bh.build(no_answer_path, no_answer_out, None, None, "No Answer", "B1")
        assert no_answer_result["ok"] is False, no_answer_result
        assert no_answer_result["checks"]["cloze_missing_answers"], no_answer_result

        # Exact duplicate word rows must fail (two senses of one word are fine).
        dup = source.replace(
            "| commute | n. | 通勤 | a long commute, daily commute | Maya's Sunday began with a commute she did not expect. |",
            "| commute | n. | 通勤 | a long commute, daily commute | Maya's Sunday began with a commute she did not expect. |\n| commute | n. | 通勤 | a long commute, daily commute | Maya's Sunday began with a commute she did not expect. |",
            1,
        )
        dup_path = Path(tmp) / "dup.md"
        dup_path.write_text(dup, encoding="utf-8")
        dup_out = Path(tmp) / "dup.html"
        dup_result = bh.build(dup_path, dup_out, None, None, "Duplicate", "B1")
        assert dup_result["ok"] is False, dup_result
        assert dup_result["checks"]["duplicate_word_rows"], dup_result

        # Multiple blanks in one cloze item must fail.
        multi = source.replace(
            "Maya's Sunday began with a ______ she did not expect.",
            "Maya's Sunday began with a ______ she did not ______.",
            1,
        )
        multi_path = Path(tmp) / "multi.md"
        multi_path.write_text(multi, encoding="utf-8")
        multi_out = Path(tmp) / "multi.html"
        multi_result = bh.build(multi_path, multi_out, None, None, "Multi Blank", "B1")
        assert multi_result["ok"] is False, multi_result
        assert multi_result["checks"]["multi_blank_cloze"], multi_result

        # Missing target in story/micro-context must fail.
        no_target = source.replace("**borrow**", "borrow", 1)
        no_target_path = Path(tmp) / "no-target.md"
        no_target_path.write_text(no_target, encoding="utf-8")
        no_target_out = Path(tmp) / "no-target.html"
        no_target_result = bh.build(no_target_path, no_target_out, None, None, "No Target", "B1")
        assert no_target_result["ok"] is False, no_target_result
        assert "borrow" in no_target_result["checks"]["missing_targets"], no_target_result

        # A target in micro-context is allowed and rendered.
        micro = source.replace("**borrow**", "borrow", 1).replace(
            "**覆盖表：**",
            "**微型语境：**\n\n- borrow: I need to **borrow** a pen.\n\n**覆盖表：**",
            1,
        )
        micro_path = Path(tmp) / "micro.md"
        micro_path.write_text(micro, encoding="utf-8")
        micro_out = Path(tmp) / "micro.html"
        micro_result = bh.build(micro_path, micro_out, None, None, "Micro Test", "B1")
        assert micro_result["ok"] is True, micro_result
        assert "borrow" in micro_result["checks"]["micro_targets"], micro_result
        assert "微型语境" in micro_out.read_text(encoding="utf-8")

        plain_micro = micro.replace("**borrow**", "borrow", 1)
        plain_path = Path(tmp) / "plain-micro.md"
        plain_path.write_text(plain_micro, encoding="utf-8")
        plain_out = Path(tmp) / "plain-micro.html"
        plain_result = bh.build(plain_path, plain_out, None, None, "Plain Micro", "B1")
        assert plain_result["ok"] is False, plain_result
        assert "borrow" in plain_result["checks"]["missing_targets"], plain_result

        # Script-context injection markers in glossary values must be escaped.
        comment = source.replace("| commute | n. | 通勤 |", "| commute | n. | <!-- |", 1)
        comment_path = Path(tmp) / "comment.md"
        comment_path.write_text(comment, encoding="utf-8")
        comment_out = Path(tmp) / "comment.html"
        comment_result = bh.build(comment_path, comment_out, None, None, "Comment", "B1")
        assert comment_result["ok"] is True, comment_result
        assert "\\u003c!--" in comment_out.read_text(encoding="utf-8")

        # Curly and straight apostrophes are equivalent for coverage.
        assert cc.find_matches("She doesn’t go.", "doesn't"), "curly apostrophe"

        # Different stories with the same title/word list need different review IDs.
        other_story = source.replace("Maya", "Mia", 1)
        other_path = Path(tmp) / "other-story.md"
        other_path.write_text(other_story, encoding="utf-8")
        other_out = Path(tmp) / "other-story.html"
        other_result = bh.build(other_path, other_out, None, None, "Test Daily", "B1")
        assert other_result["ok"] is True, other_result
        first_id = re.search(r'const SESSION_ID = "([^"]+)"', evil_text)
        second_id = re.search(r'const SESSION_ID = "([^"]+)"', other_out.read_text(encoding="utf-8"))
        assert first_id and second_id and first_id.group(1) != second_id.group(1), (first_id, second_id)

        # Apostrophes in target keys must survive HTML escaping.
        apostrophe = source.replace("commute", "don't")
        apostrophe_path = Path(tmp) / "apostrophe.md"
        apostrophe_path.write_text(apostrophe, encoding="utf-8")
        apostrophe_out = Path(tmp) / "apostrophe.html"
        apostrophe_result = bh.build(apostrophe_path, apostrophe_out, None, None, "Apostrophe", "B1")
        assert apostrophe_result["ok"] is True, apostrophe_result
        assert not apostrophe_result["checks"]["missing_targets"], apostrophe_result

        # IPA is optional by default, strict only when requested.
        ipa_path = Path(tmp) / "ipa.json"
        ipa_path.write_text('{"commute": "kəˈmjuːt"}', encoding="utf-8")
        ipa_out = Path(tmp) / "ipa.html"
        ipa_result = bh.build(
            ROOT / "tests/fixtures/daily-10-session.md",
            ipa_out,
            str(ipa_path),
            None,
            "IPA Test",
            "B1",
        )
        assert ipa_result["ok"] is True, ipa_result
        assert ipa_result["checks"]["ipa_missing"], ipa_result
        strict_out = Path(tmp) / "ipa-strict.html"
        strict_result = bh.build(
            ROOT / "tests/fixtures/daily-10-session.md",
            strict_out,
            str(ipa_path),
            None,
            "IPA Strict",
            "B1",
            True,
        )
        assert strict_result["ok"] is False, strict_result
        no_map_out = Path(tmp) / "ipa-no-map.html"
        no_map_result = bh.build(
            ROOT / "tests/fixtures/daily-10-session.md",
            no_map_out,
            None,
            None,
            "IPA No Map",
            "B1",
            True,
        )
        assert no_map_result["ok"] is False, no_map_result
        assert "--require-ipa requires --ipa" in no_map_result["checks"]["errors"], no_map_result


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

        mixed_out = Path(tmp) / "mixed.html"
        mixed = pipeline.run(
            ROOT / "tests/real/v3-mixed-12-ep2.md",
            mixed_out,
            None,
            None,
            None,
            "Mixed Episode",
            "B1",
        )
        assert mixed["ok"] is True, mixed
        assert mixed["coverage"]["coverage"] == "12/12", mixed

        strict = pipeline.run(
            ROOT / "tests/fixtures/daily-10-session.md",
            Path(tmp) / "strict.html",
            ROOT / "tests/cases/daily-10.txt",
            None,
            None,
            "Strict IPA",
            "B1",
            True,
        )
        assert strict["ok"] is False, strict


def test_study_pack() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "pack"
        result = sp.build_pack(
            ROOT / "tests/real/current-daily-10.md",
            ROOT / "tests/cases/daily-10.txt",
            out,
            7,
        )
        assert result["words"] == 10, result
        pre = (out / "pre_test.md").read_text(encoding="utf-8")
        post = (out / "post_test.md").read_text(encoding="utf-8")
        assert "中文提示 → 英文单词" in pre and "中文提示 → 英文单词" in post
        assert pre != post, "parallel forms should have different order"
        assert (out / "answer_key.csv").read_text(encoding="utf-8").count("\n") == 21
        assert (out / "scoring.csv").read_text(encoding="utf-8").count("\n") == 21


def test_build_html_rejects_reserved_markers() -> None:
    source = (ROOT / "tests/fixtures/daily-10-session.md").read_text(encoding="utf-8")
    broken = source.replace(
        "`commute, groceries, laundry, cozy, leftover`",
        "`commute, groceries, laundry, cozy, __GLOSSARY__`",
        1,
    )
    assert broken != source
    with tempfile.TemporaryDirectory() as tmp:
        session = Path(tmp) / "marker.md"
        session.write_text(broken, encoding="utf-8")
        result = bh.build(session, Path(tmp) / "marker.html", None, None, None, "B1")
        assert not result["ok"], result
        assert "__GLOSSARY__" in result["checks"]["reserved_markers"], result["checks"]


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
        "QUALITY.md",
        "EXCELLENCE.md",
        "docs/robots.txt",
        "docs/semantic-review.md",
        "references/prompt.md",
        "references/prompt-lite.md",
        "references/learning-design.md",
        "references/cefr.md",
        "templates/session-card.md",
        "templates/reader.html",
        "scripts/build_html.py",
        "scripts/check_frontmatter.py",
        "scripts/check_js.py",
        "scripts/fuzz_contract.py",
        "scripts/model_review.py",
        "scripts/check_consistency.py",
        "scripts/make_study_pack.py",
        "scripts/benchmark.py",
        "scripts/check_coverage.py",
        "scripts/export_anki.py",
        "scripts/fetch_ipa.py",
        "scripts/pipeline.py",
        "scripts/verify_release.py",
    ]
    for rel in paths:
        assert (ROOT / rel).exists(), rel


def main() -> int:
    tests = [
        test_self_test,
        test_daily_fixture_passes,
        test_bad_fixture_fails,
        test_form_change_must_be_logged,
        test_rejects_unrelated_form_mapping,
        test_micro_context_counts_for_coverage,
        test_recycled_density_is_reported,
        test_parse_words_with_gloss,
        test_polysemy_two_rows,
        test_new_rules_present,
        test_phrase_matching,
        test_practice_coverage_gate,
        test_practice_gate_strictness,
        test_practice_answer_shape,
        test_rejects_bad_review_dates,
        test_rejects_bad_coverage_location,
        test_rejects_wrong_cloze_answer,
        test_rejects_empty_drills,
        test_multi_group_session_checks_all_bodies,
        test_build_html,
        test_build_html_commonness_table,
        test_build_html_validation_edges,
        test_build_html_background_glossary,
        test_build_html_rejects_reserved_markers,
        test_pipeline,
        test_study_pack,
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
