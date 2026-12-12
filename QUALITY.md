# 质量门 / Release Gate

这份文件定义 `vocab-story` 发布候选版的验收标准。目标不是“零 minor”，而是：
**没有已知 blocker / major；能复现的检查全部通过；限制写清楚；用户能按文档真正用起来。**

## 通过标准

一个版本可以称为“可发布候选版”，必须同时满足：

- **0 个 blocker，0 个 major**；minor 可以保留，但必须记录。
- `python3 tests/run_tests.py` 全部通过。
- `python3 scripts/check_public.py` 通过。
- `python3 scripts/pipeline.py` 至少对 3 份不同 session 返回 `ok: true`。
- HTML 页面：console 0 error；目标词数、IPA、完形、逐段/逐句、390px 手机宽度都检查过。
- 独立评审至少覆盖：学习方法、产品/上手、QA/边界、市场/定位。
- 文档里没有“已证明零损失”“完美”这类无法验证的承诺。
- 隐私边界写清楚：哪些内容会发给有道、哪些只在本机。

## 可验证发布标准

“可验证”不等于“数学证明”。这里指：每条 P0/P1 属性都有**明确的检查方式**和**证据等级**；不能验证的，必须标成 Unknown 并写进限制，不能假装通过。

| 证据等级 | 含义 |
|---|---|
| **Tested** | 有可重复的测试/命令，失败会返回非 0 |
| **Reviewed** | 独立评审（fresh context）按 rubric 检查过，不是形式证明 |
| **Empirical** | 有学习者实验/统计证据；本仓库目前没有 |
| **Unknown** | 未验证，必须在 README/QUALITY 中写明 |

| ID | 属性 | 验证方式 | 当前证据 |
|---|---|---|---|
| P1 | 覆盖 + 检索闸门：每个目标进入真实检索；空题/浅题/重复输出/缺答案/无输出/额外答案会失败 | `tests/run_tests.py`、`verify_release.py` | Tested（结构；答案语义仍由 P7 复检） |
| P2 | HTML 安全：用户内容不产生脚本执行/脚本中断 | marker-injection 回归、624 个 printable-ASCII fuzz、`verify_release.py` | Tested |
| P3 | 复习数据只在本机、按课程分开、无 `window.name` | 静态检查 + 浏览器 | Tested |
| P4 | 复习日期完整；Day 1/3/7/14 = +2/+6/+13；新生成可用 `--require-future`；ICS 用实际 due | 日期回归 + 有限状态模型（8432 例） | Tested + model-checked（静态示例是快照） |
| P5 | 真实 session 可构建 HTML：`第 N 集`、微型语境、4/5 列输入表 | 真实 session 构建测试 | Tested |
| P6 | IPA 可选：缺 IPA 默认通过，`--require-ipa` 才严格失败 | `tests/run_tests.py` | Tested |
| P7 | 英文/中文/教学语义：自然度、义项、翻译、练习可答 | 3 个独立 AI 评审流 + 盲做练习 + 回译（`docs/semantic-review.md`） | Reviewed（AI-adjudicated；不是人类母语者认证） |
| P8 | 学习效果：学习者是否真的记得/用得出 | 需要随机对照/延迟后测；材料生成器已就绪 | Unknown |
| P9 | 真机/网络：豆包真机、真实打印机、有道失败 | 需要设备/网络实测 | Unknown（部分模拟） |
| P10 | 示例与发布页：demo byte-identical、inline JS 可解析、Pages 先过门再部署 | `verify_release.py` + Pages workflow | Tested |
| P11 | 可访问性：自动审计无失败、标签/描述一致 | Lighthouse + 静态检查 | Tested（自动；屏幕阅读器仍 Unknown） |
| P12 | 隐私控制：本地复习/查词缓存可清除 | 静态检查 + 浏览器 | Tested |
| P13 | 卡片机械一致：覆盖位置/词形/题数/日期/核心义项互相一致 | `check_consistency.py` | Tested（机械；语义 nuance 仍由 P7 复检） |

**发布判定：** P1–P6、P10–P13 的**机械属性**为 Tested；P1/P13 的语义正确性归 P7 Reviewed；P8/P9 明确 Unknown，且 0 blocker / 0 major。
**不声称：** “数学证明的完美”“零质量损失”“已被证明提分”。
**为什么不用数学证明：** 数学证明要求形式化规格和所有情况推导；语言自然度、教学效果、市场接受度不是封闭公理系统，无法用同一标准证明。把它们标成 Reviewed/Unknown，比假装证明更诚实。

## 严重级别

- **Blocker**：教错内容、安装/运行直接失败、隐私泄露、正常输入崩溃、核心承诺不成立。
- **Major**：核心流程让人用不下去、重要功能缺失、常用度误判、手机/HTML 明显坏、没有证据的夸大宣传。
- **Minor**：措辞、样式、少见边界、可改可不改的体验问题。

## 必测矩阵

### 功能

- 单组、多组、超过 60 词的列表。
- 拼写错误、中文释义错误、多义词、同根词、短语目标。
- 不相关词、难词、专有名词、混合语言、空列表、重复词。
- 常用度 A/B/C/D：B 保留并注明；C/D 暂停并询问；低于目标单独标记。
- 无 IPA、无网络、离线/Lite、Youdao 失败。

### 练习与复习

- 每个目标词进入至少一个检索任务。
- 完形答案唯一；输出题 5 词、3–5 句可完成。
- 复习队列 Day 3/7/14；日期可计算。
- 目标词中文精讲卡不被通用词典替代。

### HTML

- 目标词高亮、词卡、IPA、逐段/逐句、完形、输出、复习队列、单词总表。
- 所有正文英文词可点；有道失败态不编造释义。
- 390px 无横向滚动；console 0 error。
- 旧 4 列 `## 输入检查` 仍可构建；新 5 列正常。

### 文档与发布

- README、INSTALL、SKILL、PUBLISH 之间的命令和路径一致。
- 所有被引用的文件存在；没有死链。
- LICENSE、CHANGELOG、版本号、安装/更新/卸载说明齐全。
- 公开扫描无密钥、私人邮箱、绝对路径、私有数据。

## 独立评审角色

1. **学习方法评审**：检索练习、间隔复习、认知负荷、义项、练习可答性。
2. **产品/上手评审**：新用户能否从 README/INSTALL 走到第一课；承诺是否可信。
3. **QA/边界评审**：测试、脚本、HTML、异常输入、隐私、跨平台。
4. **市场/定位评审**：目标用户、差异点、替代方案、发布页是否说人话。

## 已知限制（必须对用户可见）

- 模型写作仍有 1–2 分钟下限；“100×”指端到端流程，不是模型写字速度。
- 脚本能查结构/覆盖/密度，不能判断文采、自然度和教学价值。
- 语义质量依赖一次独立复检；复检也可能漏。
- 在线查词依赖有道；失败时只给链接，不编造释义。
- 普通词的在线卡片暂不显示 IPA；目标词有内置 IPA。
- HTML 复习队列按“词”去重，不按义项拆分；一词多义的两个义项由课程练习和独立复检覆盖。
- 打印通过保留的隐藏翻译面板显示中文；已在浏览器 print 模拟中验证。
- 尚未做大规模盲测；“零质量损失”不能作为已证明的营销承诺。

## 2026-12-09 独立评审记录

第一轮四个独立角色（学习方法、产品/上手、QA/边界、市场/定位）全部给出 FAIL。主要问题与修复：

- **复习闭环**：复习队列曾全局共用一个 key，第二课覆盖第一课；已改为按 session 分开保存，增加“其他课程到期”汇总和 `.ics` 导出；日期统一为 Day 3 = +2、Day 7 = +6、Day 14 = +13。
- **隐私**：`INSTALL.md` 曾写“不需要联网”；已改为数据流表，明确模型提供方、有道音标/查词/发音、浏览器本地存储各自收到什么。
- **上手与示例**：手机豆包 URL 占位符、缺少成品预览、Lite 不说没有 HTML；已修正 URL、增加 `docs/demo.html` 与 Pages workflow、在 README/INSTALL 说明 Full/Lite 边界。
- **XSS**：`data-targets` 未转义；已转义并加回归测试。
- **检索闸门**：曾把答案/改错/派生词算作检索；已改为只认完形/回忆答案和输出词表，派生/不规则形式单独处理。
- **HTML 结构**：`第 N 集` 不能构建、微型语境丢失、缺目标/缺完形答案可通过、缺 IPA 硬失败；均已修复并加测试。
- **内容规则**：常用度 A/B/C/D 矛盾、改错答案过宽、5 词产出承诺过满、复习日期不一致；已收紧规则和示例。

当前证据：`tests/run_tests.py` **31/31**；`check_public.py` 通过；`current-daily-10` / daily fixture / `v3-mixed-12-ep2`（不带 `--words`）pipeline `ok`；`docs/demo.html` 与源文件可复现；浏览器 1280px / 390px、print 模拟通过。

## 2026-12-09 最终 release gate

独立 release manager 判定 **PASS**：0 blocker / 0 major。它提出 2 个 minor（字号按钮在桌面/手机不生效、QUALITY 证据措辞陈旧），均已修复：

- 字号按钮从实际 computed size 初始化，桌面 19→20→19px，390px 同样生效。
- 本段证据改为 public 三份 session，并记录最终结论。

发布候选版状态：**已提交 `02383fb` 并推送 `main`；GitHub Pages 已部署：<https://chibihuaigu.github.io/vocab-story/>。**

可执行校验：`python3 scripts/verify_release.py` → **PASS**（31/31 tests、public scan、current/daily/mixed pipeline、HTML 隐私/转义/复习队列/可访问性/缓存控制静态检查）。

## 2026-12-12 v1.1.1 对抗修复门

独立对抗审查发现并修复：

- `SKILL.md` frontmatter 非法 YAML（严格 loader 会拒绝）；新增 PyYAML/schema 门。
- 保留 marker 注入导致 HTML XSS；先替换模板 marker，再插入用户内容，并拒绝保留 marker。
- 任意形式映射可伪造 100% 覆盖；只接受已知屈折/不规则形式。
- 空题/浅题/重复输出词/缺答案可通过；新增结构门与回归测试。
- 日期缺失/错位、覆盖位置错误、recycled 词未进正文；新增检查。
- stale demo 和 inline JS 语法错误可通过；新增 byte compare 与 `node --check`。
- Pages 与 tests 独立、`main` 无保护；Pages 现在先跑 `verify_release.py`。
- 当前示例的 `borrow`/`stain` 位置、改错第 3 题、`cozy` 提示和日期已修正。

可执行校验：`python3 scripts/verify_release.py` → **PASS**（31/31 tests、frontmatter、inline JS、demo byte compare、三条 pipeline、public scan）。
