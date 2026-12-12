# vocab-story 项目规则

独立 agent skill，不是 `test` 工作区。脚本只用 Python 标准库，不引入第三方依赖。

## 开始前

- 先读 `HANDOFF.md`（本机交接，已 gitignore）、`README.md`、`SKILL.md`。
- 内容/行为规则以 `references/prompt.md` 为唯一真源；输出格式看 `templates/session-card.md`。改行为先改 prompt，不要先改脚本。
- 名称只用 `vocab-story`：不要加中文 display_name 或页面副标题，也不要把旧中文名加回触发词；其他中文触发词（单词短文等）保留。`SKILL.md` 的 `name` 必须保持 `vocab-story`。
- 本机安装方式是 symlink：`~/.config/opencode/skills/vocab-story` 和 `~/.claude/skills/vocab-story` 都指向本仓库；改仓库即改本地 skill，不要复制。

## 命令

- 全量门：`python3 scripts/verify_release.py`。它跑测试、public scan、frontmatter、inline JS、demo byte compare、HTML escaping fuzz、复习模型、session 一致性、三条 pipeline 和静态检查；CI 也跑它。加 `--json` 看逐项结果。
- 快速测试：`python3 tests/run_tests.py`。这是纯 Python runner，没有 pytest 单测选择器。
- 单个 session 覆盖/检索门：`python3 scripts/check_coverage.py --words WORDS.txt --session SESSION.md --require-practice`
- 卡片内部一致性：`python3 scripts/check_consistency.py SESSION.md`
- HTML：Markdown 定稿后跑 `python3 scripts/pipeline.py --session SESSION.md --words WORDS.txt --out OUT.html [--ipa IPA.json]`；一次构建，不要每改一点 CSS 就重建。
- Full 模式交付默认包含 HTML：Markdown 定稿后跑 pipeline，并在浏览器打开验收；只交 Markdown 视为未完成，除非用户明确说不要 HTML。
- 结构检查只看 pipeline/`--verify` 的 JSON；语义质量必须走 `references/review.md` 的新上下文复检。

## 已验证的坑

- `verify_release.py` **不检查远端 tag/GitHub Release**。用户说“收尾/发布”时，除了 PASS，还要核对 `git tag`、`gh release list`，以及 `SKILL.md` metadata、`README.md`、`CHANGELOG.md` 三处版本号一致（这三处由脚本检查）。
- `docs/demo.html` 是从 `tests/real/current-daily-10.md` 构建的；改 session 或 `build_html.py`/模板后必须重建并提交。`docs/index.html` 是手写静态页；Pages 部署整个 `docs/`。
- `tests/real/current-daily-10.md` 是当前示例；`tests/real/v3-*` 是旧 prompt 的历史证据，不要当当前规范，也不要覆盖旧结果（重跑新建文件）。
- 不要相信“脚本已运行”的自报；orchestrator 必须实际执行并粘贴 stdout（案例见 `tests/real/README.md`）。
- HTML 只做一轮浏览器验收：console、组数/词数/IPA、逐段/逐句、390px；不要反复把完整模板或生成页读回上下文。
- HTML 不是可选加分项：`references/prompt.md`、`SKILL.md`、`README.md` 必须一致写成 Full 模式默认交付；否则模型会停在 Markdown（2026-12-12 实际发生）。
- 不提交 `HANDOFF.md`、`dist/*.zip`、`spike/`、`.env`、`private/`、`__pycache__`、`.DS_Store`。用户明确确认前不要 commit/push；发布 tag/Release 同样要确认。

## 改动规则

- 改 `check_coverage.py` 必须补/更新 `tests/run_tests.py` 断言；不要为了让测试通过而放宽断言，先判断是代码错还是测试错。
- 改 prompt 后用至少三组代表词表重跑：正常、错误/多义、不相关/难词；检查覆盖 100%、目标密度 3%–6%、`## 输入检查`、多义分行、练习题可答。
- 核心内容门：每个目标词必须进入完形/回忆/输出之一；改错、答案区、model answer 不算。覆盖是 session 级；10 是默认不是配额（8–12 正常）；多义默认一个（B2+ 最多两个、分语境）。
- 非目标词必须低于学习者水平；脚本不查，人工审。词表拼写/释义/词性错误要指出，不悄悄改。
- Full 模式默认跑脚本并构建 HTML；Lite 模式必须明确写“脚本未运行”。
- 用户偏好效果优先，不默认最小改动；大改可以，但要讲清风险；交付前跑测试，不要只说“应该没问题”。

## 发布

- 版本号三处同步：`SKILL.md` metadata `version`、`README.md` 的版本行、`CHANGELOG.md` 最新的 `## vX.Y.Z`；`verify_release.py` 会拒绝不一致。
- 发布顺序：`verify_release.py` PASS → commit/push（用户确认后）→ `git tag -a vX.Y.Z -m "vX.Y.Z — vocab-story"` → push tag → `gh release create vX.Y.Z --title "vX.Y.Z — vocab-story" --generate-notes`。发布后再核对 tag 和 Release 指向同一 commit。
- 完整发布/隐私检查见 `PUBLISH.md`。
