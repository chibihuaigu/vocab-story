#!/usr/bin/env python3
"""Generate a minimal pre/post study pack from a session card.

This does not run a study and does not produce evidence. It produces the
materials a human study needs: parallel cued-recall forms, a productive task,
an answer key, and a scoring sheet.
"""

from __future__ import annotations

import argparse
import csv
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_html as bh  # noqa: E402
import check_coverage as cc  # noqa: E402


def build_pack(session_path: Path, words_path: Path, out_dir: Path, seed: int) -> dict[str, int]:
    session = session_path.read_text(encoding="utf-8")
    parsed = bh.parse_session(session)
    rows = parsed["word_rows"]
    if not rows:
        raise ValueError("no word table")
    words = cc.parse_words(words_path)
    if not words:
        raise ValueError("no target words")
    by_key = {cc.normalize(row.get("单词", "")): row for row in rows}
    missing = [word for word in words if cc.normalize(word) not in by_key]
    if missing:
        raise ValueError("words missing from word table: " + ", ".join(missing))

    out_dir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)
    pre_order = list(words)
    rng.shuffle(pre_order)
    post_order = list(words)
    rng.shuffle(post_order)
    productive = pre_order[: min(5, len(pre_order))]

    def test_markdown(title: str, intro: str, order: list[str]) -> str:
        lines = [f"# {title}", "", intro, "", "## A. 中文提示 → 英文单词", ""]
        for index, word in enumerate(order, start=1):
            row = by_key[cc.normalize(word)]
            gloss = row.get("语境义", "").strip() or "（未提供释义）"
            lines.append(f"{index}. {gloss} → ______")
        lines += ["", "## B. 输出", "", "用下面 5 个词写 3–5 句，连成一个小场景：", "", "`" + ", ".join(productive) + "`", ""]
        return "\n".join(lines) + "\n"

    (out_dir / "pre_test.md").write_text(
        test_markdown("Pre-test", "不要查词典；10 分钟内完成。", pre_order), encoding="utf-8"
    )
    (out_dir / "post_test.md").write_text(
        test_markdown("Post-test", "不要查词典；10 分钟内完成。题目顺序与 pre-test 不同。", post_order),
        encoding="utf-8",
    )
    with (out_dir / "answer_key.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["form", "item", "word", "gloss"])
        for form, order in (("pre", pre_order), ("post", post_order)):
            for index, word in enumerate(order, start=1):
                row = by_key[cc.normalize(word)]
                writer.writerow([form, index, word, row.get("语境义", "")])
    with (out_dir / "scoring.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["participant", "form", "item", "word", "score_0_3", "rater", "notes"])
        for form, order in (("pre", pre_order), ("post", post_order)):
            for index, word in enumerate(order, start=1):
                writer.writerow(["", form, index, word, "", "", ""])
    (out_dir / "README.md").write_text(
        "# Study pack\n\n"
        "这是 `docs/efficacy-protocol.md` 的可执行材料，不是效果证据。\n\n"
        "- `pre_test.md` / `post_test.md`：顺序不同的平行卷。\n"
        "- `answer_key.csv`：评分答案。\n"
        "- `scoring.csv`：评分表。\n\n"
        "施测前请完成伦理/知情同意、预注册和评分者盲法。\n",
        encoding="utf-8",
    )
    return {"words": len(words), "productive": len(productive), "items": len(pre_order)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate a pre/post study pack.")
    parser.add_argument("--session", required=True)
    parser.add_argument("--words", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args(argv)
    try:
        result = build_pack(Path(args.session), Path(args.words), Path(args.out), args.seed)
    except Exception as exc:  # noqa: BLE001
        print(f"STUDY PACK FAILED: {exc}", file=sys.stderr)
        return 1
    print(f"STUDY PACK OK: {result}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
