# 复习状态机 / Review State Model

> 状态：**有限状态模型检查通过；这是规范模型，不是浏览器实现的定理证明。**

## 状态

- `stage`：0 = 刚加入，1 = 完成 Day 3，2 = 完成 Day 7，3 = 完成 Day 14。
- `due`：下一次到期日（ISO `YYYY-MM-DD`）。
- `today`：当前本地日期。

## 转移

| 动作 | 前置 | stage | due | 说明 |
|---|---|---|---|---|
| join | 无 | 0 | today + 2 | Day 3 = 今天 + 2 |
| good | stage 0 | 1 | today + 4 | 下一次 Day 7 |
| good | stage 1 | 2 | today + 7 | 下一次 Day 14 |
| good | stage 2 | 3 | today | 完成 |
| again | stage < 3 | 不变 | today + 1 | 明天再来 |
| normalize | 任意 | 0–3 | max(due, today) | 旧/损坏状态不排到过去 |

## 不变量

1. `stage ∈ {0,1,2,3}`。
2. 若 `stage < 3`，`due >= today`。
3. `good` 在 stage 0/1/2 上只前进，不后退。
4. `again` 不改变 stage，只把 due 推到明天。
5. 旧/损坏的 `due` 不会导致“今天有到期词”但日期在过去。

## 检查

```bash
python3 scripts/model_review.py
```

穷举：

- 60 个起点日期 × 4 个 stage × 31 个 due 偏移；
- 31 个起点 × 32 种 5 步动作序列；
- 共 **8432** 个状态/序列，0 个反例。

## 边界

- 模型是 `templates/reader.html` 调度策略的逐行转写；它检查的是**规范**，不是浏览器 DOM/时钟/存储的全部行为。
- 浏览器侧仍有：系统时区、夏令时、`localStorage` 损坏、用户手动改时钟。
- 这些由浏览器测试和 `normalizeReviewState` 的容错覆盖；不是形式化证明。
