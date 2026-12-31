# Evaluation

Three different questions, kept apart:

1. **Does the code do what its rules say?** Deterministic tests, run on every change.
2. **Does a part of the builder do its own job on writing it has not seen?** A component check, run when that
   part changes. Section 4 records them.
3. **Does the skill make drafts better while keeping the author's meaning and voice?** An editing
   evaluation with models and people. **Not run yet.** Nothing in this repository should be read as
   evidence of editing quality until it is.

A drop in AI-tell counts is not an improvement on its own: an untouched draft has none added, and a
heavy rewrite can remove every listed word while losing the author.

## 1. Code tests (deterministic)

`python -m unittest discover -s tests -v` runs them. Besides extraction, building and installing, they
pin these guard behaviours:

| Case | Expected |
|---|---|
| Claim changes with everything else clean: increases→decreases, may→will, associated with→causes, some→all, upper→lower bound, suggest→show, dropped "not" | reverted, listed under "Meaning checks" |
| Numbers: two values swapped, fifteen→twenty, a number deleted, 15 ms→15 s, ten→10 | reverted |
| Grammar fixes: agreement, articles, prepositions, less→fewer, much→many, "the same as", grammar next to numbers | kept clean |
| A recorded slip whose fix swaps a claim word ("not favorable than"→"less favorable than") | kept with a warning |
| An author's own tier-B word added in many edits | each edit kept, total reported under "Cumulative changes" |
| Text that needs no edit | no edits |

How often the new checks block a correct fix, measured when they were added:

- 24 hand-made grammar fixes (`tests/test_guard_lint.py` holds most of them): 1 reverted, the
  "not favorable than" case, which is kept with a warning once it is on the author's watchlist.
- 31 real recurring-slip fixes applied to one author's own papers (private, not in the repository):
  0 reverted, 2 kept with a warning.

These are small fixed sets, not a sample of real editing.

## 2. Editing evaluation (protocol, not run)

**Conditions.** The same model, inputs and generation settings for each:

- A. a generic "polish this" request;
- B. a generic minimal-edit request;
- C. the skill before the change under test;
- D. the skill after it;
- plus the untouched draft as a baseline.

**Material.**

- Profile samples and evaluation manuscripts come from different documents.
- Several authors, and several section types (Introduction, Methods, Discussion).
- Public fixtures for regression tests are kept apart from authors' private material.

**Measures.**

- Rate of real errors fixed, against errors annotated in advance.
- Rate of unneeded edits.
- Claims, conditions and uncertainty preserved, judged edit by edit.
- Padding and repetition reduced, where the draft had them.
- The author's own judgement that the result still sounds like them.
- Naturalness and clarity for a reader who does not know the condition.
- Amount of change, and the follow-up work the author needed.

**Reading the results.**

- The untouched draft wins every preservation measure. Read preservation together with the error-fix
  rate.
- A detector's score is not an editing-quality score.
- Report untested measures as untested.

## 3. Sources, rules and what would test them

The 2026-11 entries were cited in a review of this repository and have not been re-read for this change;
they motivate a rule, they do not confirm it. No rule here has been tested by the editing evaluation.

| Source | Rule in this repository | Measure that would test it | Status |
|---|---|---|---|
| Kobak et al.; Czuma; MAKE 2026 (design.md §1) | tier-A/B word lists, em-dash rule | unneeded edits; author's voice judgement | in design.md since v0.1; untested |
| Liang et al. (design.md §2) | every rule relative to the author's samples | voice judgement for non-native authors | in design.md since v0.1; untested |
| ARIS; Nguyen et al. (design.md §4, §6) | fresh reviewers; two rounds | real errors found per round | in design.md since v0.1; operating choice |
| Hans et al. (design.md §5) | optional detector as a diagnostic | none (not an editing measure) | in design.md since v0.1 |
| Abdulhai et al., arXiv:2603.18161 (review, 2026-11) | meaning check on claim words; meaning review after the guard | claims, conditions and uncertainty preserved | cited, not re-read; rule tested on fixed cases only |
| Baumler et al., ACL 2026; Agarwal et al., arXiv:2409.11360 (review, 2026-11) | cumulative-use report; voice notes on stance and directness | voice judgement; unneeded edits | cited, not re-read; report only |
| Shan et al., EMNLP 2026; Miletić & Falk, LREC 2026 (review, 2026-11) | the separation in this file | all of section 2 | cited, not re-read; protocol not run |
| Barba, SciWrite; Sainani (design.md §9) | delivery review lens; its findings applied only when the author accepts them | findings a careful editor agrees with; share accepted; voice judgement after accepted ones | added in v0.8; untested |

## 4. Component checks

A change to one part is measured on that part: its effect on the final edit is indirect and would drown in
the variation between runs. The rule for adopting the change is written down before the results.

### Quotation check (`check_notes.py`, v0.11.0)

**Question.** How often do freshly written voice notes hold a quotation that is not in the samples, and how
often does the check reject a genuine one?

**Material.** Three PhD theses published under CC BY 4.0, chapters only (no papers with co-authors):
A, [xu-cheng/thesis](https://github.com/xu-cheng/thesis) (LaTeX: introduction, related works, knn, conclusions);
B, [abusse/phd-thesis](https://github.com/abusse/phd-thesis) (LaTeX: chapters 1, 3, 4, 9);
C, [ashwinvis/phd-thesis](https://github.com/ashwinvis/phd-thesis) (Markdown: chapters 00 and 01).

**Procedure.** For each author, three fresh agents write the voice notes independently, following step 5 and
`voice_notes_guide.md` but without running the check. The check then runs on each first draft. Every rejected
quotation is looked up in the source by hand and called *altered* (the words differ from the source, or it is
not the author's text) or *false alarm* (the words are there, or the text was never offered as a quotation).
The quotations the check skips are read too. As a test of sensitivity, one word of each genuine quotation is
replaced and the check run again.

**Rule, set before the run.**

- False alarms at most 2% of the quotations checked: adopt.
- More than 2%: fix the cause, then measure again on other authors.
- No altered quotation at all: keep the check as a cheap safeguard, and do not claim that it solves a
  problem seen in practice.

**Results (2026-12-31, one model, nine sets of notes).**

| | A | B | C | Total |
|---|---|---|---|---|
| Quotations checked | 121 | 146 | 152 | 419 (333 distinct) |
| Not found | 0 | 0 | 0 | 0 |

- False alarms: 0 of 419. Altered quotations: 0 of 419.
- A stricter comparison that also counts case, punctuation and markup agreed on 418; the other differs only in
  markup or case.
- Skipped quotations: none of those offered as the author's words was altered. But when one bullet lists
  several slips, the author's words after the first `Fix:` are skipped without a message.
- Sensitivity: a random word swapped in, 417 of 417 caught; an "s" added or removed, 418 of 419; a word left
  out, 410 of 418. The nine that passed are phrases that also occur in the samples ("and the") or a word lost
  next to a `...`.

**Decision.** Adopted under the third rule: a cheap safeguard that costs nothing on this material, not a fix for
a problem seen in practice. The nine notes give no sign of invented quotations; they do not show that it never
happens.

**Limits.** One model, samples of 8,000 to 11,500 words that fit in its context whole, no Word files. The guide told
the writers that quotations would be looked up, which may itself have kept them careful; notes written with
the older guide were not measured. Whether showing the notes to the author helps is a separate question,
below.

### The author's round (v0.11.0)

**Question.** Does an author, shown the habits once, correct any of them? If none, the round should be optional.

**Procedure.** One author was shown the notes of a voice skill built earlier from their papers (11 files, 21,061
words) in the form `references/interview.md` prescribes: one table and four questions.

**Results (2026-12-31).**

| | Shown | Not really theirs | To drop | Missing |
|---|---|---|---|---|
| "How the author writes" | 8 | 0 | 0 | |
| "Keep as is" | 4 | 2 | 0 | |
| Total | 12 | 2 | 0 | 0 |

The author answered in two sentences and did not answer the question about unused devices separately, so its
default stands. Asked about the effort, the author found the questions easy enough to answer. Both corrections were in "Keep as is", which asks for only two occurrences and tells the
editor to protect the phrasing in every later run.

**Decision.** Keep the round. One message found two protected habits that no script could have questioned.

**Limits.** One author, one set of notes, no comparison, and no measure of whether the corrected notes lead to
better edits.
