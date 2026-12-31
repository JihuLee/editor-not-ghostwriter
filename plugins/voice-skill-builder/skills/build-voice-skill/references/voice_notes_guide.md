# Writing the voice notes

The profile captures what can be counted. The voice notes capture what has to be read: how this person
builds a paragraph, which odd phrasings are deliberate, which mistakes they repeat. The built skill's
editor reads these notes before every edit, so write them as instructions to that editor.

The built `author_voice.md` puts generated sections first (measured habits, the connectives and frequent
sentence openers, and the watchlist table from `watchlist.json`), then these notes. Do not repeat the
numbers or the watchlist here; add what reading reveals.

## How to read

1. Read `WORK/stats.md` and `WORK/watchlist.json` first, so you know what is already covered.
2. Read a spread of each sample rather than one section: the opening, a methods or argument section, a
   results or discussion section, and the closing. At least 2,000 words in total, more for a varied corpus.
3. Compare the connectives in `stats.md` with what you read. The connective list is a fixed vocabulary;
   a signpost the author repeats that the list missed belongs under "Keep as is".
4. Write `WORK/voice_notes.md` with the template below. Replace every `<!-- FILL ... -->` comment; the
   build refuses notes that still contain one.

## Rules

- Quote only the author's own words from the samples. Quotes are at most 12 words everywhere, except the
  worked examples, which may quote up to 30 words.
- Copy each quote from the sample file, never from memory: `check_notes.py` (SKILL.md, step 5) looks up
  every quote of three words or more. Use double quotation marks only for the author's words. Mark left-out
  words with `...`, and write your own wording of a fix after `Fix:`, also inside a bullet.
- Copy wording, never findings: no result numbers, data or claims from the samples, which may be
  unpublished. Leave out co-authors' text and the names of collaborators or reviewers.
- Describe habits; do not grade them. "Opens most paragraphs with the claim, then the evidence" is useful;
  "writes clearly" is not.
- "How the author writes": record a habit only if it appears in more than one sample, or many times in
  one. "Keep as is": any correct idiosyncrasy that appears at least twice.
- When you cannot tell whether something is a slip or a deliberate idiosyncrasy, list it under
  "Keep as is", so the editor leaves it alone.
- Record only what the samples show. A preference the author states ("I want shorter captions") is not an
  observation: it goes in `requests.md` as a standing request (SKILL.md, step 6), not in these notes.

## Template

```markdown
### How the author writes

<!-- FILL: 5-10 bullets on habits the numbers do not capture: how paragraphs open, develop and close; how
claims and results are stated and how firmly (the author's stance, directness, and how they mark
uncertainty); how they bring in a source ("Smith (2015) argues" or a claim with the citation in
parentheses); whether they argue from concrete cases or from the general point; how notation or terms
are introduced; favourite constructions. Each bullet ends with one short example quoted from the
samples. -->

### Slips a pattern cannot catch

<!-- FILL: recurring errors that need reading to spot, such as subject-verb agreement across a long
subject, article use with plural nouns, verb patterns, tense switches. One short example each, then
`Fix:` and the minimal fix. Write "None found." if there are none. -->

### Keep as is

<!-- FILL: idiosyncratic but correct phrasings that are part of the voice, including signposts the
connective list missed, so that neither the editor nor the reviewers "fix" them. -->

### Worked examples of minimal fixes

<!-- FILL: 3-5 real sentences from the samples, each followed by the smallest fix and a one-line reason.
Draw on the watchlist slips and the section above. Format:
- Original: "..."
  Fix: "..." (reason)
If the samples have no errors worth showing, give 3 examples of edits the editor should NOT make, with
the reason. -->

### Structure

<!-- FILL only when the profile was measured with --structure; otherwise delete this part, heading
included. 3-6 bullets that the numbers in stats.md cannot give: how section titles are worded
(descriptive noun phrases, the method's name in a title, patterns such as "Effect of X"), what each kind
of section contains and in what order (how Experiments open, where settings and baselines go, what the
conclusion covers), and which headings in the samples are template or venue boilerplate rather than the
author's choice. Quote one short title as an example for each. -->
```
