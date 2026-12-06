# vocab-story 安装与使用

> 一句话：把本文件夹放进你的 AI 工具的 skills 目录，之后说“用 vocab-story 处理这组词：…”。

## 最快方式：把这句话发给你的 AI

```text
请把 https://github.com/chibihuaigu/vocab-story 安装到你的 skills 目录
（方法见仓库里的 INSTALL.md），文件夹名保持 vocab-story，确认 SKILL.md 在根目录；
不要改仓库内容；如果目录已存在，先问我，不要覆盖；装完告诉我装在哪，并提醒我开新会话。
```

适用于能读写本地文件、能联网的 AI 助手（Claude Code、OpenCode 等）。手机豆包见下面的「豆包」。

## 1. 装到哪

| 运行时 | 全局 | 项目内 |
|---|---|---|
| OpenCode | `~/.config/opencode/skills/vocab-story/` | `.opencode/skills/vocab-story/` |
| Claude Code | `~/.claude/skills/vocab-story/` | `.claude/skills/vocab-story/` |
| 其他 | 其 skills 目录 | 确保 `SKILL.md` 在文件夹根目录 |

手动 clone：

**OpenCode**

```bash
git clone https://github.com/chibihuaigu/vocab-story.git ~/.config/opencode/skills/vocab-story
```

**Claude Code**

```bash
git clone https://github.com/chibihuaigu/vocab-story.git ~/.claude/skills/vocab-story
```

装完开一个新会话，让运行时重新加载 skill。

## 2. 豆包（手机 / 电脑）

手机豆包在「专家/工作」模式里说：

```text
帮我把这个 GitHub 仓库安装成技能：https://github.com/chibihuaigu/vocab-story
```

按提示允许一次；它会 clone 仓库并读取 `SKILL.md`。装完新开一个对话。

电脑版豆包：技能·连接器·伙伴 → 我的技能 → `+` → 上传技能，选包含 `SKILL.md` 的文件夹，或上传本地构建的 `dist/vocab-story.zip`。

豆包要求 `SKILL.md` 在 zip 根目录；`name` 1–64 字符、`description` ≤300 字符、整包 ≤16MB。本仓库的 zip 按这个规格构建（见 `dist/README.md`）。

## 3. 第一次用

```text
用 vocab-story 处理这组词：
commute, groceries, receipt, laundry, neighbor, borrow, overdue, cozy, stain, leftover
```

它会按「输入检查 → 学习计划 → 故事 → 覆盖表 → 完形 / 回忆 / 输出 → 复习」给一组完整材料。

## 4. Full / Lite

- **Full**：能跑 Python 的环境，会运行 `scripts/check_coverage.py`，并给真实脚本结果。
- **Lite**：手机聊天、无代码执行，会明确写「脚本未运行；覆盖表为人工核对」。

## 5. 更新 / 卸载

- git 安装：`git -C <skills>/vocab-story pull`
- 手动安装：重新下载整个文件夹，覆盖旧文件。
- 卸载：删掉整个 `vocab-story/` 文件夹。

## 6. 隐私

- 这个 skill 不需要联网、不需要 API key；脚本只读本地词表和会话文件。
- 仓库不包含 `HANDOFF.md`（本地开发交接）、`dist/*.zip`、`.env`、`private/`。
- 详细发布规则见 `PUBLISH.md`。
