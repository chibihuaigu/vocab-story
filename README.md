# vocab-story

[![tests](https://github.com/chibihuaigu/vocab-story/actions/workflows/test.yml/badge.svg)](https://github.com/chibihuaigu/vocab-story/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![version](https://img.shields.io/github/v/tag/chibihuaigu/vocab-story?label=version)](https://github.com/chibihuaigu/vocab-story/tags)

把一份英文单词表变成一次**学习闭环**：故事 → 覆盖核对 → 提取练习 → 间隔复习。

不是“写一篇包含单词的文章”。故事只是输入阶段；真正让词留下来的，是后面的回忆、输出和间隔复习。

## 先看成品

- **在线示例**：<https://chibihuaigu.github.io/vocab-story/>
- **本地预览**：下载 `docs/demo.html`，用浏览器打开。
- **真实课程文本**：`tests/real/` 里的 Markdown 是历史模型输出，不是手写样稿；其中部分文件写在当前规则之前，`tests/real/README.md` 有说明。

## 为什么不是又一个 AI 故事生成器

- **覆盖和练习做了机械核对**：`check_coverage.py` 检查是否漏词、密度是否在 3%–6%、每个目标词是否进入检索任务；语义和自然度仍需独立复检。
- **不是只给故事**：每课包含中文翻译、覆盖表、完形、回忆、输出、改错和复习队列。
- **能落到 HTML**：生成的阅读页有目标词卡、IPA、逐段/逐句中文、完形检查、输出自查和复习队列；手机也能读。
- **词表先体检**：收到词表先判断拼写/释义/常用度；常用度分 A 常用 / B 偏窄 / C 不建议 / D 待确认，C/D 会先问你，不悄悄改词。

## 和常见方案的区别

| | vocab-story | Anki | Readlang / 阅读插件 | 一般 AI 故事工具 |
|---|---|---|---|---|
| 输入 | 你的指定词表 | 你自己制卡 | 你正在读的文章 | 一个主题或词表 |
| 强项 | 指定词表覆盖 + 检索练习 + HTML | 长期间隔复习 | 阅读沉浸和查词 | 快速生成故事 |
| 弱项 | 不是完整 SRS 管理器 | 不生成课程/故事 | 不保证覆盖你的词表 | 覆盖和练习常靠“看起来有” |
| 适合 | 老师发的词、考试词、工作词 | 已有一批卡、想长期复习 | 大量阅读、顺带记词 | 想快速看个故事 |

它不是 Anki 的替代品：复习队列只覆盖当前课程，长期记忆管理仍建议配合 Anki/日历。

## 适合谁 / 不适合谁

**适合：**

- 默认按 **B1–B2** 设计；A1/A2 请用更简单的词表，C1 学术/专业词单组控制在 6–10 个。
- 有自己词表的人：老师发的单元词、考试生词、工作里的专业词、读书时摘下来的词。
- 想把“背单词”变成“读一篇 + 做几道题 + 过几天回来复习”的人。
- 愿意用 Claude Code / OpenCode / 豆包等 agent 工具，或愿意把提示词粘到聊天模型里的人。

**不适合：**

- 想完全零门槛、打开即用的纯 App 用户；这个项目需要 agent 或手动粘提示词。
- 只想看故事、不做练习的人。
- 期待“已经做过学习者实验、保证提分”的人；本仓库目前是**设计依据 + 结构验证**，不是效果实验报告。

## 最快先试：不用安装

把 `references/prompt-lite.md` 的内容复制到任意能处理长提示词的聊天模型，再贴你的词表：

```text
请按下面这份提示词，用我给的词做一课：

（这里粘贴 references/prompt-lite.md 的内容）

单词：commute, groceries, receipt, laundry, neighbor, borrow, overdue, cozy
水平：B1
目标：能在新语境里用出来
```

Lite 模式**只输出 Markdown**，不跑脚本、不生成 HTML；它会明确写“脚本未运行”。

## 安装：桌面 agent（约 1–2 分钟）

**前置条件：**

- 能读写本地文件的 agent（Claude Code / OpenCode 等）。
- 想用 Full 模式（脚本校验 + HTML）时，需要 Python 3.9+。
- 需要联网时，只用在你主动查词/抓音标/调用模型的地方；见“隐私与联网”。

把这句话发给你的 AI：

```text
请把 https://github.com/chibihuaigu/vocab-story 安装到你的 skills 目录
（方法见仓库里的 INSTALL.md），文件夹名保持 vocab-story，确认 SKILL.md 在根目录；
不要改仓库内容；如果目录已存在，先问我，不要覆盖；装完告诉我装在哪，并提醒我开新会话。
```

手动安装（OpenCode）：

```bash
git clone https://github.com/chibihuaigu/vocab-story.git \
  ~/.config/opencode/skills/vocab-story
```

Claude Code 把路径换成 `~/.claude/skills/vocab-story`。

如果你是从**源码仓库**试用，想软链接而不是 clone：

```bash
mkdir -p ~/.config/opencode/skills
ln -sfn "$(pwd)" ~/.config/opencode/skills/vocab-story
```

如果目标位置已经有同名目录，先确认里面是什么，不要直接覆盖。

### 手机 / 豆包

手机豆包安装是**实验性路径，尚未在真机验证**。优先用上面的 Lite 模式；Full 模式需要能跑 Python 的环境。

电脑版豆包可以上传包含 `SKILL.md` 的文件夹；`dist/vocab-story.zip` 不在 clone 里，需要按 `dist/README.md` 在本地构建，或从 Release 附件获取（如果已上传）。

## 第一次用

```text
用 vocab-story 处理这组词：
commute, groceries, receipt, laundry, neighbor, borrow, overdue, cozy, stain, leftover
```

它会按「输入检查 → 学习计划 → 故事 → 覆盖表 → 完形 / 回忆 / 输出 / 改错 → 复习」给一组完整材料。

## Full / Lite

| | Full | Lite |
|---|---|---|
| 环境 | 能跑 Python 的桌面 agent | 手机聊天 / 普通聊天窗口 |
| 覆盖检查 | `check_coverage.py` 实际运行 | 人工核对，明确写“脚本未运行” |
| HTML 阅读页 | 默认生成 | 不生成 |
| 适用 | 想认真做一课、要结构和 HTML | 想先试、在手机上快速生成 |

Full 模式默认交付 **Markdown + HTML**；只有用户明确说“只要文字/不要 HTML”时才跳过。Lite 模式只输出 Markdown。

## 生成 HTML 阅读页

建议先抓音标，再构建；没有 `--ipa` 也能构建，只是目标词卡不显示音标：

```bash
python3 scripts/fetch_ipa.py \
  --words tests/cases/daily-10.txt \
  --out /tmp/ipa.json

python3 scripts/pipeline.py \
  --session tests/fixtures/daily-10-session.md \
  --words tests/cases/daily-10.txt \
  --out /tmp/daily.html \
  --ipa /tmp/ipa.json \
  --title "Daily 10 · 日常 10 词"
```

页面里的“加入复习计划”按 **Day 3 / 7 / 14** 显示到期词，并按课程分开保存；可以导出 `.ics` 日历提醒。复习记录存在浏览器本机，不会上传。

## 质量门

```bash
python3 scripts/verify_release.py
```

它会跑测试、公开扫描、三份代表性 pipeline，并检查 HTML 隐私/转义/复习队列；这是 `QUALITY.md` 的可执行版本。单独调试时也可以跑：

```bash
python3 tests/run_tests.py
python3 scripts/check_public.py
python3 scripts/pipeline.py \
  --session tests/fixtures/daily-10-session.md \
  --words tests/cases/daily-10.txt \
  --out /tmp/daily.html
```

- 测试覆盖：覆盖/密度/结构、检索任务、HTML 构建、旧 4 列/新 5 列输入表、XSS 转义、缺失答案、缺失目标、IPA 可选、真实 session 构建。
- `QUALITY.md` 是可验证发布标准：P1–P12，每条有检查方式和 Tested/Reviewed/Unknown 证据等级。
- `EXCELLENCE.md` 说明为什么“字面完美”不可达，以及最大可验证卓越的维度矩阵。
- `docs/privacy.md` / `docs/accessibility.md` / `docs/efficacy-protocol.md` 分别写隐私、可访问性和学习效果实验协议。
- 脚本能查机械问题，**不能判断文采、自然度和教学效果**；独立复检和人工抽查仍然必要。

## 隐私与联网

| 内容 | 去哪里 |
|---|---|
| 词表、session Markdown、HTML、测试 | 本地；核心脚本不需要联网 |
| 生成故事 / 中文翻译 | 发给你使用的 AI 模型提供方（这是模型工作的前提） |
| `fetch_ipa.py` 抓音标 | 只把单词发给 `dict.youdao.com` |
| HTML 里点词查释义 | 只把当前单词发给有道；失败不编造释义 |
| HTML 发音回退 | 可能把单词发给有道 `dictvoice` |
| 复习记录 | 浏览器 `localStorage`，本机；不上传 |

这个 skill 本身不需要 API key；但你的宿主 AI 有额度/费用。不要把私人词表发给不信任的模型。

## 限制与证据边界

- 模型写作仍有约 1–2 分钟下限；“100×”指端到端流程，不是模型写字速度。
- 脚本能查结构/覆盖/密度，不能判断故事自然度、翻译微妙处和教学价值。
- 常用度判断依赖模型 + 词典标签/可选词频参考；没有内置大词频表，拿不准会标 D。
- 在线查词依赖有道；失败时只给链接，不编造释义。
- Lite 模式没有 HTML/脚本校验。
- 本仓库**没有做学习者效果实验**；设计依据是检索练习、间隔复习、可理解输入等研究，不等于“已被证明提分”。
- 英文/中文语义目前由 **3 个独立 AI 评审流 + 盲做练习** 复核（`docs/semantic-review.md`），**不是人类母语者/翻译认证**。
- 手机豆包安装未在真机验证；Claude Code / ChatGPT 插件等平台也未做全量实测。

## 设计原则

1. 自然英文优先；不为覆盖牺牲搭配。
2. 覆盖是 session 级别，不是“全部塞进一篇故事”。
3. 故事后必须接提取和输出。
4. 词要在后续故事里复现，而不是只背一次。
5. 能自动检查的交给脚本；文采和自然度留给人/模型评审。
6. 目标词是唯一的新词；非目标词必须不超过学习水平，专有/具体名词可略高但要能猜。
7. 词表有拼写、释义、词性、常用度问题要指出，不悄悄改；多义默认一个，B2+ 最多两个、分语境。
8. 10 是默认不是配额；难词偏 8–10；不相关的词用微型语境或分开的故事世界。
9. 目标是“在新语境里用得出”，不是“故事写完”。

## 当前状态

- 版本：**v1.1.3 已发布**（2026-12-12）；上一版 v1.1.2。
- 测试：`python3 tests/run_tests.py` **31/31 通过**。
- 公开扫描：`python3 scripts/check_public.py` 通过。
- 真实 session：`tests/real/current-daily-10.md` 是 2026-12-09 用当前 prompt 生成、2026-12-12 修订覆盖位置/改错/日期；另有 daily / business / mixed / errors / polysemy / unrelated / hard 七组历史输出，见 `tests/real/README.md`。
- 已验证环境：Python 3.9 / 3.12 CI、Python 3.13 本机、Chromium（Playwright，1280px / 390px）；`verify_release.py` 另需 Node 做 JS 语法检查。
- 未验证：豆包真机、Claude Code / ChatGPT 全量安装、学习者效果实验。
- 开发交接在本地 `HANDOFF.md`（不随仓库发布）；发布与隐私检查见 `PUBLISH.md`。

## 目录

```text
vocab-story/
  SKILL.md
  README.md
  INSTALL.md
  QUALITY.md
  AGENTS.md
  references/
  scripts/
  templates/
  tests/
  docs/
  dist/          # 本地打包说明；zip 不进公开仓库
```

## 许可证

MIT。见 [LICENSE](LICENSE)。
