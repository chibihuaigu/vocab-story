#!/usr/bin/env python3
"""Deterministic escaping and robustness fuzz for the HTML builder.

This is not a formal proof; it is a finite, reproducible adversarial suite that
puts dangerous strings into every user-controlled HTML/JSON field and checks
that the generated page stays structurally intact.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_html as bh  # noqa: E402

DANGEROUS = [
    'onmouseover="alert(1)" data-x',
    "<script>alert(1)</script>",
    "<!--",
    "</script>",
    "&quot;",
    "'",
    "a|b",
    "a#b",
    "line\nbreak",
    "😈",
]


def session_text(field: str, value: str) -> str:
    title = value if field == "title" else "Fuzz Test"
    sense = value if field == "sense" else "测试释义"
    example = value if field == "example" else "She used **alpha**."
    translation = value if field == "translation" else "她用了 alpha。"
    issue = value if field == "input" else "测试问题"
    output_word = value if field == "output" else "alpha"
    return f"""# {title}

## 输入检查

| 原词 | 判定 | 问题/依据 | 建议 | 是否采用 |
|---|---|---|---|---|
| alpha | B | {issue} | 保留 | 是 |

## 第 1 组：Fuzz Test

**正文：**

She used **alpha**.

---

**中文翻译：**

{translation}

**覆盖表：**

| 单词 | 使用形式 | 所在句/段 | 语境义 | 形式调整 |
|---|---|---|---|---|
| alpha | alpha | 第 1 段 | {sense} | 无 |

**学习任务：**

### 1. 完形填空（1 题）

**词库：** alpha

1. She used ______.

### 2. 回忆（1 题）

1. 测试词 → ______

### 3. 输出（1 题）

用下面 1 个词写一句：

`{output_word}`

**答案：**

- 完形：1. alpha
- 回忆：1. alpha

**复习记录：**

| Day | 日期 | 任务 | 完成 |
|---|---|---|---|
| Day 3 | 2026-12-11 | 回忆题 | ☐ |

## 单词总表

| 单词 | 词性 | 语境义 | 常见搭配 | 故事中的例句 |
|---|---|---|---|---|
| alpha | n. | {sense} | {example} | {example} |

## 形式调整说明

无。
"""


def check_page(text: str) -> list[str]:
    failures: list[str] = []
    if 'onmouseover="' in text:
        failures.append("raw onmouseover attribute")
    if "<!--" in text:
        failures.append("raw HTML comment marker")
    # A literal closing script tag in the main script context would break it.
    script_start = text.find("<script>")
    script_end = text.rfind("</script>")
    if script_start >= 0 and script_end > script_start:
        script = text[script_start + len("<script>") : script_end]
        if "</script" in script:
            failures.append("literal </script> inside main script")
    return failures


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Fuzz the vocab-story HTML builder.")
    parser.add_argument("--all-ascii", action="store_true", help="also test every printable ASCII character")
    args = parser.parse_args(argv)

    values = list(DANGEROUS)
    if args.all_ascii:
        values.extend(chr(code) for code in range(32, 127) if chr(code) not in values)

    checks = 0
    failures: list[str] = []
    with tempfile.TemporaryDirectory() as tmp:
        for field in ("title", "sense", "example", "translation", "input", "output"):
            for index, dangerous in enumerate(values):
                path = Path(tmp) / f"case-{field}-{index}.md"
                out = Path(tmp) / f"case-{field}-{index}.html"
                path.write_text(session_text(field, dangerous), encoding="utf-8")
                try:
                    result = bh.build(path, out, None, None, "Fuzz", "B1")
                    checks += 1
                    if not isinstance(result, dict):
                        failures.append(f"{field}/{index}: build returned non-dict")
                        continue
                    failures.extend(
                        f"{field}/{index}: {item}" for item in check_page(out.read_text(encoding="utf-8"))
                    )
                except Exception as exc:  # noqa: BLE001
                    failures.append(f"{field}/{index}: {type(exc).__name__}: {exc}")
    print(json.dumps({"ok": not failures, "cases": checks, "exhaustive_ascii": args.all_ascii, "failures": failures}, ensure_ascii=False, indent=2))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
