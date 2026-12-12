# docs / 展示页

这个目录是 GitHub Pages 的静态站点：

- `index.html` — 落地页。
- `demo.html` — 用 `tests/real/current-daily-10.md` + `tests/cases/daily-10.txt` 生成的示例阅读页。
- `demo.ipa.json` — 示例页的音标缓存。
- `privacy.md` — 隐私/数据流说明。
- `accessibility.md` — WCAG 2.2 AA 方向、Lighthouse 证据和未验证项。
- `efficacy-protocol.md` — 学习效果实验协议（未执行）。
- `review-state-machine.md` — 复习调度状态机、不变量和 8432 例模型检查。
- `semantic-review.md` — 当前示例的 3 流 AI 语义评审、盲做结果和边界。
- `robots.txt` — 允许搜索引擎抓取的 Pages robots 文件。

重新生成示例：

```bash
python3 scripts/fetch_ipa.py --words tests/cases/daily-10.txt --out docs/demo.ipa.json
python3 scripts/pipeline.py \
  --session tests/real/current-daily-10.md \
  --words tests/cases/daily-10.txt \
  --out docs/demo.html \
  --ipa docs/demo.ipa.json \
  --title "Daily 10 · 日常 10 词"
```

## 开启 GitHub Pages

仓库设置 → Pages → Build and deployment → Source 选择 **GitHub Actions**。
然后推送 `main`，`.github/workflows/pages.yml` 会把 `docs/` 发布到：

`https://chibihuaigu.github.io/vocab-story/`

如果 Pages 还没开启，`docs/demo.html` 仍可直接下载后用浏览器打开；`file://` 下在线查词/复习存储可能受浏览器限制。
