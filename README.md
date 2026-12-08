# vocab-story / 词文串学

[![tests](https://github.com/chibihuaigu/vocab-story/actions/workflows/test.yml/badge.svg)](https://github.com/chibihuaigu/vocab-story/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![version](https://img.shields.io/github/v/tag/chibihuaigu/vocab-story?label=version)](https://github.com/chibihuaigu/vocab-story/tags)

把一份英文单词表变成一次**学习闭环**：故事 → 覆盖核对 → 提取练习 → 间隔复习。

不是“写一篇包含单词的文章”。故事只是输入阶段；真正让词留下来的是后面的回忆和输出。

## 30 秒安装（把这句话发给你的 AI）

```text
请把 https://github.com/chibihuaigu/vocab-story 安装到你的 skills 目录
（方法见仓库里的 INSTALL.md），文件夹名保持 vocab-story，确认 SKILL.md 在根目录；
不要改仓库内容；如果目录已存在，先问我，不要覆盖；装完告诉我装在哪，并提醒我开新会话。
```

适用于 Claude Code / OpenCode 等能读写本地文件的 AI。手机豆包的安装说法见 [INSTALL.md](INSTALL.md)。

## 这是什么

一个可复用的 agent skill，也可以当作普通提示词使用。

- `SKILL.md` — skill 的入口：触发条件、流程、质量门。
- `references/prompt.md` — 完整提示词，可直接粘贴到任何聊天模型。
- 词表体检 — 收到词表先按 A 常用 / B 偏窄 / C 不建议 / D 待确认 判断常用度与时代性；C/D 先确认，避免过时、生造或中式表达。
- `references/prompt-lite.md` — 手机轻量版，一次一组，不假装跑脚本。
- `references/learning-design.md` — 为什么这样设计，附研究依据。
- `references/cefr.md` — 难度和密度速查。
- `references/review.md` — 独立语义/质量复检清单（生成后、构建前）。
- `scripts/check_coverage.py` — 确定性检查：漏词、密度、结构、覆盖表、检索覆盖（`--require-practice`）；有复现词时额外报告含复现词密度（仅参考）。
- `scripts/build_html.py` — 把 session card 构建成独立 HTML 阅读页（整词高亮、词卡、逐段/逐句中文、完形、输出自查、复习队列）。
- `scripts/pipeline.py` — 一条命令跑覆盖 + 构建 + 结构检查（快速路径）。
- `scripts/benchmark.py` — 可重复的确定性流水线基准。
- `scripts/fetch_ipa.py` — 可选：构建前抓取美式音标并缓存。
- `scripts/export_anki.py` — 导出 Anki/CSV。
- `templates/session-card.md` — 输出模板。
- `templates/reader.html` — HTML 阅读页模板；由 `build_html.py` 注入数据，不要手改生成页。目标词卡是精讲数据；正文所有英文词默认可点，非目标词查有道词典中文释义（JSONP），结果缓存；目标词卡额外提供“有道词典”按钮。
- `tests/` — 测试用例、fixture、baseline 协议、真实模型输出。
- `INSTALL.md` — 安装、更新、卸载，含豆包手机端。
- `CHANGELOG.md` — 版本记录。
- `PUBLISH.md` — 发布清单与隐私检查。
- `LICENSE` — MIT。

## 快速开始

### 在 OpenCode / Claude Code 里用

如果已经建立软链接，直接说：

```text
用 vocab-story 处理这组词：
commute, groceries, receipt, laundry, neighbor, borrow, overdue, cozy, stain, leftover
```

如果没有软链接：

```bash
# 在仓库根目录执行
ln -s "$(pwd)" ~/.config/opencode/skills/vocab-story
```

Claude Code 用：

```bash
# 在仓库根目录执行
ln -s "$(pwd)" ~/.claude/skills/vocab-story
```

### 在普通聊天里用

把 `references/prompt.md` 粘贴到对话开头，再贴单词表。

手机端用 `references/prompt-lite.md`，一次 8–12 个词。

### 在手机上装成 skill

**豆包（手机 / 电脑）**

手机豆包在“专家/工作”模式里直接说：

```text
帮我把这个 GitHub 仓库安装成技能：https://github.com/<你的用户名>/vocab-story
```

按提示允许一次；它会把仓库拉到技能目录并读取 `SKILL.md`。装完新开一个对话。

电脑版豆包工作：技能·连接器·伙伴 → 我的技能 → `+` → 上传技能，选包含 `SKILL.md` 的文件夹，或上传 `dist/vocab-story.zip`。

豆包要求 `SKILL.md` 直接位于压缩包根目录（不能是 `vocab-story/SKILL.md`）；`name` 1–64 字符、`description` ≤300 字符、整包 ≤16MB。如果需要 zip 上传，按 `dist/README.md` 里的命令在本地生成 `dist/vocab-story.zip`（`SKILL.md` 在根目录）。

**Claude / Gemini / ChatGPT**

- Claude：Customize → Skills → 上传 zip；或在聊天里说“Add this skill for me”并附 `SKILL.md`。
- Gemini：Customize → Skills → Create / Upload。
- ChatGPT：Plugins → 安装包含 skill 的 plugin；注意有些 plugin 是 Desktop only。

装好后用这组词验一次：

```text
用 vocab-story 处理这组词：commute, groceries, receipt, laundry, neighbor, borrow, overdue, cozy
```

不同平台的脚本能力不同。手机端优先用 Lite 模式；不要假设 `check_coverage.py` 一定跑了。

## 跑测试

```bash
cd /path/to/vocab-story
python3 tests/run_tests.py
```

检查一个 session：

```bash
python3 scripts/check_coverage.py \
  --words tests/cases/daily-10.txt \
  --session tests/fixtures/daily-10-session.md \
  --require-practice
```

导出 HTML 阅读页：

```bash
python3 scripts/pipeline.py \
  --session tests/fixtures/daily-10-session.md \
  --words tests/cases/daily-10.txt \
  --out /tmp/daily.html
```

可选：先抓音标再构建：

```bash
python3 scripts/fetch_ipa.py --words tests/cases/daily-10.txt --out /tmp/ipa.json
python3 scripts/pipeline.py \
  --session tests/fixtures/daily-10-session.md \
  --words tests/cases/daily-10.txt \
  --out /tmp/daily.html \
  --ipa /tmp/ipa.json
```

导出 Anki：

```bash
python3 scripts/export_anki.py \
  --session tests/fixtures/daily-10-session.md \
  --out /tmp/anki.csv
```

## 设计原则

1. 自然英文优先；不为覆盖牺牲搭配。
2. 覆盖是 session 级别，不是“全部塞进一篇故事”。
3. 故事后必须接提取和输出。
4. 词要在后续故事里复现，而不是只背一次。
5. 能自动检查的交给脚本；文采和自然度留给人/模型评审。
6. 目标词是唯一的新词；非目标词必须不超过学习水平，专有/具体名词可略高但要能猜。
7. 词表有拼写、释义、词性错误要指出，不悄悄改；多义默认一个，B2+ 最多两个、分语境。
8. 10 是默认不是配额；难词偏 8–10；不相关的词用微型语境或分开的故事世界。
9. 目标是“在新语境里用得出”，不是“故事写完”。

## 当前状态

- v3 提示词、SKILL.md、脚本、模板、测试 fixture 已建立。
- `python3 tests/run_tests.py` **21/21 通过**。
- v2 baseline（daily-10）：覆盖 10/10，密度 5.91%，故事自然。
- v2 baseline（mixed-12）：覆盖 12/12，密度 5.75%，形式/多义处理正常。
- v3 真实生成（daily-10）：覆盖 10/10，密度 5.45%；故事自然，练习可用。
- v3 真实生成（business-10）：覆盖 10/10，密度 4.80%；10 个术语全部保持原形。
- v3 第 2 集（mixed-12 + 复用 daily-10 三个旧词）：覆盖 12/12，脚本密度 4.18%，含复现词 5.23%；`analysis`/`analyses`、`ran`、`prioritise` 都按列表形式保留。
- v2 baseline（business-10）：覆盖 10/10，密度 4.05%；机械检查通过，但 10 个术语按列表顺序逐个进场，自然度弱于 v3。
- v4 规则测试（2026-12-06）：含错误 8/8、4.50%；双多义 8/8、3.94%；跨领域 8/8、4.89%；抽象难词 8/8、3.29%。四组全部 PASS。
- 说明：三组 v3 输出都通过，v2 本身已经很强；skill 的增量主要在整合自然度、复习闭环、脚本校验、批量和双端，不是“修复漏词”。v4 规则测试验证了词表纠错、非目标词审计、多义分语境和不相关词处理。
- 本地安装：OpenCode 软链加载通过；豆包 zip 已按官方规范重打（`SKILL.md` 在根目录，49 个条目，约 99KB）。
- 公开仓库：`https://github.com/chibihuaigu/vocab-story`（PUBLIC；手机豆包可直接 clone 安装）。
- 下一步：手机豆包安装验证；电脑版豆包兜底；多模型对比；自主跨集规划测试。
- 开发交接在本地 `HANDOFF.md`（不随仓库发布）；发布与隐私检查见 `PUBLISH.md`。

## 许可证

MIT。见 [LICENSE](LICENSE)。

## 目录

```text
vocab-story/
  SKILL.md
  README.md
  HANDOFF.md
  AGENTS.md
  references/
  scripts/
  templates/
  tests/
  dist/
```
