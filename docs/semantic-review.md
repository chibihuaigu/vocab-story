# 语义评审 / Semantic Review

> 这是 **AI 语义裁决（AI-adjudicated）**，不是人类母语者认证，也不是学习者效果实验。
> 日期：2026-12-12 · 范围：`tests/real/current-daily-10.md`（线上 demo 的源文件）
> 标准：`references/review.md` + CEFR B1 + 下列 C1–C8。

## 评审方式

三个独立评审流，互不共享结论：

- **A — 英文/义项/自然度**：逐词检查义项、词性、搭配、自然度、非目标词难度。
- **B — 中文/回译**：把五段中文回译成英文，与原文逐段对照；检查术语和练习说明。
- **C — 盲做练习**：只给去除答案后的题目包，让新的 B1 评审者独立完成完形、回忆、改错、输出；不知道答案键。共跑两轮（C1/C2），用于发现歧义。

评分：0 = blocker，1 = 需修，2 = 可接受。`PASS` 要求没有 blocker/major；“minor”是风格或可选润色，不影响通过。

## 最终评分

| 标准 | A | B | C | 结论 |
|---|---:|---:|---:|---|
| C1 目标义项/词性 | 2 | 2 | 2 | pass |
| C2 英文自然度/连贯 | 2 | 2 | 2 | pass（A 初审的 5 个 minor 已修） |
| C3 非目标词难度 | 2 | — | 2 | pass |
| C4 搭配/语法 | 2 | 2 | 2 | pass |
| C5 覆盖/位置证据 | 2 | 2 | 2 | pass（`stain` 第二个位置已改为第 3 段第 3 句） |
| C6 中文忠实度/回译 | — | 2 | — | pass（B 初审的 minor 已修） |
| C7 中文自然度/术语 | — | 2 | — | pass |
| C8 练习可答/答案唯一 | 2 | 2 | 2 | pass（见下表） |

**Verdict：AI-adjudicated PASS。Blockers: none. Majors: none.**

## 盲做练习结果

题目包不包含答案键；C1/C2 独立完成，答案与当前答案键一致：

| 题型 | 答案 | 结果 |
|---|---|---|
| 完形 1–5 | commute / groceries / stain / overdue / receipt | 5/5 |
| 回忆 1–5 | laundry / neighbor / borrow / cozy / leftover | 5/5 |
| 改错 1 | borrow a ladder **from** my neighbor | 通过（`to → from`） |
| 改错 2 | The laundry **is** still in the basket | 通过 |
| 改错 3 | There **is** a lot of leftover soup in the fridge | 通过（`are → is`，soup 不可数） |
| 输出 | 5/5 目标词，4 句连贯小场景 | 通过 |

盲测发现的歧义已处理：

- 改错 1 的 `lend` 改写会改变原意；答案只取最小修复 `to → from`。
- 改错 3 改为 `leftover soup`，避免 `leftovers` 名词化替代形容词目标。
- `cozy` 提示写明“c 开头、4 个字母、美式拼写”，排除 `cosy`。
- 完形 3 的 `spot/mark` 由词库限制为 `stain`；词库本身就是约束条件。

## 已解决的主要问题

- `borrow`/`stain` 覆盖位置；`stain` 第二处改为第 3 段第 3 句。
- `Mrs. Ortiz` 的笑有了可见触发（看到衬衫上的棕色痕迹）。
- `laundry from the morning` → `laundry from that morning`；总表例句同步。
- `shelf label` → `price tag under the apples`。
- 中文翻译：补 `下班回家`、保留 `篮子里`、`棕色痕迹`、`醋`、`膝盖`、`舒适温暖`、`实际`；练习说明改为“在下面的句子中填入”。
- 回忆 3 去掉 `临时`，避免把 `borrow` 限窄；回忆 4/5 的提示与词性一致。
- 改错 1/3 各保留一个明确错误；`leftovers` 注已删除。

## 剩余 minor（不阻断）

- `下班回家的通勤` 略有语义重复；若更重简洁可写“下班回家花了一个小时”，但会弱化 `commute` 的名词呈现。
- 中文 `放在篮子里的待洗衣物还在篮子里` 有“篮子”回声；可改“还在原处”。
- `靠在他门口` 的“靠”是合理但不必要的姿态补足。
- `charged three` 的省略在 B1 可懂；写成 `charged three dollars` 更稳。
- 这些是风格选择，不改变语义答案或练习可答性。

## 这个评审能证明什么、不能证明什么

**能证明（在 AI 评审标准内）**：当前示例的目标义项、英文自然度、中文回译忠实度、术语一致、练习可答性和答案键在三位独立评审流下通过；盲做与答案键一致。

**不能证明**：人类母语者的直觉、专业翻译认证、不同地区变体、真人学习保持率（RCT/延迟后测）、屏幕阅读器/真机体验。把它们标成 `Reviewed (AI)` 或 `Unknown`，不冒充 `Empirical`。

## 复现

1. 从 `tests/real/current-daily-10.md` 去掉 `**答案：**` 到 `**复习建议：**` 之间的内容，得到盲测包。
2. 用 `references/review.md` 和本页 C1–C8 给三个独立评审流；C 不读答案键。
3. 对照 `check_coverage.py`、`check_consistency.py` 和 `check_js.py` 的机械结果。
4. `python3 scripts/verify_release.py` 必须 PASS；本文件被列为发布 artifact。
