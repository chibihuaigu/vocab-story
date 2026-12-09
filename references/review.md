# Independent quality review

Use this as a **separate model call** after a session is generated and before
HTML build. The reviewer gets a fresh context: the word list, the session
Markdown, and this rubric. It does not rewrite the session; it returns a verdict.

## Inputs

- `WORDS` — the user's word list, including glosses.
- `SESSION.md` — the full session card.
- `LEVEL` — assumed CEFR level (default B1–B2).
- `GOAL` — the learner's goal/domain (general, exam, business, medical, ...).
- `HTML_EXPORT` — yes/no; if yes, sentence-aligned translation and all targets
  in the story are required.

## Check every item

**Word-list commonness (check first).** Every target must be modern standard
English. If it is narrow/domain-specific, mark B and note whether it matches the
learner's `GOAL`; do not call it C just for being narrow. A secondary but
current sense may also be B. The requested sense must be the current common
sense, not an archaic/rare one. B/C/D verdicts must be in
`## 输入检查`; C/D must be confirmed by the user, never silently replaced. If
you cannot verify a word, mark it D; do not pass it as A. Use the decision order: form/sense first, then goal/domain/register, then frequency; do not label a low-frequency word C if it is common in the learner's GOAL domain.

1. **Coverage and sense**
   - Every target appears in the story or in a clearly marked micro-context.
   - The sense in the coverage table matches the sentence, not just a dictionary.
   - Collocations are natural; no target is used with the wrong part of speech.
2. **Naturalness and coherence**
   - The story sounds like English written for a human, not a word list.
   - No word salad, no forced sentence, no unexplained jump.
   - Dialogue and scene details are consistent.
3. **Level**
   - Non-target words stay at or below `LEVEL`.
   - Proper nouns and concrete scene nouns may be slightly above if inferable.
   - Abstract, functional, and collocation words must not be above level.
4. **Translation**
   - Accurate, natural Chinese; no omitted or invented meaning.
   - Paragraph-to-paragraph alignment is correct.
   - If `HTML_EXPORT=yes`, each English sentence has a matching Chinese sentence
     (same count, same order); otherwise `逐句` must be disabled.
5. **Retrieval practice**
   - Every target appears in at least one cloze blank, recall answer, or output word list. Correction prompts/answers and model answers do not count.
   - Cloze answers are unique; blanks do not give the answer away.
   - Recall cues point to the sense used in the story. For polysemy, each logged sense has its own retrieval cue; an output list must specify which sense is required.
   - Output task: 3–5 target words (5 default; 3–4 for hard sets), 3–5 sentences, doable from the story. All other targets must be retrieved elsewhere.
   - Correction items contain exactly one clear error and a correct answer.
6. **HTML export specifics**
   - All targets are in the story (not only in the word list/coverage table).
   - The word list has a real example for every target.
   - No target IPA is missing when an IPA map is supplied.
   - The page keeps every feature: curated target cards, all-word lookup
     (Youdao Chinese via JSONP, cached), optional curated background cards,
     关/逐段/逐句, cloze, output rubric, review queue.
   - Every body word is clickable by default; there is no lookup-mode toggle.
   - Target cards stay curated and also expose a 有道词典 button; the Youdao
     Chinese definition is a lookup aid, not a substitute for the target sense.
   - A failed lookup shows a clear message and a 有道详情 link; it never
     fabricates a definition. Hovering a word does not move or resize it.

## Output

Return strict JSON only:

```json
{
  "pass": true,
  "blockers": [],
  "majors": [],
  "minors": [],
  "notes": []
}
```

- `blockers`: wrong sense, missing target, unconfirmed C/D commonness,
  wrong translation, unanswerable task, unsafe/incorrect content.
- `majors`: unnatural sentence, over-level non-target, ambiguous answer,
  sentence-alignment failure.
- `minors`: style nits that do not block delivery.
- `pass` is true only when `blockers` and `majors` are empty.
- Each issue must cite a location, quote the problem, and suggest a fix. Do not
  rewrite the whole session.
- If anything is uncertain, say so in `notes`; do not silently pass it.

## After review

- If `pass` is false: make **one targeted repair**, then re-review the changed
  parts (or the whole session if the repair touches many groups).
- If `pass` is true: run `scripts/pipeline.py` once and do one browser pass.
- A programmatic `--verify` pass is not a substitute for this review.
