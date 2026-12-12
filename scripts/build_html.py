#!/usr/bin/env python3
"""Build a standalone HTML reading page from a vocab-story session card.

The Markdown session is the source. This script parses the controlled
session-card format, renders the reading page, and injects the word data.
No third-party dependencies.

Usage:
    python3 scripts/build_html.py --session SESSION.md --out SESSION.html \
        [--ipa ipa.json] [--glossary background.json] [--title "..."] [--level "B1-B2"]
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_coverage as cc  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "templates" / "reader.html"
RESERVED_MARKERS = (
    "{{WRAP}}",
    "__PAGE_TITLE__",
    "__SESSION_ID__",
    "__TARGET_COUNT__",
    "__GLOSSARY__",
    "__FULL_GLOSSARY__",
    "__PHONETICS__",
)


def section_after(text: str, heading: str) -> str:
    pos = text.find(heading)
    if pos < 0:
        return ""
    rest = text[pos + len(heading):]
    match = re.search(r"(?m)^##\s+", rest)
    return rest[: match.start()] if match else rest


def block_between(text: str, start: str, ends: list[str]) -> str:
    pos = text.find(start)
    if pos < 0:
        return ""
    rest = text[pos + len(start):]
    stops = [rest.find(end) for end in ends if rest.find(end) >= 0]
    return rest[: min(stops)].strip() if stops else rest.strip()


def parse_table(block: str) -> list[list[str]]:
    rows: list[list[str]] = []
    for line in block.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if not cells or all(re.fullmatch(r":?-+:?", cell) for cell in cells):
            continue
        rows.append(cells)
    return rows


def parse_table_rows(block: str) -> list[dict[str, str]]:
    rows = parse_table(block)
    if len(rows) < 2:
        return []
    header = rows[0]
    out: list[dict[str, str]] = []
    for row in rows[1:]:
        if len(row) < len(header):
            row = row + [""] * (len(header) - len(row))
        out.append({header[i]: row[i] for i in range(len(header))})
    return out


def numbered_items(block: str) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    for line in block.splitlines():
        match = re.match(r"^\s*(\d+)\.\s+(.*)$", line)
        if match:
            if current:
                items.append(current)
            current = {"n": int(match.group(1)), "text": match.group(2).strip()}
        elif current and line.strip() and not line.strip().startswith("#"):
            current["text"] += " " + line.strip()
    if current:
        items.append(current)
    return items


def answer_items(block: str, label: str) -> dict[int, str]:
    match = re.search(rf"(?m)^-\s*{label}[：:]\s*(.*)$", block)
    if not match:
        return {}
    rest = match.group(1).strip()
    parts = re.split(r"\s+(?=\d+\.\s)", rest)
    out: dict[int, str] = {}
    for part in parts:
        item = re.match(r"(\d+)\.\s*(.*)", part)
        if item:
            out[int(item.group(1))] = item.group(2).strip()
    return out


def correction_answers(block: str) -> dict[int, str]:
    match = re.search(r"(?m)^-\s*改错[：:]\s*(.*)$", block)
    if not match:
        return {}
    rest = (match.group(1) + "\n" + block[match.end():]).strip()
    stop = re.search(r"(?m)^-\s*[^\s]", rest)
    if stop:
        rest = rest[: stop.start()]
    out: dict[int, str] = {}
    for line in rest.splitlines():
        item = re.match(r"^\s*(\d+)\.\s*(.*)$", line)
        if item:
            out[int(item.group(1))] = item.group(2).strip()
    return out


def model_answer(block: str) -> dict[str, str]:
    match = re.search(r"(?m)^-\s*输出[：:]\s*(.*)$", block)
    if not match:
        return {"model": "", "checklist": ""}
    rest = block[match.end():]
    stop = re.search(r"(?m)^-\s*改错[：:]\s*$", rest)
    if stop:
        rest = rest[: stop.start()]
    model_lines: list[str] = []
    checklist_lines: list[str] = []
    for line in rest.splitlines():
        text = line.strip()
        if not text:
            continue
        if text.lower().startswith("checklist") or text.startswith("- Checklist"):
            checklist_lines.append(text)
        elif text.startswith("Model answer"):
            continue
        else:
            model_lines.append(text)
    return {"model": " ".join(model_lines), "checklist": " ".join(checklist_lines)}


def task_sections(block: str) -> dict[str, str]:
    parts = re.split(r"(?m)^###\s+([1-4])\.\s*[^\n]*\n", block)
    out: dict[str, str] = {}
    for index in range(1, len(parts), 2):
        out[parts[index]] = parts[index + 1]
    return out


def split_groups(text: str) -> list[dict[str, Any]]:
    matches = list(re.finditer(r"(?m)^##\s*第\s*(\d+)\s*(?:组|集)[：:]\s*(.+?)\s*$", text))
    groups: list[dict[str, Any]] = []
    for index, match in enumerate(matches):
        start = match.end()
        if index + 1 < len(matches):
            end = matches[index + 1].start()
        else:
            end = text.find("\n## 单词总表", start)
            if end < 0:
                end = len(text)
        content = text[start:end]
        groups.append(parse_group(int(match.group(1)), match.group(2), content))
    return groups


def parse_group(number: int, title: str, content: str) -> dict[str, Any]:
    body = block_between(content, "**正文：**", ["\n---", "**中文翻译：**", "**微型语境：**", "**覆盖表：**", "**学习任务：**"])
    translation = block_between(content, "**中文翻译：**", ["**微型语境：**", "**覆盖表：**", "**学习任务：**"])
    micro = block_between(content, "**微型语境：**", ["**覆盖表：**", "**学习任务：**", "**答案：**", "**复习建议：**"])
    coverage_block = block_between(content, "**覆盖表：**", ["**跨集复现：**", "**学习任务：**", "**答案：**", "**复习建议：**"])
    tasks_block = block_between(content, "**学习任务：**", ["**答案：**", "**复习建议：**"])
    answers_block = block_between(content, "**答案：**", ["**复习建议：**", "**复习记录：**"])
    review_block = block_between(content, "**复习建议：**", ["**复习记录：**"])

    coverage_rows = parse_table(coverage_block)
    if coverage_rows:
        coverage_rows = coverage_rows[1:]

    return {
        "number": number,
        "title": title,
        "body": [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()],
        "translation": [p.strip() for p in re.split(r"\n\s*\n", translation) if p.strip()],
        "micro": micro.strip(),
        "coverage": coverage_rows,
        "tasks": parse_tasks(tasks_block, answers_block),
        "review": review_text(review_block),
    }


def parse_tasks(tasks_block: str, answers_block: str) -> dict[str, Any]:
    sections = task_sections(tasks_block)
    cloze = numbered_items(sections.get("1", ""))
    recall = numbered_items(sections.get("2", ""))
    correction = numbered_items(sections.get("4", ""))
    cloze_answers = answer_items(answers_block, "完形")
    recall_answers = answer_items(answers_block, "回忆")
    correction_answers_map = correction_answers(answers_block)
    model = model_answer(answers_block)
    output_block = sections.get("3", "")
    output_words: list[str] = []
    quote_match = re.findall(r"`([^`]+)`", output_block)
    if quote_match:
        candidate = max(quote_match, key=lambda value: value.count(","))
        output_words = [w.strip() for w in candidate.split(",") if w.strip()]
    prompt_lines = []
    for line in output_block.splitlines():
        if "`" in line:
            break
        if line.strip():
            prompt_lines.append(line.strip())
    bank_match = re.search(r"(?m)^\*\*词库：\*\*\s*(.+)$", tasks_block) or re.search(
        r"(?m)^词库：\s*(.+)$", tasks_block
    )
    return {
        "cloze_bank": bank_match.group(1).strip() if bank_match else "",
        "cloze": [
            {"n": item["n"], "text": item["text"], "answer": cloze_answers.get(item["n"], "")}
            for item in cloze
        ],
        "recall": [
            {"n": item["n"], "text": item["text"], "answer": recall_answers.get(item["n"], "")}
            for item in recall
        ],
        "correction": [
            {"n": item["n"], "text": item["text"], "answer": correction_answers_map.get(item["n"], "")}
            for item in correction
        ],
        "output_words": output_words,
        "output_prompt": " ".join(prompt_lines),
        "model": model["model"],
        "checklist": model["checklist"],
    }


def review_text(block: str) -> str:
    lines = []
    for line in block.splitlines():
        text = line.strip()
        if text.startswith("- "):
            lines.append(text[2:])
    return " · ".join(lines)


def target_keys(word_rows: list[dict[str, str]]) -> list[str]:
    keys = []
    for row in word_rows:
        word = row.get("单词", "").strip()
        if word:
            key = cc.normalize(word)
            if key and key not in keys:
                keys.append(key)
    return keys


def form_map(groups: list[dict[str, Any]]) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for group in groups:
        for row in group["coverage"]:
            if len(row) < 2:
                continue
            target = cc.normalize(row[0])
            used = cc.normalize(row[1])
            if target and used:
                mapping[used] = target
    return mapping


def resolve_target(display: str, keys: list[str], forms: dict[str, str]) -> str | None:
    normalized = cc.normalize(display)
    if normalized in forms:
        return forms[normalized]
    if normalized in keys:
        return normalized
    for key in keys:
        if normalized in cc.variants(key):
            return key
    return None


def esc(value: str) -> str:
    return html.escape(value, quote=True)


def render_story_paragraph(paragraph: str, keys: list[str], forms: dict[str, str], warnings: list[str]) -> str:
    pieces = re.split(r"(\*\*.+?\*\*)", paragraph)
    out = []
    for piece in pieces:
        if piece.startswith("**") and piece.endswith("**"):
            display = piece[2:-2].strip()
            key = resolve_target(display, keys, forms)
            if key:
                out.append(f'<button class="w" data-w="{esc(key)}">{esc(display)}</button>')
            else:
                warnings.append(display)
                out.append(f"<strong>{esc(display)}</strong>")
        else:
            out.append(esc(piece))
    return "".join(out)


def render_table(rows: list[list[str]], header: bool = True) -> str:
    if not rows:
        return ""
    out = ["<div class=\"table-wrap\"><table>"]
    start = 0
    if header:
        out.append("<thead><tr>" + "".join(f"<th>{esc(cell)}</th>" for cell in rows[0]) + "</tr></thead>")
        start = 1
    out.append("<tbody>")
    for row in rows[start:]:
        out.append("<tr>" + "".join(f"<td>{esc(cell)}</td>" for cell in row) + "</tr>")
    out.append("</tbody></table></div>")
    return "".join(out)


def render_cloze(tasks: list[dict[str, Any]], group_number: int, bank: str = "") -> str:
    if not tasks:
        return ""
    items = []
    for item in tasks:
        question = esc(item["text"])
        answer = esc(item["answer"])
        input_html = f'<input type="text" data-answer="{answer}" aria-label="第 {item["n"]} 题答案">'
        if re.search(r"_{3,}", question):
            question = re.sub(r"_{3,}", input_html, question, count=1)
        else:
            question += " " + input_html
        items.append(f"<li>{question}</li>")
    answers = "　".join(f'{item["n"]}. {esc(item["answer"])}' for item in tasks)
    return f"""
        <div class="task cloze" data-cloze>
          <h4>1. 完形填空（{len(tasks)} 题）</h4>
          {f'<p class="cloze-bank">词库：{esc(bank)}</p>' if bank else ''}
          <ol>{''.join(items)}</ol>
          <div class="cloze-actions">
            <button class="btn primary" data-check>检查这 {len(tasks)} 题</button>
            <button class="btn ghost" data-reset>再试一次</button>
            <span class="cloze-result">填完点检查</span>
          </div>
          <details class="answers"><summary>显示答案</summary><p>{answers}</p></details>
        </div>"""


def render_recall(tasks: list[dict[str, Any]]) -> str:
    if not tasks:
        return ""
    items = "".join(f"<li>{esc(item['text'])}</li>" for item in tasks)
    answers = "　".join(f'{item["n"]}. {esc(item["answer"])}' for item in tasks)
    return f"""
        <div class="task">
          <h4>2. 回忆（{len(tasks)} 题）</h4>
          <ol>{items}</ol>
          <details class="answers"><summary>显示答案</summary><p>{answers}</p></details>
        </div>"""


def render_output(tasks: dict[str, Any], group_number: int) -> str:
    words = tasks["output_words"]
    if not words:
        return ""
    keys = [cc.normalize(word) for word in words]
    prompt = tasks["output_prompt"] or f"用下面 {len(words)} 个词写 3–5 句，围绕你的生活或工作："
    model = tasks["model"]
    checklist = tasks["checklist"]
    model_html = ""
    if model:
        model_html = f'<p>{esc(model)}</p>'
    if checklist:
        model_html += f'<p class="answers-note">{esc(checklist)}</p>'
    return f"""
        <div class="task">
          <h4>3. 输出（1 题）</h4>
          <p>{esc(prompt)} <strong>{esc(", ".join(words))}</strong></p>
          <textarea id="output-{group_number}" data-targets="{esc('|'.join(keys))}" placeholder="Write here..."></textarea>
          <div class="output-stats" data-output-stats>0 句 · 已用 0/{len(words)} 个目标词</div>
          <div class="cloze-actions">
            <button class="btn" data-copy="output-{group_number}">复制我的句子</button>
            <button class="btn ghost" data-feedback="output-{group_number}" data-feedback-targets="{esc(', '.join(words))}">复制给 AI 批改</button>
          </div>
          <fieldset class="rubric">
            <legend>交卷前自查</legend>
            <label><input type="checkbox"> 用满 {len(words)} 个目标词，词义都对</label>
            <label><input type="checkbox"> 3–5 句，句子连成一个小场景</label>
            <label><input type="checkbox"> 搭配、时态、拼写没有明显错误</label>
          </fieldset>
          <details class="answers"><summary>显示 model answer</summary>{model_html or '<p>—</p>'}</details>
        </div>"""


def render_correction(tasks: list[dict[str, Any]]) -> str:
    if not tasks:
        return ""
    items = "".join(f"<li>{esc(item['text'])}</li>" for item in tasks)
    answers = "".join(f'<li>{esc(item["answer"])}</li>' for item in tasks)
    return f"""
        <div class="task">
          <h4>4. 改错（{len(tasks)} 题）</h4>
          <ol>{items}</ol>
          <details class="answers"><summary>显示答案</summary><ol>{answers}</ol></details>
        </div>"""


def render_micro_context(block: str, keys: list[str], forms: dict[str, str], warnings: list[str]) -> str:
    if not block.strip():
        return ""
    lines = [line.strip() for line in block.splitlines() if line.strip()]
    out: list[str] = []
    in_list = False
    for line in lines:
        if line.startswith("- "):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{render_story_paragraph(line[2:].strip(), keys, forms, warnings)}</li>")
        else:
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append(f"<p>{render_story_paragraph(line, keys, forms, warnings)}</p>")
    if in_list:
        out.append("</ul>")
    return (
        '<details class="panel micro-context" open><summary>微型语境</summary>'
        '<div class="story micro-body">' + "".join(out) + "</div></details>"
    )


def render_group(group: dict[str, Any], keys: list[str], forms: dict[str, str], warnings: list[str], has_background: bool = False) -> str:
    number = group["number"]
    story_id = f"story-{number}"
    paragraphs = "".join(
        f"<p>{render_story_paragraph(paragraph, keys, forms, warnings)}</p>"
        for paragraph in group["body"]
    )
    translation = "".join(f"<p>{esc(p.replace('**', ''))}</p>" for p in group["translation"])
    coverage = render_table([["单词", "使用形式", "所在句/段", "语境义", "形式调整"]] + group["coverage"])
    tasks = group["tasks"]
    task_html = (
        render_cloze(tasks["cloze"], number, tasks.get("cloze_bank", ""))
        + render_recall(tasks["recall"])
        + render_output(tasks, number)
        + render_correction(tasks["correction"])
    )
    micro_html = render_micro_context(group.get("micro", ""), keys, forms, warnings)
    review = group["review"]
    mode_switch = f"""
        <div class="segmented mode-switch" role="group" aria-label="中文对照方式">
          <span class="mode-label">中文对照</span>
          <button class="seg is-active" data-mode="off" title="只显示英文">关</button>
          <button class="seg" data-mode="paragraph" title="每个英文段落后显示中文">逐段</button>
          <button class="seg" data-mode="sentence" title="每句英文下显示中文">逐句</button>
        </div>""" if translation else ""
    word_count = len(group["coverage"])
    return f"""
    <section class="group" id="group-{number}">
      <div class="group-head">
        <span class="group-num">{number:02d}</span>
        <div>
          <div class="station-place">GROUP {number:02d}</div>
          <h2>{esc(group["title"])}</h2>
          <p class="group-sub">{word_count} 词 · 可切换逐段/逐句中文</p>
        </div>
      </div>

      <div class="group-tools">
        {mode_switch}
        <button class="btn ghost" data-read="{story_id}">朗读英文</button>
        <span class="tap-hint">点任意英文词查有道词典</span>
      </div>

      <article class="story" id="{story_id}">
        {paragraphs}
      </article>

      {micro_html}

      <div class="translation" id="translation-{number}" hidden>
        {translation}
      </div>

      <details class="panel">
        <summary>覆盖表 · {word_count} 行</summary>
        {coverage}
      </details>

      <div class="tasks">
        <h3>学习任务</h3>
        {task_html}
        <p class="review">{esc(review)}</p>
      </div>
    </section>"""


def render_review_queue(target_count: int, row_count: int | None = None) -> str:
    return f"""
    <section class="review-queue" id="review-queue" aria-labelledby="rq-title">
      <div class="rq-head">
        <div>
          <p class="eyebrow">SPACED REVIEW</p>
          <h2 id="rq-title">复习队列</h2>
        </div>
        <div class="rq-head-actions">
          <button class="btn primary" id="rq-join">加入复习计划</button>
          <button class="btn ghost" id="rq-ics" hidden>导出日历</button>
        </div>
      </div>
      <p class="rq-status" id="rq-status">还没有加入。加入后按 Day 3 / 7 / 14 复习这 {target_count} 个词；到期词会显示在这里，可导出日历提醒。</p>
      {f'<p class="rq-note">一词多义：单词总表按 {row_count} 个义项列出；复习队列按 {target_count} 个词去重。</p>' if row_count and row_count != target_count else ''}
      <div class="rq-due" id="rq-due"></div>
      <div class="rq-other" id="rq-other" hidden></div>
      <div class="rq-output" id="rq-output" hidden>
        <h3>输出复习</h3>
        <p class="rq-status">用今天到期的词写 2–3 句：<strong id="rq-output-words"></strong></p>
        <textarea id="rq-text" placeholder="Write here..."></textarea>
        <div class="cloze-actions">
          <button class="btn" id="rq-copy">复制我的句子</button>
        </div>
      </div>
      <details class="rq-manage">
        <summary>管理复习计划</summary>
        <button class="btn ghost" id="rq-reset">清空本课复习计划</button>
        <button class="btn ghost" id="cache-clear">清空查词缓存</button>
      </details>
    </section>"""


def render_wordlist(
    word_rows: list[dict[str, str]],
    group_of: dict[str, str],
    row_aliases: list[str] | None = None,
) -> str:
    rows = []
    aliases = row_aliases or [cc.normalize(row.get("单词", "")) for row in word_rows]
    for row, key in zip(word_rows, aliases):
        word = row.get("单词", "").strip()
        group = group_of.get(cc.normalize(word), group_of.get(key, "—"))
        rows.append(
            "<tr>"
            f'<td><button class="w" data-w="{esc(key)}" data-base="{esc(cc.normalize(word))}">{esc(word)}</button></td>'
            f"<td>{esc(row.get('词性', ''))}</td>"
            f"<td>{esc(row.get('语境义', ''))}</td>"
            f"<td>{esc(group)}</td>"
            "</tr>"
        )
    return f"""
    <details class="panel" style="margin-top: 46px;">
      <summary>单词总表 · {len(word_rows)} 行（点单词看词卡）</summary>
      <div class="table-wrap">
        <table class="wordlist-table">
          <thead><tr><th>单词</th><th>词性</th><th>语境义</th><th>组</th></tr></thead>
          <tbody>{''.join(rows)}</tbody>
        </table>
      </div>
    </details>"""


def render_panel(title: str, body: str) -> str:
    if not body:
        return ""
    return f'<details class="panel"><summary>{esc(title)}</summary>{body}</details>'


def render_header(meta: dict[str, Any], target_count: int, group_count: int, has_background: bool) -> str:
    legend = '<span><i class="sw sw-target"></i>目标词</span>'
    if has_background:
        legend += '<span><i class="sw sw-bg"></i>部分背景词有内置卡</span>'
    legend += '<span><i class="sw sw-looked"></i>查过</span>'
    lede = "点带底色的目标词看本课精讲词卡；点任意英文词查有道词典。每组可切换逐段/逐句中文。"
    if has_background:
        lede += "部分背景词也有内置简版卡。"
    return f"""
  <header class="top">
    <div class="chart-bar"><span>VOCAB-STORY</span><span>READING / 01–{group_count:02d}</span><span>FIELD NOTES</span></div>
    <div class="eyebrow">vocab-story · {esc(meta['subtitle'])}</div>
    <div class="title-row">
      <h1>{esc(meta['title'])}</h1>
      <div class="coords">{esc(meta['subtitle'])}<br><span>{target_count} TARGET WORDS</span></div>
    </div>
    <p class="lede">{lede}</p>
    <div class="meta">
      <span class="pill">{esc(meta['level'])}</span>
      <span class="pill">{group_count} 组</span>
      <span class="pill">{target_count} 个目标词</span>
      <span id="progress">目标词卡 0 / {target_count}</span>
      <span class="pill" id="looked">查过 0 词</span>
    </div>
    <div class="progress-thin"><span id="progress-fill"></span></div>
    <div class="legend">{legend}</div>
    <div class="gauge" id="gauge" aria-hidden="true"></div>
    <div class="controls">
      <button class="btn ghost" id="font-down" aria-label="A− 缩小字号">A−</button>
      <button class="btn ghost" id="font-up" aria-label="A+ 放大字号">A+</button>
      <button class="btn ghost" id="print-page">打印</button>
    </div>
  </header>"""


def parse_session(text: str) -> dict[str, Any]:
    groups = split_groups(text)
    title_match = re.search(r"(?m)^#\s+(.+)$", text)
    if title_match:
        title = title_match.group(1).strip()
    elif groups:
        title = groups[0]["title"]
    else:
        title = "vocab-story"
    title = re.sub(r"^vocab-story\s*[·:：]\s*", "", title)
    subtitle = re.sub(r"\s*\d+\s*词\s*$", "", title).strip() or title
    word_rows = parse_table_rows(section_after(text, "## 单词总表"))
    input_rows = parse_table_rows(section_after(text, "## 输入检查"))
    plan_rows = parse_table_rows(section_after(text, "## 学习计划"))
    self_rows = []
    for line in section_after(text, "## 质量自检").splitlines():
        line = line.strip()
        if line.startswith("- "):
            self_rows.append(line[2:])
    return {
        "title": title,
        "subtitle": subtitle,
        "groups": groups,
        "word_rows": word_rows,
        "input_rows": input_rows,
        "plan_rows": plan_rows,
        "self_rows": self_rows,
    }


def build_glossary(word_rows: list[dict[str, str]], group_of: dict[str, str]) -> dict[str, dict[str, str]]:
    glossary: dict[str, dict[str, str]] = {}
    for row in word_rows:
        word = row.get("单词", "").strip()
        key = cc.normalize(word)
        if not key:
            continue
        sense = row.get("语境义", "").strip()
        collocation = row.get("常见搭配", "").strip()
        example = row.get("故事中的例句", "").strip()
        group = group_of.get(key, "")
        if key in glossary:
            if sense and sense not in glossary[key]["sense"]:
                glossary[key]["sense"] += "；" + sense
            if collocation and collocation not in glossary[key]["collocation"]:
                glossary[key]["collocation"] += "；" + collocation
            continue
        glossary[key] = {
            "pos": row.get("词性", "").strip() or "—",
            "sense": sense or "—",
            "collocation": collocation or "—",
            "example": example or "—",
            "group": group,
        }
    return glossary


def load_json_map(path: str | None) -> dict[str, Any]:
    if not path:
        return {}
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return {cc.normalize(key): value for key, value in data.items()}


def build_full_glossary(raw: dict[str, Any], targets: set[str]) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for key, value in raw.items():
        if key in targets:
            continue
        if isinstance(value, list) and len(value) >= 2:
            out[key] = [str(value[0]), str(value[1])]
        elif isinstance(value, dict):
            out[key] = [str(value.get("pos", "")), str(value.get("sense", ""))]
    return out


def build_phonetics(raw: dict[str, Any]) -> dict[str, str]:
    out: dict[str, str] = {}
    for key, value in raw.items():
        if isinstance(value, str):
            ipa = value
        elif isinstance(value, dict):
            ipa = value.get("us", "") or value.get("ipa", "")
        else:
            ipa = ""
        ipa = str(ipa).strip()
        if " " not in key and "-" not in key:
            ipa = ipa.split(";")[0].strip()
        if ipa:
            out[key] = ipa
    return out


def build(session_path: Path, out_path: Path, ipa_path: str | None, glossary_path: str | None, title: str | None, level: str, require_ipa: bool = False) -> dict[str, Any]:
    text = session_path.read_text(encoding="utf-8")
    data = parse_session(text)
    word_rows = data["word_rows"]
    if not word_rows:
        raise ValueError("no word list table found (## 单词总表)")
    groups = data["groups"]
    if not groups:
        raise ValueError("no groups found (## 第 N 组/集：...)")

    keys = target_keys(word_rows)
    seen_rows: set[tuple[str, ...]] = set()
    duplicate_word_rows: list[str] = []
    for row in word_rows:
        signature = tuple(
            row.get(column, "").strip()
            for column in ("单词", "词性", "语境义", "常见搭配", "故事中的例句")
        )
        if signature in seen_rows:
            duplicate_word_rows.append(row.get("单词", "").strip())
        seen_rows.add(signature)
    forms = form_map(groups)
    warnings: list[str] = []
    group_of: dict[str, str] = {}
    for group in groups:
        for row in group["coverage"]:
            if row:
                key = cc.normalize(row[0])
                if key and key not in group_of:
                    group_of[key] = f"第 {group['number']} 组"

    glossary = build_glossary(word_rows, group_of)
    row_aliases: list[str] = []
    for index, row in enumerate(word_rows, start=1):
        word = row.get("单词", "").strip()
        key = cc.normalize(word)
        alias = f"{key}#{index}" if key else f"row#{index}"
        row_aliases.append(alias)
        if key in glossary and alias not in glossary:
            base = glossary[key]
            glossary[alias] = {
                "pos": row.get("词性", "").strip() or base["pos"],
                "sense": row.get("语境义", "").strip() or base["sense"],
                "collocation": row.get("常见搭配", "").strip() or base["collocation"],
                "example": row.get("故事中的例句", "").strip() or base["example"],
                "group": base["group"],
            }
    full_glossary = build_full_glossary(load_json_map(glossary_path), set(keys))
    phonetics = build_phonetics(load_json_map(ipa_path))
    for row, alias in zip(word_rows, row_aliases):
        key = cc.normalize(row.get("单词", ""))
        if key in phonetics:
            phonetics[alias] = phonetics[key]

    groups_html = "".join(render_group(group, keys, forms, warnings, bool(full_glossary)) for group in groups)
    input_rows = data["input_rows"]
    if input_rows:
        has_verdict = any(row.get("判定", "").strip() for row in input_rows)
        if has_verdict:
            input_header = ["原词", "判定", "问题/依据", "建议", "是否采用"]
            input_body = [
                [
                    row.get("原词", ""),
                    row.get("判定", ""),
                    row.get("问题/依据") or row.get("问题", ""),
                    row.get("建议", ""),
                    row.get("是否采用", ""),
                ]
                for row in input_rows
            ]
        else:
            input_header = ["原词", "问题", "建议", "是否采用"]
            input_body = [
                [row.get("原词", ""), row.get("问题", ""), row.get("建议", ""), row.get("是否采用", "")]
                for row in input_rows
            ]
        input_html = render_table([input_header] + input_body)
    else:
        input_html = ""
    plan_html = render_table([["组", "主题", "词数", "单词"]] + [
        [row.get("组", ""), row.get("主题", ""), row.get("词数", ""), row.get("单词", "")]
        for row in data["plan_rows"]
    ]) if data["plan_rows"] else ""
    self_html = "<ul>" + "".join(f"<li>{esc(item)}</li>" for item in data["self_rows"]) + "</ul>" if data["self_rows"] else ""
    wordlist_html = render_wordlist(word_rows, group_of, row_aliases)

    main = (
        render_panel("输入检查", input_html)
        + render_panel("学习计划", plan_html)
        + groups_html
        + render_review_queue(len(keys), len(word_rows))
        + wordlist_html
        + render_panel("质量自检", self_html)
    )

    meta = {
        "title": title or data["title"],
        "subtitle": re.sub(r"\s*\d+\s*词\s*$", "", title or data["title"]).strip() or (title or data["title"]),
        "level": level,
    }
    header = render_header(meta, len(keys), len(groups), bool(full_glossary))
    footer = (
        f"{esc(meta['title'])} · {len(word_rows)} 个目标词 · 逐段/逐句中文 + 完形 + 输出自查 + 复习队列。"
        "目标词有本课精讲卡；其他词点开查有道词典中文释义（只把单词发给有道）；点“有道详情”会打开新标签。"
        "发音优先使用系统英文语音；没有时回退到有道 dictvoice（试用，会把单词发给有道）。"
    )
    wrap = f"""
<div class="wrap" id="top">
{header}

  <div class="layout">
    <main>
{main}
    </main>
  </div>

  <footer class="foot">
    {footer}
  </footer>
</div>"""

    template = TEMPLATE.read_text(encoding="utf-8")
    def json_for_script(value: Any) -> str:
        return (
            json.dumps(value, ensure_ascii=False)
            .replace("<", "\\u003c")
            .replace(">", "\\u003e")
            .replace("&", "\\u0026")
        )

    session_id = hashlib.sha1(text.encode("utf-8")).hexdigest()[:10]
    payload = {
        "{{WRAP}}": wrap,
        "__PAGE_TITLE__": esc(f"{meta['title']} · vocab-story"),
        "__SESSION_ID__": json_for_script(session_id),
        "__TARGET_COUNT__": json_for_script(len(keys)),
        "__GLOSSARY__": json_for_script(glossary),
        "__FULL_GLOSSARY__": json_for_script(full_glossary),
        "__PHONETICS__": json_for_script(phonetics),
    }
    # Replace template markers before inserting user content. Replacing them
    # after {{WRAP}} lets a session containing a marker like __GLOSSARY__
    # inject raw JSON into an HTML attribute.
    html_out = template
    for marker, value in payload.items():
        if marker == "{{WRAP}}":
            continue
        html_out = html_out.replace(marker, value)
    html_out = html_out.replace("{{WRAP}}", wrap)
    html_out = "\n".join(line.rstrip() for line in html_out.splitlines()) + "\n"
    out_path.write_text(html_out, encoding="utf-8")

    total_cloze = sum(len(group["tasks"]["cloze"]) for group in groups)
    groups_with_translation = sum(1 for group in groups if group["translation"])
    groups_with_output = sum(1 for group in groups if group["tasks"]["output_words"])
    story_keys = {html.unescape(value) for value in re.findall(r'data-w="([^"]+)"', groups_html)}
    micro_blocks = re.findall(
        r'<details class="panel micro-context".*?</details>', groups_html, re.S
    )
    micro_keys = {
        html.unescape(key)
        for block in micro_blocks
        for key in re.findall(r'data-w="([^"]+)"', block)
    }
    missing_story = sorted(set(keys) - story_keys)
    missing_targets = sorted(set(keys) - story_keys - micro_keys)
    cloze_missing = [
        f"group {group['number']} item {item['n']}"
        for group in groups
        for item in group["tasks"]["cloze"]
        if not item.get("answer", "").strip()
    ]
    multi_blank = [
        f"group {group['number']} item {item['n']}"
        for group in groups
        for item in group["tasks"]["cloze"]
        if len(re.findall(r"_{3,}", item.get("text", ""))) > 1
    ]
    cloze_missing_blank = [
        f"group {group['number']} item {item['n']}"
        for group in groups
        for item in group["tasks"]["cloze"]
        if not re.search(r"_{3,}", item.get("text", ""))
    ]
    correction_missing = [
        f"group {group['number']} item {item['n']}"
        for group in groups
        for item in group["tasks"]["correction"]
        if not item.get("answer", "").strip()
    ]
    cloze_short_context = [
        f"group {group['number']} item {item['n']}"
        for group in groups
        for item in group["tasks"]["cloze"]
        if item.get("text", "").strip()
        and len(re.findall(r"[A-Za-z]+", re.sub(r"_{3,}", " ", item.get("text", "")))) < 3
    ]
    recall_empty = [
        f"group {group['number']} item {item['n']}"
        for group in groups
        for item in group["tasks"]["recall"]
        if len(re.sub(r"_{3,}", "", item.get("text", "")).strip(" .;→")) < 2
    ]
    output_duplicate = [
        f"group {group['number']}"
        for group in groups
        if len(keys) >= 3
        and len(group["tasks"]["output_words"]) != len({cc.normalize(word) for word in group["tasks"]["output_words"]})
    ]
    reserved_markers = [marker for marker in RESERVED_MARKERS if marker in text]
    placeholders = [
        marker for marker in RESERVED_MARKERS
        if marker in html_out
    ]
    ipa_missing = (
        [key for key in keys if key not in phonetics]
        if ipa_path
        else (list(keys) if require_ipa else [])
    )
    checks = {
        "groups": len(groups),
        "targets": len(keys),
        "target_rows": len(word_rows),
        "duplicate_word_rows": duplicate_word_rows,
        "story_targets": len(story_keys),
        "missing_story_targets": missing_story,
        "micro_targets": sorted(micro_keys),
        "missing_targets": missing_targets,
        "wordlist_rows": wordlist_html.count('<button class="w"'),
        "cloze_inputs": groups_html.count('data-answer="'),
        "mode_switches": groups_html.count('class="segmented mode-switch"'),
        "output_tasks": groups_html.count('id="output-'),
        "review_queue": 'id="review-queue"' in html_out,
        "ipa_targets": (len(keys) - len(ipa_missing)) if ipa_path else 0,
        "ipa_missing": ipa_missing,
        "ipa_required": require_ipa,
        "cloze_missing_answers": cloze_missing,
        "cloze_missing_blank": cloze_missing_blank,
        "cloze_short_context": cloze_short_context,
        "correction_missing_answers": correction_missing,
        "multi_blank_cloze": multi_blank,
        "recall_empty": recall_empty,
        "output_duplicate": output_duplicate,
        "reserved_markers": reserved_markers,
        "placeholders_left": placeholders,
        "bytes": len(html_out.encode("utf-8")),
    }
    errors: list[str] = []
    if warnings:
        errors.append("unresolved bold targets: " + ", ".join(warnings))
    if checks["wordlist_rows"] != len(word_rows):
        errors.append("wordlist row count mismatch")
    if duplicate_word_rows:
        errors.append("duplicate word rows: " + ", ".join(duplicate_word_rows))
    if checks["cloze_inputs"] != total_cloze or total_cloze == 0:
        errors.append("cloze input count mismatch")
    if cloze_missing:
        errors.append("cloze answers missing: " + ", ".join(cloze_missing))
    if cloze_missing_blank:
        errors.append("cloze items missing a blank: " + ", ".join(cloze_missing_blank))
    if cloze_short_context:
        errors.append("cloze items have too little context: " + ", ".join(cloze_short_context))
    if correction_missing:
        errors.append("correction answers missing: " + ", ".join(correction_missing))
    if multi_blank:
        errors.append("cloze items with multiple blanks: " + ", ".join(multi_blank))
    if recall_empty:
        errors.append("recall items missing context: " + ", ".join(recall_empty))
    if output_duplicate:
        errors.append("output word lists contain duplicates: " + ", ".join(output_duplicate))
    if reserved_markers:
        errors.append("reserved template markers in session content: " + ", ".join(reserved_markers))
    if missing_targets:
        errors.append("targets not in story or micro-context: " + ", ".join(missing_targets))
    if groups_with_translation != len(groups):
        errors.append("some groups have no Chinese translation")
    if checks["mode_switches"] != groups_with_translation:
        errors.append("mode switch count mismatch")
    if groups_with_output != len(groups):
        errors.append("some groups have no output task")
    if checks["output_tasks"] != groups_with_output:
        errors.append("output task count mismatch")
    if not checks["review_queue"]:
        errors.append("review queue missing")
    if placeholders:
        errors.append("template placeholders left")
    if require_ipa and not ipa_path:
        errors.append("--require-ipa requires --ipa")
    if ipa_missing and require_ipa:
        errors.append("target IPA missing: " + ", ".join(ipa_missing))
    checks["errors"] = errors
    checks["ok"] = not errors

    return {
        "out": str(out_path),
        "targets": len(keys),
        "target_rows": len(word_rows),
        "groups": len(groups),
        "background": len(full_glossary),
        "ipa": len(phonetics),
        "warnings": warnings,
        "checks": checks,
        "ok": checks["ok"],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build a standalone HTML reading page from a vocab-story session.")
    parser.add_argument("--session", required=True, help="session Markdown file")
    parser.add_argument("--out", required=True, help="output HTML file")
    parser.add_argument("--ipa", help="IPA JSON map, e.g. from scripts/fetch_ipa.py")
    parser.add_argument("--glossary", help="optional background glossary JSON")
    parser.add_argument("--title", help="override page title")
    parser.add_argument("--level", default="B1–B2", help="level label")
    parser.add_argument("--require-ipa", action="store_true", help="fail when a target has no IPA entry")
    parser.add_argument("--verify", action="store_true", help="exit non-zero when structural checks fail")
    args = parser.parse_args(argv)

    try:
        result = build(Path(args.session), Path(args.out), args.ipa, args.glossary, args.title, args.level, args.require_ipa)
    except Exception as exc:  # noqa: BLE001
        print(f"BUILD FAILED: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False))
    if args.verify and not result.get("ok"):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
