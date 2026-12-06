# Changelog

## v1.0.0 — 2026-12-06

- Initial public release of `vocab-story` / 词文串学.
- Word-list triage: spelling, Chinese gloss, part of speech, phrase, mixed-language, and ambiguity checks; `## 输入检查` when needed.
- Level inference and non-target word audit: target words are the only new words.
- Grouping: 10 is the default, not a quota; 8–12 normal band; hard words lean 8–10.
- Unrelated words: micro-context or separate story worlds; no forced word salad.
- Polysemy: one sense by default; B2+ may use up to two high-value senses in separate contexts.
- Productive-use goal: cloze, recall, and an output task that the learner can actually use.
- `scripts/check_coverage.py`: coverage, density, structure, table rows, form logging; recycled-word density is informational.
- `scripts/export_anki.py`: Anki/CSV export.
- Tests: 14/14 unit/session checks, plus a public privacy scan.
