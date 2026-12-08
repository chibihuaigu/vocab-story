# 发布清单（公开 skill 前必读）

> 现状：公开仓库 `chibihuaigu/vocab-story`，**PUBLIC**（手机豆包安装需要 public）。
> 最后更新：2026-12-06

## 一、公开文件

- `SKILL.md`（入口；发布前检查 `name` / `description`）
- `README.md`、`INSTALL.md`、`LICENSE`（MIT）、`CHANGELOG.md`、`PUBLISH.md`
- `AGENTS.md`（贡献/维护规则）
- `references/`、`scripts/`、`templates/`
- `tests/`（用例、fixture、baseline、真实输出）
- `.github/workflows/test.yml`
- `dist/README.md`（构建说明；zip 本身不进仓库）

## 二、不公开 / 不进仓库

- `HANDOFF.md`（本地开发交接；含本机路径）
- `dist/*.zip`（本地构建物）
- `.env`、`private/`、`__pycache__/`、`.DS_Store`
- 任何旧 commit 里的已删内容：force-push 不能立刻清除 GitHub 上的旧 SHA；如泄露，删库重建或联系 GitHub。

## 三、发布前检查

```bash
python3 tests/run_tests.py          # 20/20
python3 scripts/check_public.py     # 无绝对路径 / 密钥 / 私人邮箱
git status --short                  # 只应有预期文件
git ls-files | grep -E "HANDOFF|dist/.*\\.zip|__pycache__|\\.env" || true
```

- 确认 `HANDOFF.md` 没有被 `git add`。
- 确认 `SKILL.md` 的 `name` / `description` 没变坏。
- 如要发布 zip，确认 `SKILL.md` 在 zip 根目录。

## 四、发布流程

```bash
git add .
git commit -m "feat: ..."
git push origin main
git tag -a vX.Y.Z -m "vX.Y.Z"
git push origin vX.Y.Z
gh release create vX.Y.Z --title "vX.Y.Z" --generate-notes
```

- 版本号：语义化；首次 `v1.0.0`。
- 每次改动更新 `CHANGELOG.md`。
- CI 在 push / PR 跑 `tests/run_tests.py` + `check_public.py`。

## 五、隐私

- 公开 commit 使用 GitHub noreply 邮箱；本仓库只在本地设置，不改全局配置。
- 提交前跑 `python3 scripts/check_public.py`；它检查本机绝对路径、token、私钥、密码等。
- 图片、截图、备份文件不在文本扫描范围内，发布前人工看一眼。
