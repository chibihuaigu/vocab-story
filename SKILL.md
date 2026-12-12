---
name: vocab-story
description: Use when the user gives a word list and wants a short story, Chinese translation, coverage table, retrieval exercises, spaced review, or an HTML reading page; triggers include 单词短文, 单词故事, 编故事, vocabulary story, word list story, 背单词短文, 英文单词记忆.
metadata:
  version: 1.1.2
---

# vocab-story

## Overview

Turn an English word list into a **learning loop**, not just a story.

The loop is:

```text
triage → plan → story → coverage verification → retrieval practice → spaced review
```

The story is the input stage. Retrieval and output are what make the words stick.

## When to use

Use when the user:

- provides an English word list and asks for a short story or passage;
- wants Chinese translation, a coverage table, or vocabulary explanations;
- wants to remember words, not just read them;
- asks for 单词短文, vocabulary story, word list story, or 背单词短文.

Do not use when the user only wants a dictionary definition, a single example sentence, or a grammar explanation with no story.

## Inputs

Collect or infer:

- `WORDS` — the word list. Keep the user's forms and phrases; if the list has English + Chinese glosses, keep the glosses as the intended senses.
- `LEVEL` — CEFR or exam level. If unknown, infer a provisional ceiling from the word list, state it, and keep non-target words one notch below. Default B1.
- `THEME` — daily, workplace, exam, travel, sci-fi, or no preference.
- `GROUP_SIZE` — default 10; normal band 8–12; 15 is the ceiling. 10 is a default, not a quota.
- `MODE` — `full` or `lite`; infer from available tools, do not ask unless ambiguous.
- `GOAL` — default `use`: the learner can use the target words in a new context. `recognition` only if the user wants reading recognition.
- `KNOWN_WORDS` — optional; words the learner already knows.
- `EXAM` — optional; IELTS, TOEFL, 考研, business English, etc.

If the list is huge, ask for priority or split it. Do not silently drop words.

## Core principles

1. **Natural English first.** A forced sentence teaches the wrong usage. If a word cannot fit naturally in the main story, put it in a micro-context.
2. **Coverage is session-level, not story-level.** Every target word must be learned somewhere in the session: main story, micro-context, or example card. The main story does not have to contain every word.
3. **Retrieval beats rereading.** Every session includes cloze, recall, and output. Bold text only creates noticing; it does not create memory.
4. **Spaced recycling beats one-off stories.** Reuse 2–3 earlier words in later episodes when natural.
5. **Deterministic checks before delivery.** If code execution and file access are available, run the coverage script. If not, do the manual coverage table and say so. Never claim a script ran when it did not.
6. **Preserve terms.** Professional terms keep their exact form. If grammar requires inflection, restructure the sentence and log the change.
7. **Only target words are new.** Non-target words stay at or below the learner's level. Proper nouns and concrete scene nouns may be slightly above if the context makes them inferable; abstract, functional, and collocation words may not.
8. **The goal is productive use.** The session succeeds when the learner can use the **core output words** in a new context and has retrieved every target at least once; not every target has to be produced in one output task.

## Priority order

When rules conflict, resolve in this order:

1. Natural, correct English.
2. All target words are covered at session level.
3. Non-target words stay at or below the learner's level.
4. Target words appear in the main story when natural.
5. User's word forms are preserved; clear errors are flagged, not silently copied.
6. Output format and length.

If a natural sentence needs an over-level non-target word, change the sentence or scene. Do not trade level for naturalness.

## Workflow

### Step 0 — Triage

- Deduplicate exact duplicates.
- Treat multi-word items and terms as single units.
- Group inflections of the same lemma, but keep each form as a separate target.
- **Check the list before teaching it.** Flag:
  - spelling errors (e.g. `recieve` → `receive`);
  - wrong Chinese glosses (the gloss is the sense the learner will store);
  - wrong part of speech or non-idiomatic phrase forms;
  - mixed-language items;
  - ambiguous items.
  Apply obvious corrections and record them in `## 输入检查`; mark uncertain ones `[待确认]`. Do not silently copy a clear error.
- **Commonness and currency:** judge the word **and the requested sense** against the learner's goal, using four labels:
  - **A — common:** modern standard English; general high frequency (roughly the top 5,000); the gloss is the current common sense. Pass without a row.
  - **B — usable but narrow:** mid-frequency (roughly 5,000–10,000), or common in a specific domain/exam/register (academic, business, medical, regional, formal, informal/slang); or a secondary but current sense. Keep it, add a note and one more common alternative, and do not block.
  - **C — not recommended:** archaic/obsolete/rare/invented/nonstandard spelling/Chinglish/wrong sense/offensive; or a common word whose requested sense is dated. Pause, propose a replacement, and wait for confirmation.
  - **D — unconfirmed:** spelling/gloss uncertain, proper noun, sensitive term, or sources conflict. Ask; do not guess.
  Decision order: form/sense first, then the learner's goal/domain/register, then frequency. A word can be common but below the learner's target level; mark that separately as `below target`, not as C. The bands are rough, not cutoffs. Use current learner-dictionary labels (archaic/obsolete/rare/dated/formal/informal) and, when available, a frequency source (e.g. Datamuse, COCA/BNC, Google Ngram); if they conflict, mark D. Offline/Lite: say frequency was not verified and use D when unsure. Record only B/C/D and `below target` under `## 输入检查`. If any C/D appears, stop before Step 1 and ask; do not generate the session until confirmed.
- **Senses:** If the user supplies a Chinese gloss, that sense is authoritative. If no gloss, use the most common/tested sense for the level. Default to **one sense per episode**. Allow a second sense only when the word has two high-value senses, the learner is B2+, and the two senses can appear in separate, clear contexts; log both rows. More than two senses: split into another episode or use a sense card.
- Flag form conflicts: inflection is allowed; derivation is not (e.g. `decide → decision` changes the word).
- If the list contains both a base form and a derived form, treat them as separate words and note the relationship.

### Step 1 — Plan

- Cluster by meaning or scenario first, then size.
- **10 is the default, not a quota.** 8–12 is the normal band; 15 is the ceiling. Hard or abstract words lean 8–10; concrete/easy words lean 10–12. If a whole list is very hard, 6–7 per group is allowed as an exception, or split the session.
- Create a recurring story world when the clusters belong together. If the list contains unrelated clusters, use separate worlds or micro-contexts; do not force one story.
- Plan 2–3 words from earlier groups to reappear later.
- If the list is over 60 words, output a plan first: group names, words, order, review schedule. Generate 2–3 groups per batch after confirmation.
- Isolated words: 2+ can form a micro-story; 1 gets a 3–5 sentence micro-context. Tell the user which words went to micro-context and why.
- State the level assumption: “I’m treating this as B1/B2; non-target words will stay below that.”

### Step 2 — Story

- Length: about 15–25 English words per target word; cap around 350 words per episode.
- Target-word density: 3–6% of running words, counted on this group's new words. If it exceeds 6%, split the episode. If earlier words are recycled, also report density including them as extra information.
- Non-target words must be at or below the learner's level. Target words are the only new words. Proper nouns and concrete scene nouns may be slightly above if the context makes them inferable; abstract, functional, and collocation words may not. If a scene needs an over-level word, change the scene or add a short Chinese gloss.
- Prefer concrete scenes, dialogue, and a small conflict. Avoid word salad.
- Put target words in the body, not only in the title, table, or glossary.
- Bold the first occurrence of each target word in the body. Later occurrences stay plain. If a word has two senses, bold the first occurrence of each sense.
- Use each target at least once in the episode; a key word may appear twice if the 3–6% density budget allows. Recycle across episodes.
- Terms: exact form. If grammar needs inflection, rewrite the sentence.
- Polysemy: one sense per episode by default; note it in the coverage table. If a second sense is approved under Step 0, put it in a separate paragraph/context and log both rows.
- Multi-word units: bold the whole phrase.

### Step 3 — Coverage verification

Build a coverage table with these columns:

| Word | Used form | Location | Sense in context | Form adjustment |
|---|---|---|---|---|

- `Location` must point to an actual paragraph or sentence, not “used”.
- Every target word must appear in the main story or in a micro-context.
- If a word is not in the main story, write a micro-context and mark it clearly.
- If a word is used in two senses, give it two rows with different `Location` and `Sense in context` values. Each logged sense needs its own retrieval cue (cloze/recall) or an output list that names the sense; word-level coverage alone is not enough.
- In `full` mode, run:

```bash
python3 scripts/check_coverage.py --words WORDS.txt --session SESSION.md --require-practice
```

- If Step 0 corrected a spelling, run the check against the corrected word list (or a mapping); record original → corrected in `## 输入检查`. Running the original misspelled list will report corrected words as missing.
- If the episode has a `**跨集复现：**` table, the script also prints `Density incl. recycled` as information. It does not affect PASS/FAIL; the 3–6% gate still uses the current group's new words.
- If the check fails, revise and re-run. Do not deliver with missing words.
- The check result must come from the actual command output. If you cannot run it, write `脚本未运行`; never invent a pass.
- The script checks target coverage, density, structure, table rows, and form logging. It does **not** check non-target difficulty, commonness/currency, style, or input errors; audit those manually.
- `--require-practice` also fails when a target never appears in 学习任务, or when a phrase target only appears inside a longer target phrase.
- For multi-group sessions the script concatenates all group bodies and all practice sections; coverage/practice are session-level, and density is computed across the whole set. Eyeball each group's density separately before delivery.
- In `lite` mode, verify the table manually and state that the script was not run.

### Step 4 — Retrieval practice

For each group:

- 5 cloze questions using sentences from the story.
- 3 recall questions: Chinese cue → English target.
- 1 output task: use 3–5 target words (5 default; 3–4 for hard/abstract sets) to write 3–5 sentences about the learner's own life or work.
- Optional: 3 incorrect sentences to correct.

**Retrieval coverage is mandatory:** every target word must be produced in at least one retrieval task — a cloze blank, a recall answer, or the output word list. Appearing in the story, coverage table, correction prompt/answer, or model answer is not enough. With 8–10 words and 5 cloze items, the remaining words must be covered by recall or output.

A phrase target must not hide only inside a longer phrase. If the list has both `laid-back` and `laid-back ancient town`, `laid-back` needs its own retrieval point.

The output task is the productive-use check, not an optional extra: the learner should be able to use 3–5 target words (5 default; 3–4 for hard/abstract sets) in 3–5 sentences. Give a checkable rubric: all chosen target words with the right sense; 3–5 connected sentences; collocations, tense, and spelling clean. All other targets must still be retrieved somewhere in the session. When the environment supports it, offer a “copy for AI feedback” prompt.

Put all answers at the end of the group, not immediately after each question.

### Step 5 — Spaced review

- Day 1: read the story, do cloze.
- Day 3: recall.
- Day 7: output + error correction.
- Day 14: mixed review; recycle words into a new episode.
- Write a checkable review log with real dates: Day 3 = today + 2 days, Day 7 = today + 6 days, Day 14 = today + 13 days.
- Optional: export an Anki CSV with `python3 scripts/export_anki.py`.

Success is not “story delivered”. It is Day 3 recall and Day 7 production.

### Step 6 — Self-check

Before delivering, verify:

- [ ] Coverage is 100% at session level.
- [ ] Density is 3–6% for this group's new words; if earlier words are recycled, density including them is reported and stays reasonable.
- [ ] Non-target words are at or below the learner's level; any exception is proper/concrete and inferable.
- [ ] Word-list errors, mixed-language items, ambiguities, and commonness flags (B/C/D) are recorded in `## 输入检查`; C/D were confirmed, not silently replaced.
- [ ] If a word has two senses, they are in separate contexts and both rows are logged.
- [ ] Grammar and collocations are correct.
- [ ] Each coverage-table location is real.
- [ ] Form changes are minimal and logged.
- [ ] Terms are not inflected.
- [ ] Translation is accurate and paragraph-aligned.
- [ ] Exercises are answerable and answers are unambiguous.
- [ ] The output task is answerable: the learner can use 3–5 words (5 default; 3–4 for hard sets) in 3–5 sentences.
- [ ] The output task has a checkable rubric (target senses, sentence count/flow, collocation, tense, spelling).
- [ ] Every target appears in a retrieval task, not only in the story or coverage table; no phrase target hides only inside a longer phrase.
- [ ] Full mode: the HTML reading page is built and opened; skip only when the user explicitly said they want text only.
- [ ] If Full mode/HTML: the Chinese translation is sentence-aligned per paragraph, so the `逐句` switch is enabled.

If any check fails, fix it before showing the final output.

## Output contract

Use `templates/session-card.md` as the structure.

Minimum sections:

1. `## 输入检查` — only when the list has errors, mixed-language items, ambiguities, or commonness flags (B/C/D): original, verdict, issue/reason, proposed fix, applied?
2. `## 学习计划` — only when there is more than one group.
3. `## 第 N 组：主题`
   - `**正文：**`
   - `---`
   - `**中文翻译：**`
   - `**微型语境：**` — only if a word did not fit the main story; say why
   - `**覆盖表：**`
   - `**跨集复现：**` — only if earlier words are recycled
   - `**学习任务：**`
   - `**答案：**`
   - `**复习建议：**`
   - `**复习记录：**` — Day 3/7/14 with real dates and checkboxes
4. `## 单词总表` — word, part of speech, sense in context, collocation, example.
5. `## 形式调整说明` — only if any form changed.
6. `## 质量自检` — coverage, density (new words and recycled), non-target level, commonness (A/B/C/D counts), input check, structure, script status, productive goal.
7. `## 下一步` — offer new episode, Anki export, quiz, or difficulty adjustment.

Keep the story first. Put translation after a divider so the learner can read English first.

**Full-mode deliverable.** In Full mode, deliver both the Markdown session and the built HTML reading page. Build the HTML after the Markdown passes coverage and review; open it for the learner. Skip HTML only when the user explicitly says they want text only. Do not treat HTML as an optional extra. Write the Chinese translation sentence-aligned per paragraph from the first draft so the `逐句` switch works; if the sentence counts differ, fix the translation, do not ship a disabled button.

## Full vs Lite mode

### Full mode

Use when the environment has code execution and file access.

- Run `scripts/check_coverage.py`.
- Write the Markdown session file and, by default, the HTML reading page.
- Batch multiple groups.
- Export Anki/CSV.
- Build the standalone HTML reading page with `scripts/pipeline.py` (see below). This is the default Full-mode deliverable; skip it only when the user explicitly asks for text only.

### Lite mode

Use when the environment is a chat app with no code execution.

- Generate one group at a time.
- Include the coverage table.
- Do the self-check manually.
- Say explicitly: “脚本未运行；覆盖表为人工核对.”
- Do not pretend the full pipeline ran.

## HTML reading page

The HTML page is the default Full-mode deliverable — an **export**, not a second source. Generate and verify the Markdown session first, then build it. Skip only when the user explicitly says they want text only. Write Chinese translations sentence-aligned per paragraph; if the counts differ, fix the translation rather than shipping a disabled `逐句` switch.

```bash
# optional: fetch US IPA once; the result is cached
python3 scripts/fetch_ipa.py --words WORDS.txt --out ipa.json

# preferred fast path: coverage + build + verify in one command
python3 scripts/pipeline.py \
  --session SESSION.md \
  --words WORDS.txt \
  --out SESSION.html \
  --ipa ipa.json
```

The pipeline prints a compact JSON summary and exits non-zero if coverage, target cards, word list, cloze inputs, output tasks, review queue, placeholders, or the IPA map are inconsistent. Build once after the Markdown is final; do not rebuild after every CSS tweak, and do not paste the generated HTML or screenshots back into context.

**Fast path:** one model call writes the complete session Markdown; one **independent review** (`references/review.md`, fresh context; pass `WORDS`, `SESSION.md`, `LEVEL`, `GOAL`, `HTML_EXPORT`) verifies meaning/naturalness/translation/commonness; one `pipeline.py` call checks and builds; one browser pass verifies visuals. If the review fails, make one targeted repair and re-review. `--verify` checks structure, not semantics.

For existing content or CSS/template changes, make **zero** model calls and rerun `pipeline.py`.

What the page includes:

- one section per group, target words with full-word highlights and word cards; IPA when `--ipa` is supplied;
- `中文对照：关 / 逐段 / 逐句` for each group, hidden by default; sentence mode is disabled automatically when the Chinese translation is not sentence-aligned;
- interactive cloze checking, recall answers, output textarea with a live target-word count, a “copy for AI feedback” prompt, and a self-check rubric;
- a session-wide Day 3/7/14 review queue, word list, print and font-size controls;
- collapsible input-check and learning-plan panels when those sections exist.

Rules:

- The Markdown session stays the source of truth. Do not hand-edit generated HTML; fix the Markdown and rebuild.
- Every English word in the body is clickable by default. Non-target words query Youdao's JSONP suggest endpoint for Chinese definitions (cached); failures show a clear message plus a 有道详情 link, never a fabricated definition. Target cards stay curated and add a 有道词典 button. Pass `--glossary background.json` (word → `[pos, sense]`) only when you want curated Chinese background cards.
- If a group's Chinese translation has a different sentence count from the English, the `逐句` button is disabled. Fix the translation alignment or use `逐段`.
- Open the HTML in a browser and check: console has no errors, target count matches, IPA cells are present, cloze inputs check, and both translation modes work.
- Never claim the HTML was checked if it was not opened.

## Common failure modes

- **Missing words.** The model writes a good story but drops 2–3 words. The coverage table and script catch this.
- **Word salad.** Too many target words per sentence. Reduce density or split the episode.
- **Target words only in the title/table.** The story body must contain them.
- **Practice gap.** A word appears in the story but never in a retrieval task, so the learner never has to produce it. Cover every word across cloze blanks, recall answers, and the output word list. Correction prompts/answers and model answers do not count.
- **Over-inflection.** `decide → decision` is not a form change; it is a different word.
- **Dictionary dump.** Do not list every sense. List the sense used in the story and one collocation.
- **Translation too early.** Put it after a divider; encourage reading English first.
- **Fake verification.** Never say “checked” if the script did not run.
- **Over-level non-target words.** The target words are hard enough; surrounding text must stay easier.
- **Silent correction.** If the list has a spelling or gloss error, flag it; do not quietly rewrite the user's word.
- **Sense dumping.** Two senses in one paragraph confuse; separate them or split the episode.
- **Forced world.** Unrelated words do not need one story; use micro-contexts or separate worlds.
- **Hand-edited HTML.** The generated page is disposable; edit the Markdown and rebuild.
- **Misaligned sentence translation.** If the Chinese sentence count differs from the English, `逐句` is disabled; fix the translation or use `逐段`.

## References

- `references/prompt.md` — full portable prompt for chat and skill use.
- `references/review.md` — independent semantic/quality review rubric.
- `references/prompt-lite.md` — compressed prompt for mobile chat.
- `references/learning-design.md` — why the loop is designed this way.
- `references/cefr.md` — level and density guidance.
- `templates/session-card.md` — output template.
- `templates/reader.html` — standalone reading-page shell (CSS/JS, data injected by the builder).
- `tests/fixtures/daily-10-session.md` — a complete example session.
- `scripts/check_coverage.py` — deterministic coverage/density/structure check.
- `scripts/build_html.py` — build a standalone HTML reading page from a session card.
- `scripts/pipeline.py` — one deterministic coverage + build + verify command (fast path).
- `scripts/benchmark.py` — repeatable benchmark for the deterministic pipeline.
- `scripts/fetch_ipa.py` — optional build-time US IPA fetch.
- `scripts/export_anki.py` — export a session to Anki CSV.
- `tests/` — test cases, fixtures, baseline protocol, and real-model outputs.

## Testing

Before editing this skill, run:

```bash
# 从 skill 根目录执行
python3 tests/run_tests.py
```

If the change affects the prompt, run the real-generation tests described in `AGENTS.md`: a normal list, an error/polysemy list, and an unrelated/hard list. A passing unit test is not proof that the story is natural.

Baseline note: v2 passed `daily-10` (10/10, 5.91%), `mixed-12` (12/12, 5.75%), and `business-10` (10/10, 4.05%). Do not add rules “just in case”; add a rule only when a real generation fails or a learner reports a problem.

The v4 real-generation tests cover error correction, two senses, unrelated words, and hard words; see `tests/real/README.md`.
