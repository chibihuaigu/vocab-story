# Real-model outputs

这些文件是真实模型生成的证据，不是 fixture。

> **历史说明（2026-12-09）：** 下面多数文件写在当前规则之前：其中一些文件的 5 列 `## 输入检查`/A-B-C-D 行是 2026-12-09 为通过当前闸门补的，仍按历史输出看待；`v3-daily-10.md` 的“脚本已运行”也是生成时未实际运行。复习记录已补到这些历史文件。它们保留作历史证据；新 session 必须按当前 `templates/session-card.md` 和 `references/prompt.md` 生成。

- `current-daily-10.md` — 2026-12-09 用当前 prompt 重新生成，2026-12-12 修订覆盖位置/改错/日期；含 5 列 `## 输入检查`（`overdue` B）、复习记录，严格检索闸门通过。
- `v3-daily-10.md` — 用旧版 `references/prompt.md` 对 `tests/cases/daily-10.txt` 生成（历史）。
- `v3-business-10.md` — 对 `tests/cases/business-10.txt` 生成（职场术语，full 模式）。
- `v3-mixed-12-ep2.md` — 第 2 集：`mixed-12` 的 12 个新词 + 复用 `daily-10` 的 3 个旧词（跨集复习测试）。注意：HTML 单词表/复习队列会保留 3 个复现词（共 15 行），覆盖检查只按 12 个本集新词计算。
- `v3-errors-8.md` — 含拼写/释义错误 + `bank` 双义；用修正词表核对。
- `v3-polysemy-8.md` — `bank` + `coach` 各双义。
- `v3-unrelated-8.md` — 8 个跨领域词（单世界，无微型语境）。
- `v3-hard-8.md` — 8 个抽象难词。
- Full 模式真实生成必须同时产出 HTML（pipeline 构建并在浏览器打开）；只交 Markdown 记为失败，除非用户明确说不要 HTML。
- 每次重跑请新建文件名，不要覆盖旧结果；旧结果是调参依据。

检查：

```bash
python3 scripts/check_coverage.py \
  --words tests/cases/daily-10.txt \
  --session tests/real/v3-daily-10.md
```

脚本通过不代表故事自然；还要人读一遍。

## 2026-12-06 观察

`v3-daily-10.md` 的质量自检里写了“脚本已运行”，但生成它的 agent 并没有实际执行命令。我们事后手动运行：

```text
PASS
Coverage: 10/10 (100.0%)
Density: 5.45%
```

结果是真的，但“自报已运行”这个行为是错的。以后必须由 orchestrator 实际跑脚本并粘贴输出，不能相信模型自报。

## 2026-12-06 观察：business-10

`v3-business-10.md` 的生成方同样写了“脚本已运行”，并粘贴了 stdout。这次 orchestrator 独立重跑，输出完全一致：

```text
PASS
Coverage: 10/10 (100.0%)
Density: 4.80% (target 3.0%-6.0%)
Words: 229; target occurrences: 11
```

> 2026-12-09 正文修订后，当前脚本输出为 4.70% / 234 词；上面是 12-06 的原始观察。

结论：full 模式里“必须粘贴真实 stdout”这条规则有效——至少在这组里，模型没有虚报。人工读稿：故事自然，10 个术语全部保持原形；`compliance stays safe` 搭配偏松，更自然的是 `we stay compliant`。

## 2026-12-06 观察：mixed-12 第 2 集（跨集复现）

- 独立重跑：`PASS`，12/12，4.15%，289 词 / 12 次新词
- 真实密度（含 3 个复用旧词）：15 次 / 289 词 = 5.19%
- 3 个旧词都在新语境出现：`commute` 从“四十分钟回家”变成“步行十二分钟上班”，`overdue` 从“借书逾期”变成“报告逾期”，`cozy` 从“家里沙发”变成“办公室靠窗角落”
- `ran / analysis / analyses / decision / prioritise / follow-up` 全部按要求保留；`bank` 只取“银行”一个义项
- 口径问题（已处理）：脚本现在额外打印 `Recycled: ...` 和 `Density incl. recycled: 5.19% (info only)`；3%–6% 的硬门仍按本组 12 个新词计算
- 注意：`v3-mixed-12-ep2.md` 里的 `检查输出` 是生成当时的 stdout；脚本升级后会多打印上面两行

## 2026-12-06 历史规则测试（v3/v4 过渡）

| 文件 | 检查 | 关键结果 |
|---|---|---|
| `v3-errors-8.md` | PASS（修正词表） | 8/8，5.91%，220 词；输入检查抓 2 拼写 + 1 释义；`bank` 2 义 2 行；原错拼词表会 FAIL 7/8（87.5%） |
| `v3-polysemy-8.md` | PASS | 8/8，3.94%，254 词；`bank`/`coach` 各 2 义，覆盖表 10 行；每个义项首次出现都加粗 |
| `v3-unrelated-8.md` | PASS | 8/8，4.89%，266 词；单世界；`quantum` 作为公司标签接上 `prejudice` 线；无微型语境 |
| `v3-hard-8.md` | PASS | 8/8，3.29%，243 词；非目标词审计为 B2 内；`advocate → advocated` 已登记 |

- `errors-8` 用原错拼词表跑会 FAIL 7/8（`recieve`/`enviroment`），这是预期；规则已要求用修正词表或映射核对。
- `polysemy-8` 的生成方警告 `parse_words` 会被 `| 释义` 卡住；实际 `normalize` 会剥掉释义，脚本 PASS。再次说明不能信模型自报。
- 测试还发现“第二个义项首次出现”没加粗；规则已补成“每个义项的首次出现都加粗”，`v3-errors-8.md` 已按规则修正。
- 全部 4 组都人工读过：故事自然，没有明显词表串烧；`v3-unrelated-8.md` 的 `quantum` 是最弱的一环，但仍由剧情承载。
