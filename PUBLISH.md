# 发布清单（公开 skill 前必读）

> 现状：公开仓库 `chibihuaigu/vocab-story`，**PUBLIC**（手机豆包安装需要 public）。
> 最后更新：2026-12-09

## 一、公开文件

- `SKILL.md`（入口；发布前检查 `name` / `description`）
- `README.md`、`INSTALL.md`、`LICENSE`（MIT）、`CHANGELOG.md`、`PUBLISH.md`、`QUALITY.md`、`EXCELLENCE.md`
- `AGENTS.md`（贡献/维护规则）
- `references/`、`scripts/`、`templates/`
- `tests/`（用例、fixture、baseline、真实输出）
- `.github/workflows/test.yml`、`.github/workflows/pages.yml`
- `docs/`（示例页 + GitHub Pages 落地页）
- `dist/README.md`（构建说明；zip 本身不进仓库）

## 二、不公开 / 不进仓库

- `HANDOFF.md`（本地开发交接；含本机路径）
- `dist/*.zip`（本地构建物）
- `.env`、`private/`、`__pycache__/`、`.DS_Store`、`spike/`、`.playwright-mcp/`
- 任何旧 commit 里的已删内容：force-push 不能立刻清除 GitHub 上的旧 SHA；如泄露，删库重建或联系 GitHub。

## 运行时的隐私边界

仓库扫描只能查“有没有把密钥/私人数据写进文件”。运行时还要看 `INSTALL.md` §6：

- 生成故事/翻译会把词表和内容发给你使用的模型提供方。
- `fetch_ipa.py` 会把单词发给有道。
- HTML 里点词查释义/发音也只会发当前单词给有道。
- 复习记录只存在浏览器 `localStorage`。

发布说明不要写“完全不需要联网”。

## 三、发布前检查

```bash
python3 scripts/verify_release.py   # 31/31 + frontmatter + JS + demo + pipelines
python3 tests/run_tests.py          # 31/31
python3 scripts/check_public.py     # 无绝对路径 / 密钥 / 私人邮箱
git status --short                  # 只应有预期文件
git ls-files | grep -E "HANDOFF|dist/.*\\.zip|__pycache__|\\.env" || true
```

- `verify_release.py` 的开发环境需要 Node（`node --check`）和 PyYAML（完整 YAML 解析）；CI 会安装。
- 确认 `HANDOFF.md` 没有被 `git add`。
- 确认 `SKILL.md` 的 `name` / `description` 没变坏。
- 确认 `SKILL.md` metadata、`README.md`、`CHANGELOG.md` 三处版本号一致（`verify_release.py` 会检查）。
- 如要发布 zip，确认 `SKILL.md` 在 zip 根目录。

## 四、发布流程

```bash
git add .
git commit -m "feat: ..."
git push origin main
git tag -a vX.Y.Z -m "vX.Y.Z"
git push origin vX.Y.Z
gh release create vX.Y.Z --title "vX.Y.Z" --generate-notes
gh release upload vX.Y.Z dist/vocab-story.zip
```

- 版本号：语义化；当前 `v1.1.1`，上一版 `v1.1.0`。
- 每次改动更新 `CHANGELOG.md`；发布后核对 tag 与 GitHub Release 都指向新 commit。
- CI 在 push / PR 跑 `verify_release.py`（内含 `tests/run_tests.py` 与 `check_public.py`）。

## 五、隐私

- 公开 commit 使用 GitHub noreply 邮箱；本仓库只在本地设置，不改全局配置。
- 提交前跑 `python3 scripts/check_public.py`；它检查本机绝对路径、token、私钥、密码等。
- 图片、截图、备份文件不在文本扫描范围内，发布前人工看一眼。
