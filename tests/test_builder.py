import json
import os
import re
import subprocess
import sys
import unittest
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

from _paths import BUILDER, DEMO, ENGINE, ENGINE_SKILL, PLUGIN, ROOT, SAMPLES, SKILL
import build_skill
import check_notes
import find_slips
import style_profile
import voice_rules
from test_extract import make_docx

PY = sys.executable
INPUTS = DEMO / "build-inputs"


def run(*args, env=None, cwd=None):
    return subprocess.run([PY, *map(str, args)], capture_output=True, text=True, env=env, cwd=cwd)


class TestNames(unittest.TestCase):
    def test_name_rules(self):
        self.assertEqual(build_skill.check_name("alex-voice"), [])
        self.assertTrue(build_skill.check_name("Alex-Voice"))
        self.assertTrue(build_skill.check_name("my-claude-voice"))
        self.assertTrue(build_skill.check_name("a" * 65))
        self.assertTrue(build_skill.check_name("double--hyphen"))


class TestFindSlips(unittest.TestCase):
    def test_demo_slips_found(self):
        found = find_slips.scan(SAMPLES)
        self.assertEqual(len(found["allow/enable/permit to + verb"]["hits"]), 4)
        self.assertEqual(len(found["despite of"]["hits"]), 2)
        self.assertEqual(len(found["less + countable plural"]["hits"]), 2)

    def test_folder_gives_the_same_hits(self):
        by_file = find_slips.scan(SAMPLES)
        by_folder = find_slips.scan([DEMO / "samples"])
        self.assertEqual({k: len(v["hits"]) for k, v in by_file.items()},
                         {k: len(v["hits"]) for k, v in by_folder.items()})


class TestCheckNotes(unittest.TestCase):
    TEX = ("\\documentclass{article}\n\\newcommand{\\sys}{Breeze}\n\\begin{document}\n"
           "\\section{Effect of the sampling rate}\nWe \\emph{stress} that \\sys is a fast-\nchanging controller, and "
           "$x(t)$ denotes the\nconcentration \\citep{a}. It doesn\u2019t need a clock.\n\\end{document}\n")

    def missing(self, notes, text=None, name="s.tex"):
        with TemporaryDirectory() as d:
            p = Path(d) / name
            p.write_text(text or self.TEX, encoding="utf-8")
            return [q for _, q in check_notes.check(notes, [p])[1]]

    def test_demo_notes_pass(self):
        n, missing = check_notes.check((INPUTS / "voice_notes.md").read_text(encoding="utf-8"), SAMPLES)
        self.assertGreater(n, 8)
        self.assertEqual(missing, [])

    def test_genuine_quotations_are_found(self):
        for q in ["We stress that Breeze is", "we stress that \\sys is a fast-changing controller",
                  "$x(t)$ denotes the concentration", "We stress that ... denotes the concentration.",
                  "It doesn't need a clock", "Effect of the sampling rate"]:
            self.assertEqual(self.missing(f'- A habit: "{q}".'), [], q)
        self.assertEqual(self.missing("- Curly, wrapped: \u201cWe stress\n  that Breeze\u201d."), [])

    def test_invented_quotations_are_reported(self):
        for q in ["We stress that Breeze was", "We emphasize that Breeze is",
                  "denotes the concentration ... We stress that", "stress that Bree"]:
            self.assertEqual(self.missing(f'- A habit: "{q}".'), [q], q)

    def test_fixes_and_short_quotations_are_not_checked(self):
        self.assertEqual(self.missing('- Original: "We stress that Breeze is"\n  Fix: "We stress that it is" ("that" is fine)\n'
                                      '- "We stress that" -> "We stress it is so"\n- Uses "in fact" often.'), [])
        # a fix in one bullet does not switch the check off for the next
        self.assertEqual(self.missing('- "We stress that". Fix: "x y z w"\n- "not in the sample"'), ["not in the sample"])

    def test_word_and_markdown_samples(self):
        self.assertEqual(self.missing('- "keep the raw readings"', "# T\n\nKeep the **raw** [readings](u).\n", "s.md"), [])
        with TemporaryDirectory() as d:
            p = Path(d) / "s.docx"
            p.write_bytes(make_docx([("Heading1", "Notes from the field"), (None, "Sensors drift over time.")]))
            notes = '- "Notes from the field"\n- "sensors drift over time"\n- "sensors drift over night"'
            self.assertEqual(check_notes.check(notes, [p]), (3, [(3, "sensors drift over night")]))

    def test_cli(self):
        r = run(BUILDER / "check_notes.py", INPUTS / "voice_notes.md", "--samples", DEMO / "samples")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn(" 0 not found", r.stdout)


class TestFolderSamples(unittest.TestCase):
    def test_folder_profile_equals_file_profile(self):
        by_file = style_profile.build_profile(SAMPLES)
        by_folder = style_profile.build_profile([DEMO / "samples"])
        self.assertEqual(by_file, by_folder)

    def test_list_prints_files_and_total(self):
        r = run(ENGINE / "style_profile.py", DEMO / "samples", "--list")
        self.assertEqual(r.returncode, 0, r.stderr)
        for p in SAMPLES:
            self.assertIn(p.name, r.stdout)
        self.assertIn("words of prose in 3 file(s)", r.stdout)


class TestEndToEnd(unittest.TestCase):
    """measure -> build -> validate -> package -> install, as the builder skill does it."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = TemporaryDirectory()
        cls.work = Path(cls.tmp.name)
        r = run(ENGINE / "style_profile.py", *SAMPLES, "-o", cls.work / "profile.json", "--md", cls.work / "stats.md")
        assert r.returncode == 0, r.stderr
        cls.out = cls.work / "build" / "demo-voice"
        r = run(BUILDER / "build_skill.py", "--name", "demo-voice", "--author", "the demo author",
                "--profile", cls.work / "profile.json", "--notes", INPUTS / "voice_notes.md",
                "--watchlist", INPUTS / "watchlist.json", "--out", cls.out)
        assert r.returncode == 0, r.stderr + r.stdout

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_layout(self):
        """The default build holds the author's data only and hands the workflow to revise-in-voice."""
        files = sorted(p.relative_to(self.out).as_posix() for p in self.out.rglob("*") if p.is_file())
        self.assertEqual(files, ["SKILL.md", "references/author_profile.json", "references/author_stats.md",
                                 "references/author_voice.md"])
        text = (self.out / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\nname: demo-voice\n"))
        self.assertNotIn("{{", text)
        self.assertIn("`revise-in-voice`", text)
        self.assertIn("JihuLee/editor-not-ghostwriter", text)
        prof = json.loads((self.out / "references" / "author_profile.json").read_text(encoding="utf-8"))
        self.assertEqual(len(prof["watchlist"]), 3)
        self.assertEqual(prof["skill"]["name"], "demo-voice")
        self.assertEqual(prof["skill"]["kind"], "voice")

    def test_standalone_layout(self):
        out = self.work / "build-standalone" / "demo-voice"
        r = run(BUILDER / "build_skill.py", "--name", "demo-voice", "--author", "the demo author",
                "--profile", self.work / "profile.json", "--notes", INPUTS / "voice_notes.md",
                "--watchlist", INPUTS / "watchlist.json", "--out", out, "--standalone")
        self.assertEqual(r.returncode, 0, r.stderr)
        for rel in ["references/reviewer_prompt.md", "scripts/diff_guard.py", "scripts/ai_tell_lint.py",
                    "scripts/lexicon_en.py", "scripts/voice_rules.py"]:
            self.assertTrue((out / rel).exists(), rel)
        text = (out / "SKILL.md").read_text(encoding="utf-8")
        engine = (ENGINE_SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\nname: demo-voice\n"))
        self.assertIn("# Voice-preserving revision for the demo author\n", text)
        self.assertNotIn("setup:start", text)
        self.assertIn('ENGINE_DIR="$SKILL_DIR"; VOICE_DIR="$SKILL_DIR"', text)
        # the workflow itself is the engine's, word for word
        self.assertTrue(text.endswith(engine.split("<!-- setup:end -->", 1)[1]))
        r = run(BUILDER / "validate_skill.py", out, "--samples", *SAMPLES)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        r = run(out / "scripts" / "ai_tell_lint.py", DEMO / "draft.tex",
                "--profile", out / "references" / "author_profile.json")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("tier-A 'delve'", r.stdout)
        # a rebuild without --standalone turns it into a voice skill with the same data
        thin = self.work / "build-thin-again" / "demo-voice"
        r = run(BUILDER / "build_skill.py", "--from-skill", out, "--out", thin)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse((thin / "scripts").exists())
        self.assertEqual((thin / "references" / "author_voice.md").read_text(encoding="utf-8"),
                         (out / "references" / "author_voice.md").read_text(encoding="utf-8"))

    def test_delivery_lens_and_attribution(self):
        prompt = (ENGINE_SKILL / "references" / "reviewer_prompt.md").read_text(encoding="utf-8")
        self.assertIn("- **delivery**:", prompt)
        self.assertIn("HABITS", prompt)
        for credit in ["SciWrite by Lorena A. Barba", "https://github.com/labarba/sciwrite", "CC BY 4.0",
                       "https://creativecommons.org/licenses/by/4.0/", "shortened"]:
            self.assertIn(credit, prompt)
        skill = (ENGINE_SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("Delivery findings are suggestions", skill)
        self.assertIn("research paper", skill)

    def test_voice_rules(self):
        profile = self.out / "references" / "author_profile.json"
        r = run(ENGINE / "voice_rules.py", "--profile", profile)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("# Voice rules for the demo author", r.stdout)
        self.assertIn("Voice skill `demo-voice`", r.stdout)
        self.assertIn("Never add: tier-A words", r.stdout)
        self.assertIn('"Additionally,"', r.stdout)
        self.assertIn("`thm`", r.stdout)
        pr = json.loads(profile.read_text(encoding="utf-8"))
        newer = self.work / "newer_profile.json"
        newer.write_text(json.dumps(dict(pr, version=max(voice_rules.PROFILE_FORMATS) + 1)), encoding="utf-8")
        r = run(ENGINE / "voice_rules.py", "--profile", newer)
        self.assertEqual(r.returncode, 2)
        self.assertIn("Update the voice-skill-builder plugin", r.stderr)
        older = self.work / "older_profile.json"
        older.write_text(json.dumps(dict(pr, version=1)), encoding="utf-8")
        r = run(ENGINE / "voice_rules.py", "--profile", older)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("NOTE:", r.stdout)
        self.assertEqual(run(ENGINE / "voice_rules.py", "--profile", INPUTS / "watchlist.json").returncode, 2)

    def test_validate_passes(self):
        r = run(BUILDER / "validate_skill.py", self.out, "--samples", *SAMPLES)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("0 failure(s)", r.stdout)

    def test_validate_checks_quotations(self):
        notes = self.work / "bad_notes.md"
        notes.write_text((INPUTS / "voice_notes.md").read_text(encoding="utf-8")
                         + '\n- Closes with a call: "we invite the reader to build one".\n', encoding="utf-8")
        out = self.work / "build-bad-notes" / "demo-voice"
        r = run(BUILDER / "build_skill.py", "--from-skill", self.out, "--notes", notes, "--out", out,
                "--add-request", 'Never write "this request is no quotation" for me.')
        self.assertEqual(r.returncode, 0, r.stderr)
        r = run(BUILDER / "validate_skill.py", out, "--samples", *SAMPLES)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("1 not found: \"we invite the reader to build one\"", r.stdout)
        # with only some of the samples at hand, a missing quotation proves nothing
        r = run(BUILDER / "validate_skill.py", out, "--samples", SAMPLES[0])
        self.assertIn("WARN  quotations in the voice notes", r.stdout)

    def test_built_skill_runs_on_draft(self):
        r = run(ENGINE / "ai_tell_lint.py", DEMO / "draft.tex",
                "--profile", self.out / "references" / "author_profile.json")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("tier-A 'delve'", r.stdout)
        self.assertIn('"allows to"', r.stdout)

    def test_package_layout(self):
        r = run(BUILDER / "package_skill.py", self.out, "-o", self.work / "dist")
        self.assertEqual(r.returncode, 0, r.stderr)
        with zipfile.ZipFile(self.work / "dist" / "demo-voice.zip") as z:
            names = z.namelist()
        self.assertIn("demo-voice/SKILL.md", names)
        self.assertTrue(all(n.startswith("demo-voice/") for n in names))
        self.assertFalse(any("__pycache__" in n for n in names))

    def test_install_and_backup(self):
        home = self.work / "home"
        env = dict(os.environ, HOME=str(home), USERPROFILE=str(home))
        r = run(BUILDER / "install_skill.py", self.out, env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((home / ".claude" / "skills" / "demo-voice" / "SKILL.md").exists())
        self.assertIn("revise-in-voice", r.stdout)       # the engine is not installed next to it
        r = run(BUILDER / "install_skill.py", self.out, env=env)
        self.assertNotEqual(r.returncode, 0)
        r = run(BUILDER / "install_skill.py", self.out, "--force", env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        skills = sorted(p.name for p in (home / ".claude" / "skills").iterdir())
        self.assertEqual(skills, ["demo-voice"])
        self.assertEqual(len(list((home / ".claude" / "skill-backups").iterdir())), 1)

    def test_install_for_codex(self):
        home = self.work / "codex-home"
        env = dict(os.environ, HOME=str(home), USERPROFILE=str(home))
        r = run(BUILDER / "install_skill.py", self.out, "--agent", "codex", env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((home / ".agents" / "skills" / "demo-voice" / "SKILL.md").exists())
        self.assertFalse((home / ".claude").exists())
        self.assertIn("$demo-voice", r.stdout)
        r = run(BUILDER / "install_skill.py", self.out, "--agent", "codex", "--force", env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(list((home / ".agents" / "skill-backups").iterdir())), 1)
        project = self.work / "codex-project"
        project.mkdir()
        r = run(BUILDER / "install_skill.py", self.out, "--agent", "codex", "--scope", "project", cwd=project)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((project / ".agents" / "skills" / "demo-voice" / "SKILL.md").exists())

    def test_install_dest_backup_stays_beside_dest(self):
        dest = self.work / "elsewhere" / "skills"
        r = run(BUILDER / "install_skill.py", self.out, "--dest", dest)
        self.assertEqual(r.returncode, 0, r.stderr)
        r = run(BUILDER / "install_skill.py", self.out, "--dest", dest, "--force")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual([p.name for p in dest.iterdir()], ["demo-voice"])
        self.assertEqual(len(list((dest.parent / "skill-backups").iterdir())), 1)

    def test_publish_to_private_repo(self):
        repo = self.work / "my-voice-repo"
        repo.mkdir()
        r = run(BUILDER / "publish_skill.py", self.out, "--repo", repo)
        self.assertEqual(r.returncode, 0, r.stderr)
        plugin = repo / "plugins" / "demo-voice"
        market = json.loads((repo / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
        self.assertEqual(market["plugins"][0]["source"], "./plugins/demo-voice")
        manifest = json.loads((plugin / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual((manifest["name"], manifest["version"]), ("demo-voice", "1.0.0"))
        published = sorted(p.relative_to(plugin / "skills" / "demo-voice").as_posix()
                           for p in (plugin / "skills" / "demo-voice").rglob("*") if p.is_file())
        self.assertEqual(published, sorted(p.relative_to(self.out).as_posix()
                                           for p in self.out.rglob("*") if p.is_file()))
        self.assertTrue((repo / "README.md").exists())

        # the same build again changes nothing; a rebuild with a new request raises the version
        r = run(BUILDER / "publish_skill.py", self.out, "--repo", repo)
        self.assertIn("unchanged", r.stdout)
        rebuilt = self.work / "build-publish" / "demo-voice"
        r = run(BUILDER / "build_skill.py", "--from-skill", plugin / "skills" / "demo-voice",
                "--add-request", "Flag undefined acronyms.", "--out", rebuilt)
        self.assertEqual(r.returncode, 0, r.stderr)
        r = run(BUILDER / "publish_skill.py", rebuilt, "--repo", repo)
        self.assertEqual(r.returncode, 0, r.stderr)
        manifest = json.loads((plugin / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["version"], "1.0.1")
        self.assertIn("Flag undefined acronyms.",
                      (plugin / "skills" / "demo-voice" / "references" / "author_voice.md").read_text(encoding="utf-8"))
        self.assertNotEqual(run(BUILDER / "publish_skill.py", INPUTS, "--repo", repo).returncode, 0)

    def test_config_is_checked(self):
        bad = self.work / "bad_config.json"
        bad.write_text('{"latex": {"frozen": ["x"]}}', encoding="utf-8")
        r = run(BUILDER / "build_skill.py", "--name", "cfg-voice", "--profile", self.work / "profile.json",
                "--notes", INPUTS / "voice_notes.md", "--config", bad, "--out", self.work / "build" / "cfg-voice")
        self.assertNotEqual(r.returncode, 0)

    def test_standing_requests_and_rebuild_from_skill(self):
        reqs = self.work / "requests.md"
        reqs.write_text("- Keep figure captions short.\n", encoding="utf-8")
        first = self.work / "build-req" / "demo-voice"
        r = run(BUILDER / "build_skill.py", "--name", "demo-voice", "--author", "the demo author",
                "--profile", self.work / "profile.json", "--notes", INPUTS / "voice_notes.md",
                "--watchlist", INPUTS / "watchlist.json", "--requests", reqs,
                "--add-request", "Report long abstracts.", "--out", first)
        self.assertEqual(r.returncode, 0, r.stderr)
        voice = (first / "references" / "author_voice.md").read_text(encoding="utf-8")
        self.assertTrue(voice.endswith("## Standing requests from the author\n\n"
                                       "- Keep figure captions short.\n- Report long abstracts.\n"))

        # rebuild from the skill alone (no samples, profile or notes), adding one more request
        second = self.work / "build-from" / "demo-voice"
        r = run(BUILDER / "build_skill.py", "--from-skill", first, "--add-request", "Flag undefined acronyms.",
                "--out", second)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual((second / "references" / "author_voice.md").read_text(encoding="utf-8"),
                         voice + "- Flag undefined acronyms.\n")
        a, b = (json.loads((d / "references" / "author_profile.json").read_text(encoding="utf-8"))
                for d in (first, second))
        self.assertEqual(a, b)
        self.assertEqual((first / "SKILL.md").read_text(encoding="utf-8"),
                         (second / "SKILL.md").read_text(encoding="utf-8"))

        # --requests replaces the list; a skill without requests rebuilds unchanged
        only = self.work / "only.md"
        only.write_text("- Only this.\n", encoding="utf-8")
        third = self.work / "build-replace" / "demo-voice"
        r = run(BUILDER / "build_skill.py", "--from-skill", second, "--requests", only, "--out", third)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((third / "references" / "author_voice.md").read_text(encoding="utf-8")
                        .endswith("## Standing requests from the author\n\n- Only this.\n"))
        noop = self.work / "build-noop" / "demo-voice"
        r = run(BUILDER / "build_skill.py", "--from-skill", self.out, "--out", noop)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual((noop / "references" / "author_voice.md").read_text(encoding="utf-8"),
                         (self.out / "references" / "author_voice.md").read_text(encoding="utf-8"))

    def test_from_skill_needs_a_built_skill(self):
        r = run(BUILDER / "build_skill.py", "--from-skill", INPUTS, "--out", self.work / "build" / "nope-voice")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("does not look like a voice skill", r.stderr + r.stdout)

    def test_rebuild_rules(self):
        foreign = self.work / "build" / "other-skill"
        foreign.mkdir(parents=True)
        (foreign / "keep.txt").write_text("not a skill", encoding="utf-8")
        r = run(BUILDER / "build_skill.py", "--name", "other-skill", "--profile", self.work / "profile.json",
                "--notes", INPUTS / "voice_notes.md", "--out", foreign, "--force")
        self.assertNotEqual(r.returncode, 0)
        self.assertTrue((foreign / "keep.txt").exists())
        notes = self.work / "unfinished.md"
        notes.write_text("### How the author writes\n<!-- FILL: habits -->\n", encoding="utf-8")
        r = run(BUILDER / "build_skill.py", "--name", "x-voice", "--profile", self.work / "profile.json",
                "--notes", notes, "--out", self.work / "build" / "x-voice")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("FILL", r.stderr + r.stdout)


class TestPluginLayout(unittest.TestCase):
    def test_engine_skill(self):
        text = (ENGINE_SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\nname: revise-in-voice\ndescription: "))
        desc = text.split("\n")[2][len("description: "):]
        self.assertLessEqual(len(desc), 1024)
        self.assertNotIn("<", desc)
        for rel in re.findall(r"ENGINE_DIR/((?:references|scripts)/[\w./-]+\.\w+)", text):
            self.assertTrue((ENGINE_SKILL / rel).exists(), rel)
        for name in re.findall(r"`(\w+\.py)`", text):
            self.assertTrue((ENGINE / name).exists(), name)
        self.assertNotIn("{{", text)
        # the engine sends a lasting preference to a named section of the builder
        for section in re.findall(r'build-voice-skill skill and follow its "([^"]+)" section', text):
            builder = (SKILL / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn(f"\n## {section}\n", builder)
        self.assertIn("Updating the skill", text)

    def test_versions_agree(self):
        manifest = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["version"], build_skill.BUILDER_VERSION)

    def test_release_zip_holds_the_whole_plugin(self):
        with TemporaryDirectory() as tmp:
            r = run(ROOT / "tools" / "make_release.py", "-o", tmp)
            self.assertEqual(r.returncode, 0, r.stderr)
            with zipfile.ZipFile(Path(tmp) / "voice-skill-builder.zip") as z:
                names = z.namelist()
        for need in ["voice-skill-builder/.claude-plugin/plugin.json",
                     "voice-skill-builder/skills/build-voice-skill/SKILL.md",
                     "voice-skill-builder/skills/revise-in-voice/SKILL.md",
                     "voice-skill-builder/skills/revise-in-voice/scripts/diff_guard.py"]:
            self.assertIn(need, names)
        self.assertFalse(any("__pycache__" in n for n in names))


if __name__ == "__main__":
    unittest.main()
