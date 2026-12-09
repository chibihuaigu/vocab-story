# vocab-story 安装与使用

> 一句话：把本文件夹放进你的 AI 工具的 skills 目录，之后说“用 vocab-story 处理这组词：…”。
>
> 不想安装？直接看 README 的“最快先试：不用安装”，用 `references/prompt-lite.md` 在聊天里先做一课。

## 0. 先确认你要哪种模式

| | Full | Lite |
|---|---|---|
| 环境 | 能读写文件、能跑 Python 3.9+ 的桌面 agent | 手机 / 普通聊天窗口 |
| 覆盖检查 | 实际运行 `check_coverage.py` | 人工核对，明确写“脚本未运行” |
| HTML 阅读页 | 可以生成 | 不生成 |
| 适合 | 认真做一课、要脚本结果和 HTML | 先试、手机快速生成 |

Full 模式需要 Python；Lite 模式只需要能粘贴长提示词。

## 1. 最快方式：把这句话发给你的 AI

```text
请把 https://github.com/chibihuaigu/vocab-story 安装到你的 skills 目录
（方法见仓库里的 INSTALL.md），文件夹名保持 vocab-story，确认 SKILL.md 在根目录；
不要改仓库内容；如果目录已存在，先问我，不要覆盖；装完告诉我装在哪，并提醒我开新会话。
```

适用于能读写本地文件、能联网的 AI 助手（Claude Code、OpenCode 等）。手机豆包见下面的「豆包」。

## 2. 装到哪

| 运行时 | 全局 | 项目内 |
|---|---|---|
| OpenCode | `~/.config/opencode/skills/vocab-story/` | `.opencode/skills/vocab-story/` |
| Claude Code | `~/.claude/skills/vocab-story/` | `.claude/skills/vocab-story/` |
| 其他 | 其 skills 目录 | 确保 `SKILL.md` 在文件夹根目录 |

手动 clone：

**OpenCode**

```bash
git clone https://github.com/chibihuaigu/vocab-story.git \
  ~/.config/opencode/skills/vocab-story
```

**Claude Code**

```bash
git clone https://github.com/chibihuaigu/vocab-story.git \
  ~/.claude/skills/vocab-story
```

装完开一个新会话，让运行时重新加载 skill。

从源码仓库试用、想软链接而不是 clone：

```bash
mkdir -p ~/.config/opencode/skills
ln -sfn "$(pwd)" ~/.config/opencode/skills/vocab-story
```

如果目标位置已有同名目录，先确认里面是什么，不要直接覆盖。

## 3. 豆包（手机 / 电脑）

**手机豆包是实验性路径，尚未在真机验证。** 优先用 Lite 模式；Full 模式需要能跑 Python 的环境。

手机豆包在「专家/工作」模式里说：

```text
帮我把这个 GitHub 仓库安装成技能：https://github.com/chibihuaigu/vocab-story
```

按提示允许一次；它会把仓库拉到技能目录并读取 `SKILL.md`。装完新开一个对话。如果失败，不要反复重试，改用 Lite。

电脑版豆包工作：技能·连接器·伙伴 → 我的技能 → `+` → 上传技能，选包含 `SKILL.md` 的文件夹，或上传本地构建的 zip。

豆包要求 `SKILL.md` 在 zip 根目录；`name` 1–64 字符、`description` ≤300 字符、整包 ≤16MB。`dist/vocab-story.zip` 不在 clone 里，需按 `dist/README.md` 在本地构建，或从 Release 附件获取（如果已上传）。

## 4. 第一次用

```text
用 vocab-story 处理这组词：
commute, groceries, receipt, laundry, neighbor, borrow, overdue, cozy, stain, leftover
```

它会按「输入检查 → 学习计划 → 故事 → 覆盖表 → 完形 / 回忆 / 输出 / 改错 → 复习」给一组完整材料。

## 5. 更新 / 卸载

- git 安装：`git -C <skills>/vocab-story pull`
- 手动安装：重新下载整个文件夹，覆盖旧文件。
- 卸载：删掉整个 `vocab-story/` 文件夹。

## 6. 隐私与联网

这个 skill 本身**不需要 API key**；但“不联网”这个说法不准确。实际数据流：

| 内容 | 去哪里 |
|---|---|
| 词表、session Markdown、HTML、测试 | 本地；核心覆盖/构建脚本不需要联网 |
| 生成故事 / 中文翻译 | 发给你使用的 AI 模型提供方（模型工作的前提） |
| `fetch_ipa.py` 抓音标 | 只把单词发给 `dict.youdao.com` |
| HTML 里点词查释义 | 只把当前单词发给有道；失败不编造释义 |
| HTML 发音回退 | 可能把单词发给有道 `dictvoice` |
| 复习记录 | 浏览器 `localStorage`，本机；不上传 |

不要把私人词表发给不信任的模型。详细发布规则见 `PUBLISH.md`。

## 7. 常见问题

**Q：手机能跑 `check_coverage.py` 吗？**

不保证。手机优先 Lite；不要假装脚本已经运行。

**Q：为什么 HTML 没有音标？**

构建时没有传 `--ipa`。先运行 `scripts/fetch_ipa.py`，再把生成的 JSON 传给 `pipeline.py --ipa`。目标词有 IPA 时词卡会显示。

**Q：复习提醒在哪里？**

在 HTML 阅读页的“复习队列”里按 Day 3 / 7 / 14 显示到期词，并可导出 `.ics` 日历提醒。它不会给你发系统推送。

**Q：C/D 类词是什么意思？**

词表体检会把过时、生造、非标准、错误义项或不确定的词标成 C/D；C/D 会先问你，不会悄悄改词。
