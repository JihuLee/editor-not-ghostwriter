#!/usr/bin/env python3
"""Check that every quotation in the voice notes really occurs in the author's samples.

usage:
  python check_notes.py work/voice_notes.md --samples sample1.tex folder/ ... [--config work/config.json]

The notes are written by a model that read the samples, and the editor follows them in every later run,
so a quotation that was retyped from memory would teach it a habit the author does not have.

Checked: text in double quotes ("..." or curly) of three words or more. "..." inside a quotation stands
for left-out words; the parts around it must occur in that order in one sample.
Not checked: anything after "Fix:" or an arrow in the same bullet (that wording is the model's), and
quotations under three words, which occur by chance.
Compared: the words and their order. Case, punctuation, line breaks, LaTeX/Markdown markup and math are
ignored, so a changed comma is not caught, and neither is a wrong claim about a genuine quotation.
Exit code 1 when a quotation is not found.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent))
from enginepath import use_engine              # noqa: E402

MIN_WORDS = 3
QUOTE_RE = re.compile(r'"([^"]+)"|\u201c([^\u201d]+)\u201d')
FIX_RE = re.compile(r"\bfix(?:ed)?\b\W{0,4}:|->|=>|\u2192", re.I)
BLOCK_START_RE = re.compile(r"\s*(?:[-*+]\s|\d+[.)]\s|#{1,6}\s|\|)")
ELLIPSIS_RE = re.compile(r"\[?(?:\.\s?\.\s?\.|\u2026)\]?")
PLACEHOLDER_RE = re.compile(r"\b(?:MATH|REF|CODE|URL)\b")


def _blocks(notes: str):
    """(first line number, text) of each bullet, heading, table row or paragraph, wrapped lines joined."""
    start, buf = 0, []
    for n, line in enumerate(notes.split("\n"), start=1):
        if buf and (not line.strip() or BLOCK_START_RE.match(line)):
            yield start, " ".join(buf)
            buf = []
        if line.strip():
            if not buf:
                start = n
            buf.append(line.strip())
    if buf:
        yield start, " ".join(buf)


def _tokens(text: str) -> list:
    text = PLACEHOLDER_RE.sub(" ", text).replace("\u2019", "'").lower()
    return re.findall(r"[^\W_]+(?:'[^\W_]+)*", text)


def quotations(notes: str) -> list:
    """[(line, quotation), ...] for the quotations that claim to be the author's words."""
    out = []
    for line, text in _blocks(notes):
        fix = FIX_RE.search(text)
        for m in QUOTE_RE.finditer(text[:fix.start()] if fix else text):
            quote = m.group(1) or m.group(2)
            if len(_tokens(quote)) >= MIN_WORDS:
                out.append((line, quote))
    return out


def _haystacks(path: Path, config) -> list:
    """The sample as token strings: the extracted prose, and the whole text with markup removed
    (headings, captions and theorem statements are not prose, but notes may quote them)."""
    import docxprose
    import prose
    doc = prose.extract(path, config=config)
    texts = [" ".join(s.text for p in doc.paragraphs for s in p.sentences)]
    if doc.fmt == "docx":
        with zipfile.ZipFile(path) as z:
            root = ET.fromstring(z.read("word/document.xml"))
        texts.append(" ".join(docxprose._para_text(p) for p in root.iter(docxprose.W + "p")))
    else:
        texts.append(prose.fragment_prose(path.read_text(encoding="utf-8", errors="replace"), doc.fmt))
    return [" " + " ".join(_tokens(t)) + " " for t in texts]


def _occurs(parts, hay: str) -> bool:
    pos = 0
    for part in parts:
        i = hay.find(" " + " ".join(part) + " ", pos)
        if i < 0:
            return False
        pos = i + len(" ".join(part)) + 1
    return True


def check(notes: str, samples, config=None):
    """(number of quotations checked, [(line, quotation) not found in any sample])."""
    use_engine()
    import prose
    hays = [h for p in prose.collect_sources(samples) for h in _haystacks(Path(p), config)]
    found = quotations(notes)
    missing = []
    for line, quote in found:
        variants = []
        for clean in (quote, prose.fragment_prose(quote, "tex"), prose.fragment_prose(quote, "md")):
            parts = [t for t in map(_tokens, ELLIPSIS_RE.split(clean)) if t]
            if parts and parts not in variants:
                variants.append(parts)
        if not any(_occurs(v, h) for v in variants for h in hays):
            missing.append((line, quote))
    return len(found), missing


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("notes", help="voice_notes.md")
    ap.add_argument("--samples", nargs="+", required=True, help="the author's samples (files or folders)")
    ap.add_argument("--config", help="config.json, when one was written in step 3")
    a = ap.parse_args()
    config = json.loads(Path(a.config).read_text(encoding="utf-8")) if a.config else None
    n, missing = check(Path(a.notes).read_text(encoding="utf-8"), a.samples, config)
    print(f"{n} quotation(s) checked, {len(missing)} not found in the samples")
    for line, quote in missing:
        print(f'  line {line}: "{quote}"')
    if missing:
        print("Copy each one again from the sample file, or drop it together with the habit it was the evidence\n"
              "for. Do not repair it from memory. Quotation marks are for the author's own words only.")
    sys.exit(1 if missing else 0)


if __name__ == "__main__":
    main()
