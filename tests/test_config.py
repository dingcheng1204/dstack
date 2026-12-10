"""Tests for skills/doctor/scripts/dstack_config.py (.dstack.yml reader)."""
from __future__ import annotations

import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "skills" / "doctor" / "scripts" / "dstack_config.py"
spec = importlib.util.spec_from_file_location("dstack_config", SCRIPT)
cfgmod = importlib.util.module_from_spec(spec)
sys.modules["dstack_config"] = cfgmod
spec.loader.exec_module(cfgmod)

SAMPLE = """\
# dstack settings
node_version_file: .nvmrc
ui_paths: apps/web   # visible code
serve: "npm run build && npm run preview -- --port 4173"
url: 'http://localhost:4173/?quality=test'
slow_motion: "&timescale=0.1"
hints: |
  Reports carry a Game state table.

  Pick a class with 1-4.
author_model:
"""


class Parse(unittest.TestCase):
    def test_sample(self):
        values, unknown = cfgmod.parse(SAMPLE)
        self.assertEqual(unknown, [])
        self.assertEqual(values["ui_paths"], "apps/web")
        self.assertEqual(values["serve"], "npm run build && npm run preview -- --port 4173")
        self.assertEqual(values["url"], "http://localhost:4173/?quality=test")
        self.assertEqual(values["slow_motion"], "&timescale=0.1")
        self.assertEqual(values["hints"], "Reports carry a Game state table.\n\nPick a class with 1-4.")
        self.assertEqual(values["author_model"], "")

    def test_folded_block_and_unknown_keys(self):
        values, unknown = cfgmod.parse("hints: >\n  one\n  two\nmystery: x\n")
        self.assertEqual(values["hints"], "one two")
        self.assertEqual(unknown, ["mystery"])

    def test_rejects_what_it_does_not_support(self):
        for bad in ["  indented: x\n", "no colon here\n", "ui_paths: [a, b]\n", "a: 1\na: 2\n",
                    "url: 'unclosed\n", 'url: "x" trailing\n', "Key: x\n"]:
            with self.assertRaises(cfgmod.ConfigError, msg=bad):
                cfgmod.parse(bad)


class Resolve(unittest.TestCase):
    def test_defaults_then_file_then_inputs(self):
        cfg = cfgmod.resolve({}, {})
        self.assertEqual(cfg["node_version"], "22")
        self.assertEqual(cfg["e2e_command"], "npm run test:e2e")
        values, _ = cfgmod.parse(SAMPLE)
        cfg = cfgmod.resolve(values, {"ui_paths": "src", "author_model": "  "})
        self.assertEqual(cfg["ui_paths"], "src")  # a non-empty input wins
        self.assertEqual(cfg["author_model"], "")  # blank input keeps the file's (empty) value
        self.assertEqual(cfg["node_version"], "")  # node_version_file set -> version cleared
        self.assertEqual(cfg["node_version_file"], ".nvmrc")

    def test_install_command_defaults_to_npm_ci(self):
        self.assertEqual(cfgmod.resolve({}, {})["install_command"], "npm ci")
        values, unknown = cfgmod.parse("install_command: pnpm install --frozen-lockfile\n")
        self.assertEqual(unknown, [])
        self.assertEqual(cfgmod.resolve(values, {})["install_command"], "pnpm install --frozen-lockfile")

    def test_hints_text_includes_walk_and_slow_motion(self):
        values, _ = cfgmod.parse(SAMPLE)
        text = cfgmod.hints_text(cfgmod.resolve(values, {}))
        self.assertIn("start `npm run build && npm run preview -- --port 4173` in the background", text)
        self.assertIn("open http://localhost:4173/?quality=test", text)
        self.assertIn("`&timescale=0.1`", text)
        self.assertIn("Pick a class with 1-4.", text)
        self.assertEqual(cfgmod.hints_text(cfgmod.resolve({}, {})), "(none)")


class Cli(unittest.TestCase):
    def run_cli(self, text: str | None, *args: str):
        d = Path(tempfile.mkdtemp())
        conf = d / ".dstack.yml"
        if text is not None:
            conf.write_text(text, encoding="utf-8")
        out, hints = d / "out", d / "hints.md"
        p = subprocess.run([sys.executable, str(SCRIPT), "--config", str(conf), "--github-output", str(out),
                            "--hints-file", str(hints), *args], capture_output=True, text=True)
        return p, (out.read_text() if out.exists() else ""), (hints.read_text() if hints.exists() else "")

    def test_writes_outputs_and_hints(self):
        p, out, hints = self.run_cli(SAMPLE, "--set", "ui_paths=", "--set", "author_model=claude-opus-5-5")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("ui_paths=apps/web\n", out)
        self.assertIn("author_model=claude-opus-5-5\n", out)
        self.assertIn("node_version_file=.nvmrc\n", out)
        self.assertNotIn("hints=", out)
        self.assertIn("Pick a class", hints)

    def test_missing_file_means_defaults_and_bad_file_fails(self):
        p, out, hints = self.run_cli(None)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("e2e_command=npm run test:e2e\n", out)
        self.assertEqual(hints.strip(), "(none)")
        p, _, _ = self.run_cli("ui_paths: [a]\n")
        self.assertEqual(p.returncode, 2)
        self.assertIn("::error", p.stderr)

    def test_unknown_key_warns_but_passes(self):
        p, _, _ = self.run_cli("mystery: 1\n")
        self.assertEqual(p.returncode, 0)
        self.assertIn("::warning", p.stderr)



class Tracker(unittest.TestCase):
    def test_default_is_github(self):
        cfg, _ = cfgmod.load(Path("/nonexistent/.dstack.yml"))
        self.assertEqual((cfg["tracker"], cfg["jira_base_url"], cfg["jira_project"]), ("github", "", ""))

    def test_jira_settings(self):
        values, unknown = cfgmod.parse("tracker: jira\njira_base_url: https://acme.atlassian.net\njira_project: PROJ\n")
        self.assertEqual(unknown, [])
        cfg = cfgmod.resolve(values, {})
        cfgmod.validate(cfg)
        self.assertEqual(cfg["jira_project"], "PROJ")

    def test_bad_values(self):
        for text in ("tracker: linear\n", "tracker: jira\n", "tracker: jira\njira_base_url: http://acme.atlassian.net\n",
                     "jira_project: proj\n", "jira_base_url: https://acme.atlassian.net/$(id)\n"):
            with self.subTest(text=text), self.assertRaises(cfgmod.ConfigError):
                cfgmod.validate(cfgmod.resolve(cfgmod.parse(text)[0], {}))

    def test_cli_fails_on_bad_tracker(self):
        with tempfile.TemporaryDirectory() as d:
            conf = Path(d) / ".dstack.yml"
            conf.write_text("tracker: jira\n")
            r = subprocess.run([sys.executable, str(SCRIPT), "--config", str(conf)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 2)
            self.assertIn("jira_base_url", r.stderr)

if __name__ == "__main__":
    unittest.main()
