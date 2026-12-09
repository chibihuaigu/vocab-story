# dist

`vocab-story.zip` 是给手机端 / 豆包上传用的**本地构建产物**，不随 git 提交，也可能落后于 `main`。上传前请从当前代码重新构建。**`SKILL.md` 必须在 zip 根目录**，不能套一层 `vocab-story/`。

重建：

```bash
cd /path/to/vocab-story
rm -f dist/vocab-story.zip
zip -r dist/vocab-story.zip \
  SKILL.md README.md INSTALL.md LICENSE CHANGELOG.md PUBLISH.md AGENTS.md \
  references scripts templates tests \
  -x "*/__pycache__/*" "*/.DS_Store"
```

> `HANDOFF.md` 是本地开发交接，不进 zip，也不进公开仓库。

检查根目录：

```bash
unzip -l dist/vocab-story.zip | head
# 第一层应该是 SKILL.md、references/、scripts/……而不是 vocab-story/
```

平台要求（豆包，2026-12）：

- `SKILL.md` 在 zip 根目录；
- `name` 1–64 字符，小写字母/数字/连字符；
- `description` ≤300 字符；
- zip ≤16MB、≤1024 个条目、单文件解压后 ≤2MB。

上传到 Claude / Gemini / ChatGPT / 豆包工作的 skills/plugins 入口。不同平台对脚本的支持不同；手机端优先用 Lite 模式。
