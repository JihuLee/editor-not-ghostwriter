# editor-not-ghostwriter

**Let Claude edit your paper without making it sound like Claude.**

[![tests](https://github.com/JihuLee/editor-not-ghostwriter/actions/workflows/tests.yml/badge.svg)](https://github.com/JihuLee/editor-not-ghostwriter/actions/workflows/tests.yml)
[![release](https://img.shields.io/github/v/release/JihuLee/editor-not-ghostwriter)](https://github.com/JihuLee/editor-not-ghostwriter/releases/latest)
![python](https://img.shields.io/badge/python-3.9%2B-blue)
[![license](https://img.shields.io/badge/license-MIT-green)](LICENSE)

Ask an LLM to polish a draft and you get back someone else's paper: "delve", "pivotal", em dashes, a tidy
summary sentence at the end of every paragraph. Reviewers notice, and a "humanizer" pass afterwards does
not bring your voice back.

This project takes the other route. Give it a few things you wrote yourself, and it builds a **private
skill that edits like a copy editor, never a ghostwriter**, for Claude Code, claude.ai or Codex. It makes
the smallest change that fixes each problem. A guard script then reverts edits that touch math, numbers,
citations or the words that carry a claim, or that add AI-typical words, and lists the rest for you to check.

## What it looks like

Five edits proposed on a draft by the [demo author](examples/demo-author/). The guard keeps two and
reverts three:

```diff
@@ KEPT: fixes this author's recurring slips @@
- Batching the uploads allows to save most of that energy
+ Batching the uploads allows the sensor to save most of that energy
- The scheduler sends less samples per upload
+ The scheduler sends fewer samples per upload

@@ REVERTED: "Crucially" is a stock LLM opener (this author writes "We stress that") @@
- We stress that this rule needs no knowledge
+ Crucially, this rule needs no knowledge

@@ REVERTED: a copy editor does not change results @@
- Battery life went from 21 to 47 days
+ Battery life went from 21 to 48 days

@@ REVERTED: "novel" and "seamless" are not this author's words @@
- We presented a scheduler that batches uploads
+ We presented a novel scheduler that seamlessly batches uploads
```

Before any editing starts, the lint already ranks the two paragraphs an LLM "polished" as the ones that
read least like the author.

## Why it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/how-it-works-dark.png">
  <img alt="Built once from your own writing: your papers are measured by style_profile.py into your profile. Every revision: your draft goes to Claude for the smallest fix, diff_guard.py judges each edit against your profile, kept edits go into merged.tex, and reverted ones are listed in guard.md." src="docs/how-it-works.png">
</picture>

- **It edits, it doesn't rewrite.** A word, then a phrase, then a clause; one sentence in, one sentence
  out. Every word Claude doesn't write is a word that can't sound like Claude.
- **Your writing is the baseline.** It measures your sentence rhythm, punctuation, connectives and
  function words. If you really do write "intricate" or use em dashes, they stay. Only your own recurring
  slips get fixed. Optionally it also learns how you structure a paper (section order, lengths, titles)
  and points out where a draft departs from it.
- **Content is frozen.** Math, numbers (and what they count), citations, theorem statements, proofs and
  code are off limits, and an edit that flips a claim's direction, certainty or scope is reverted.
- **Reviewers start fresh.** Independent reviews (math, claims, grammar, and delivery: how clearly the
  text carries its points) look for problems without being told what was fixed, so earlier rounds can't
  inflate their verdict. Delivery findings are only suggestions; nothing changes unless you accept them.

The reasoning and sources are in [docs/design.md](docs/design.md).

## Quick start

You need about 3,000 words or more of your own writing (`.tex`, `.md`, `.txt` or `.docx`).

### Claude Code or Codex

**1. Install the plugin** (needs Python 3.9+; the installer needs Node.js 22.20+)

```bash
npx skills add JihuLee/editor-not-ghostwriter -g
```

Choose Claude Code, Codex or both when it asks which agents to install to. It installs two skills:
`build-voice-skill`, the builder, and `revise-in-voice`, the editing workflow your voice skill runs on.

**2. Point it at your writing**, a folder or single files:

```
/build-voice-skill  ~/papers/  ~/notes/blog/2025-sensors.md
```

A folder counts every `.tex`, `.md`, `.txt` and `.docx` file inside it, subfolders included; the builder
shows you the list first so you can leave out anything you didn't write yourself. In Codex, type
`$build-voice-skill` with the same paths, or just ask it to build your voice skill from them.

It asks a few questions, measures your style, finds your recurring slips, shows you what it noticed about
your writing so you can correct it, builds the skill, tests it on
your own text and installs it next to the builder (`~/.claude/skills/<name>/` or
`~/.agents/skills/<name>/`). To get new versions later, run `npx skills update`.

### Chat users (claude.ai)

For people who use Claude in the browser or the desktop app's chat rather than Claude Code. Nothing to
install on your computer: the scripts run in claude.ai's own sandbox.

1. Under **Customize > Plugins**, choose **Add > Add marketplace** and enter
   `JihuLee/editor-not-ghostwriter`. Turn on **Sync automatically**, then add **Voice Skill Builder**.
   Code execution must be enabled.
2. In a chat, attach your papers and ask Claude to build your voice skill.
3. Claude hands back `<name>.zip`. Upload it once under **Customize > Skills** and turn it on.

The plugin adds two skills, `build-voice-skill` and `revise-in-voice`. You never call `revise-in-voice`
yourself: your voice skill loads it whenever you ask it to work on a draft.

New versions arrive by themselves; you upload again only when you add samples or a standing request. The
plugin also shows up in Claude Code when you sign in there with the same account.

<details>
<summary><b>Other ways to install</b>: Claude Code or Codex plugin, zip upload, plain scripts</summary>

**Claude Code plugin**

```
/plugin install voice-skill-builder --marketplace JihuLee/editor-not-ghostwriter
```

Then start it with `/voice-skill-builder:build-voice-skill` followed by your files. On Claude Code older
than 2.1.275, run `/plugin marketplace add JihuLee/editor-not-ghostwriter` first, then
`/plugin install voice-skill-builder@editor-not-ghostwriter`. Marketplaces added this way do not
auto-update by default; turn it on for this one in the **Marketplaces** tab of `/plugin`.

**Codex plugin**

```
codex plugin marketplace add JihuLee/editor-not-ghostwriter
```

```
codex plugin add voice-skill-builder@editor-not-ghostwriter
```

**claude.ai without the marketplace**: download `voice-skill-builder.zip` from the
[latest release](https://github.com/JihuLee/editor-not-ghostwriter/releases/latest) and upload it under
**Customize > Plugins > Add > Upload plugin**. It does not update itself; repeat this for a new version.

**Plain scripts, no agent**: see [docs/usage.md](docs/usage.md#scripts-only).

</details>

## Using your skill

```
/my-voice Section 3 only. Grammar and clarity, no content changes.
/my-voice Reviewer comments are in reviews/R2.md. Fix what is fixable in the text; list the rest.
/my-voice Just lint draft.tex and tell me which paragraphs read least like me. Don't edit.
```

In Codex, start with `$my-voice` instead. You get `merged.tex` (your draft plus the accepted edits),
`guard.md` (what was kept, what was reverted and why), and a short list of what is left for you.

Your skill holds only your data: your measured style, slips, notes and requests. The editing workflow is
the plugin's `revise-in-voice` skill, which your skill loads by itself, so improvements to it reach your
skill without a rebuild ([how this works](docs/usage.md#your-skill-and-the-plugin)).

<sub>Built your skill before v0.9.0? It still carries its own older copy of the workflow. Ask the builder
to rebuild it once (no samples needed), then install or upload the result.</sub>

Want it to always do something, such as keeping figure captions short? Add a standing request; the builder
rebuilds your skill from its own files, so you don't need the samples again:

```
/build-voice-skill Add to my-voice: keep figure captions short and move experimental details to the text.
```

Or just say it while your skill is working ("from now on, always ..."): it follows the request for the
rest of the session and, at the end, offers to add it to your skill for good.

On claude.ai, ask in a chat: Claude hands you the rebuilt skill as a card, and **Save skill**, then
**Upload and replace**, swaps it in. (Claude Code cannot save to your claude.ai account, so there you would
get a zip to upload.) If you change your skill often, you can also keep it in a private GitHub repository
that claude.ai follows, so every rebuild arrives by itself; this is optional
([how](docs/usage.md#keeping-your-skill-in-a-private-repository-optional)).

## Good to know

- **Private by default.** Nothing leaves your machine except what Claude itself reads. The built skill
  quotes a few sentences from your samples, so keep it out of your repositories.
  [More on privacy](docs/usage.md#privacy).
- **English only** for now; see [docs/adding-a-language.md](docs/adding-a-language.md).
- **Heuristics, not proof.** A clean lint does not certify a text as human, and a flag does not prove LLM
  use. The guard's checks are mechanical too: a kept edit can still change meaning in a way its word lists
  miss, so read the diff. How much the skill improves real editing has not been measured yet
  ([docs/evaluation.md](docs/evaluation.md)).
- **Your voice, your work.** This is for getting editing help without losing your voice, not for passing
  off generated text as your own. Check your venue's policy on AI assistance; the skill marks any passage
  Claude drafts so you can rewrite or disclose it.

## More

- [docs/usage.md](docs/usage.md): how the pieces fit, the full guard rules, the demo author, repository
  layout
- [docs/design.md](docs/design.md): why it works this way, with sources
- [docs/ai-tells.md](docs/ai-tells.md): the words and devices the lint and the guard watch for
- [CONTRIBUTING.md](CONTRIBUTING.md)

## License

MIT. The delivery review adapts principles from [SciWrite](https://github.com/labarba/sciwrite) by Lorena A.
Barba ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)), shortened and reworded; SciWrite draws
on Kristin Sainani's *Writing in the Sciences*.
