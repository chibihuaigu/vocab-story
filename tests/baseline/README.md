# Baseline materials

- `v2-prompt.md` — the previous prompt, frozen for comparison. Do not edit.
- `v2-daily-10.md` — one generation from v2 on `tests/cases/daily-10.txt`.
- `v2-mixed-12.md` — one generation from v2 on `tests/cases/mixed-12.txt`.
- `v2-business-10.md` — one generation from v2 on `tests/cases/business-10.txt`.

Run the checker:

```bash
python3 scripts/check_coverage.py \
  --words tests/cases/daily-10.txt \
  --session tests/baseline/v2-daily-10.md
```

Record the result in `tests/BASELINE.md`. This is a baseline, not a benchmark: one generation shows typical failure modes, not the model's full distribution.
