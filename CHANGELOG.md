# Changelog

## v1.1.3 — 2026-12-12

- Full mode now defaults to Markdown + HTML. The HTML reading page is no longer an optional export; skip it only when the user explicitly asks for text only. Full-mode Chinese translations must be sentence-aligned so the `逐句` switch is enabled.
- UI redesign: the reader and word card now share one cool-paper/pine/amber system, with a centered dialog on desktop, a bottom sheet on mobile, compact SVG actions, a clearer online-dictionary card, improved cloze/review/table states, keyboard focus trapping, and a re-skinned docs landing page.

## v1.1.2 — 2026-12-12

- Semantic review: three independent AI review streams (English/sense, Chinese back-translation, blind B1 solver) plus a second blind solver; no blockers/majors; see `docs/semantic-review.md`.
- Naturalness/translation: visible cause for the laugh, "laundry from that morning", price tag, brown mark, 醋/膝盖/舒适温暖, basket fidelity, instruction grammar, and one-error corrections.
- SEO: add `docs/robots.txt`; Lighthouse SEO issue on the demo was a missing robots file.
- Tests: 31/31; `verify_release.py` now requires the semantic-review artifact.

## v1.1.1 — 2026-12-12

- Security: replace template markers before inserting session content; reject reserved markers and add a regression test for the marker-injection XSS.
- Frontmatter: restore valid YAML (`triggers include`), remove the stale display field, and add a real frontmatter gate.
- Gates: reject unsupported form mappings, empty/shallow drills, duplicate output lists, missing/shifted review dates, recycled words missing from the body, and coverage locations that do not contain the used form.
- HTML: byte-compare `docs/demo.html` with a fresh build; syntax-check inline JavaScript; deploy Pages only after the release gate passes.
- Content: correct the `borrow`/`stain` locations, make correction item 3 single-error/single-answer, make the `cozy` cue unambiguous, and move the example review dates forward.
- UX: word-list group column works; `.ics` exports each word's actual next due date; duplicate output words are rejected for normal-sized sets.
- Tests: 31/31; CI matrix Python 3.9 + 3.12; Pages gated by `verify_release.py`.

## v1.1.0 — 2026-12-09

- Naming: removed the Chinese display name; skill, pages, and releases use `vocab-story` only.
- Retrieval coverage: every target must appear in at least one cloze/recall/output task; correction/model answers do not count; phrase targets cannot hide only inside a longer target phrase.
- `check_coverage.py --require-practice`: new gate and reports; test fixtures updated to pass it.
- Output tasks: checkable rubric (5 words, 3–5 connected sentences, collocations/tense/spelling) and an optional “copy for AI feedback” prompt.
- Spaced review: review log with real Day 3/7/14 dates in the session card; HTML example adds a localStorage review queue (batches of 5, recall + output).
- HTML export: `scripts/build_html.py` turns a session card into a standalone reading page; `templates/reader.html` carries the design. Includes full-word target highlights, target word cards, IPA, 关/逐段/逐句 Chinese, cloze checking, output self-check, review queue, word list, print and font controls.
- `scripts/fetch_ipa.py`: optional build-time US IPA fetch with cache; `--glossary` supports background-word cards.
- `build_html.py --verify`: one compact structural check for groups, targets, word list, cloze, output, review queue, placeholders, and IPA; project workflow now builds once and verifies once.
- `scripts/pipeline.py`: one deterministic coverage + build + verify command; `scripts/benchmark.py` for repeatable measurements. Existing content or CSS changes need zero model calls.
- `references/review.md`: independent semantic review gate (fresh context) before build; `--verify` remains structural only. Target cards stay curated; every body word is clickable by default. Non-target words query Youdao's JSONP suggest endpoint for Chinese definitions (cached locally), with a clear failure state and a 有道详情 link; target cards add a 有道词典 button. No bulk background prewriting; pill translation switch added.
- HTML example: dead “联网查更多” button replaced by “复制词卡”; output tasks get live word/sentence counts.
- HTML example: target words use a full-word highlight instead of a misaligned bottom stripe; each group gets a 关/逐段/逐句 bilingual switch (paragraph-aligned or sentence-aligned Chinese, hidden by default); touch hint added for clickable background words.
- Study pack: `make_study_pack.py` generates parallel pre/post forms, answer key, and scoring sheet (materials only, not evidence).
- Consistency checker: story/translation/coverage/word-list/exercise/review-date agreement across current and historical sessions.
- Review model check: finite-state model of join/good/again/normalize, 8432 cases, no past-due or skipped-stage counterexample.
- HTML escaping fuzz: 60 dangerous-field cases across title/sense/example/translation/input/output; wired into verify_release and CI.
- Excellence pack: `EXCELLENCE.md`, efficacy protocol, privacy, accessibility, and clear-cache control.
- Release contract: `QUALITY.md` now lists P1–P10 with Tested/Reviewed/Empirical/Unknown evidence; `scripts/verify_release.py` runs the executable gate.
- Current example: `tests/real/current-daily-10.md` regenerated with the current prompt (5-column B input row, strict practice gate, review log, HTML build).
- Release hardening: strict retrieval gate (cloze/recall answers + output list only), POS-aware morphology + irregulars, rendered micro-context, missing-target/missing-cloze validation, optional IPA, per-session review queue + .ics, XSS escaping, and real-session HTML build tests.
- Word-list commonness check: goal-aware A/B/C/D verdicts (common / narrow / not recommended / unconfirmed); C/D pause for confirmation, B gets a note and a common alternative; template, prompts, review, and HTML input table updated.
- Tests: 25/25.
- Deterministic pipeline benchmark (health 35): median **18 ms** for coverage + build + verify; one-shot content write measured **113.75 s** (81.3 s TTFT, 32.2 s streaming).

## v1.0.0 — 2026-12-06

- Initial public release of `vocab-story`.
- Word-list triage: spelling, Chinese gloss, part of speech, phrase, mixed-language, and ambiguity checks; `## 输入检查` when needed.
- Level inference and non-target word audit: target words are the only new words.
- Grouping: 10 is the default, not a quota; 8–12 normal band; hard words lean 8–10.
- Unrelated words: micro-context or separate story worlds; no forced word salad.
- Polysemy: one sense by default; B2+ may use up to two high-value senses in separate contexts.
- Productive-use goal: cloze, recall, and an output task that the learner can actually use.
- `scripts/check_coverage.py`: coverage, density, structure, table rows, form logging; recycled-word density is informational.
- `scripts/export_anki.py`: Anki/CSV export.
- Tests: 14/14 unit/session checks, plus a public privacy scan.
