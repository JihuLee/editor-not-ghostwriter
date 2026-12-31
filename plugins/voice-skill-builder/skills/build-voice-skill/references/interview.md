# Interview

Ask these in one round (one AskUserQuestion call when that tool exists; otherwise one short message).
Offer the default first. Skip any question the conversation already answered.

1. **Samples.** "Which files did you write yourself? Leave out sections a co-author wrote and anything you
   polished with an AI tool, since the samples become the baseline your future drafts are compared with."
   - Default: the files the user already shared, all treated as self-written.
   - If the user named a folder, show the `style_profile.py FOLDER --list` output (step 2 of SKILL.md)
     with this question, so they can drop the files they did not write alone.
   - If a file is co-authored, ask which sections are theirs and keep only those (copy them into a new
     file in `WORK/samples/`).

2. **Skill name and label.** "What should the skill be called, and how should its notes refer to you?"
   - Default name: the user's first name plus `-voice` (`alex-voice`) when you know it, otherwise
     `my-voice`. A personal name keeps the skill's description distinct from other writing skills.
     Lowercase letters, digits and hyphens; at most 64 characters; no "claude" or "anthropic".
   - Default label: the user's first name when you know it, otherwise "the author".

3. **Theorem-like text.** Only ask if the samples are LaTeX with theorem environments or proofs.
   "Should the editor leave theorem statements and proofs alone (safer), or may it fix grammar in proofs?"
   - Default: leave them alone. If the user wants proofs editable, put `"proof"` in
     `latex.unfrozen_envs` in `config.json`. Theorem statements stay frozen either way.

4. **Where to install.** "Where will you use the skill?"
   - Default in Claude Code: the personal skills folder (`~/.claude/skills/`); in Codex:
     `~/.agents/skills/`.
   - Other options: this project's `.claude/skills/` or `.agents/skills/` (do not commit it if the
     repository is public), or a .zip for claude.ai.

5. **Standing requests (optional).** "Is there anything the editor should always do or watch for in your
   drafts? For example: keep figure captions short."
   - Default: none. Requests can be added later without the samples (SKILL.md, "Updating the skill").

6. **Section structure (optional).** Only ask if the samples include whole papers or long documents with
   headings. "Should the skill also learn how you structure a paper: section order, how long each part
   runs, how you use headings and word titles? It then reports drafts that depart from that; it never
   restructures them."
   - Default: no. It needs whole papers among the samples; with only a few, it records ranges and
     examples rather than rules.

# Checking the notes with the author

After step 5 of SKILL.md, once `check_notes.py` passes. Send one message: a table of the habits under "How
the author writes" and "Keep as is" (one row each: a number, the habit in a few words, its quoted example),
then these questions. Tell the author that "looks right" is a complete answer.

1. "Which of these are wrong, or accidents of one paper (a co-author, a copy-editor, a template)?"
   - Take them out of the notes.
2. "Which are right, but habits you would rather drop?"
   - Take them out of the notes, so the editor does not protect them. If the author wants the editor to act
     on one, make it a standing request, checked as in step 6. A habit that is an outright error goes in
     `watchlist.json` instead.
3. "Is anything you recognise as yours missing?"
   - Add it to the notes when the samples show it, with a quotation. Otherwise it is a preference, so it
     becomes a standing request.
4. Only when `stats.md` shows em dashes (spaced en dashes included) under 0.3, contractions under 0.2 or
   exclamation marks under 0.1 per 1,000 words; name only those: "Your samples have almost no
   [contractions]. The editor will never add one. Is that right?"
   - Default: yes. If they do use the device, add `em_dash`, `contraction` or `exclamation` to `allow` in
     `config.json` (`references/config_format.md`).

Run `check_notes.py` again if the notes changed. Do not ask for a second round of approval.
