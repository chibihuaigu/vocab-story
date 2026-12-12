# 可访问性 / Accessibility

> 目标：WCAG 2.2 AA 的方向；当前是自动化检查 + 人工抽查，不是正式合规认证。
> 最后更新：2026-12-12。

## 已检查

- 语义结构：`header` / `main` / `section` / `h1–h4` / `button` / `label`。
- 键盘：正文目标词可 Tab/Enter；普通背景词 `tabindex=-1`，避免 600+ 个 Tab 停靠点；词卡可 Esc 关闭。
- 焦点：可见 `:focus-visible` 轮廓；关闭词卡后焦点回到触发词。
- 对比度：Lighthouse 自动检查通过；颜色变量集中，打印用白底。
- 响应式：390px 无横向滚动；1280px 正常。
- 打印：中文只显示一份；不打印按钮/浮层/工具栏。
- 减少动态：`prefers-reduced-motion` 关闭过渡。
- 标签：`A−` / `A+` 的 accessible name 与可见文本一致（`A− 缩小字号` / `A+ 放大字号`）。
- 页面描述：`<meta name="description">` 已加。

## 自动化证据

2026-12-12，线上 `https://chibihuaigu.github.io/vocab-story/demo.html`，通过应用内 Chromium Lighthouse（移动/桌面默认设置）；console 0 errors，1000px 无横向溢出：

| 项目 | 分数 |
|---|---|
| Accessibility | **1.00** |
| Best Practices | **1.00** |
| SEO | **1.00** |

> Lighthouse 分数是自动审计，不等于 WCAG 合规证书；它只覆盖它能测的规则。

## 尚未验证

- 屏幕阅读器全量试听（VoiceOver / NVDA / TalkBack）。
- 200% 浏览器缩放、400% 重排。
- 高对比度模式、强制颜色（forced-colors）。
- 移动端 Safari/VoiceOver 真机。
- 所有键盘路径（尤其词卡内部、复习队列、`details/summary`）。
- 认知可访问性（阅读障碍、ADHD 用户）。
- 正式 WCAG 2.2 AA 逐条审计。

## 复测方法

```bash
# 本地服务
python3 -m http.server 8765 --bind 127.0.0.1

# 打开 http://127.0.0.1:8765/docs/demo.html
# 用 Lighthouse（Accessibility / Best Practices / SEO）或 axe DevTools
```

## 已知设计取舍

- 正文所有英文词可点，但普通背景词是**鼠标点击查词**，`tabindex=-1`，避免键盘用户被数百个停靠点困住；目标词仍可键盘访问。
- 词卡是 `role="dialog" aria-modal="false"`，因为它是非模态侧卡；焦点会移入，Esc 关闭。
- 动态查词/复习结果用文本更新；未全面加 `aria-live`，屏幕阅读器体验需实测。
