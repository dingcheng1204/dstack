"""Tests for install-codex.sh, init-project.sh, log.sh and the skill linter."""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def sh(*args: str, cwd: Path | None = None, env: dict | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(list(args), cwd=cwd, capture_output=True, text=True,
                          env={**os.environ, **(env or {})}, timeout=60)


class InstallCodex(unittest.TestCase):
    def test_links_and_uninstalls(self):
        with tempfile.TemporaryDirectory() as d:
            dest = Path(d) / "skills"
            fake_dinxnai = Path(d) / "dinxnai-skills"
            (fake_dinxnai / "skills" / "ecpay-checklist").mkdir(parents=True)
            (fake_dinxnai / "skills" / "ecpay-checklist" / "SKILL.md").write_text("---\nname: ecpay-checklist\n---\n")
            r = sh("bash", str(ROOT / "scripts" / "install-codex.sh"), "--dest", str(dest),
                   "--dinxnai", str(fake_dinxnai))
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue((dest / "ding-mode").is_symlink())
            self.assertTrue((dest / "ding-mode" / "SKILL.md").is_file())
            self.assertTrue((dest / "ecpay-checklist" / "SKILL.md").is_file())
            # rerun is idempotent
            r = sh("bash", str(ROOT / "scripts" / "install-codex.sh"), "--dest", str(dest))
            self.assertEqual(r.returncode, 0, r.stderr)
            # a real directory is never replaced
            (dest / "ding-mode").unlink()
            (dest / "ding-mode").mkdir()
            r = sh("bash", str(ROOT / "scripts" / "install-codex.sh"), "--dest", str(dest))
            self.assertIn("skip:", r.stdout)
            r = sh("bash", str(ROOT / "scripts" / "install-codex.sh"), "--dest", str(dest), "--uninstall")
            self.assertEqual(r.returncode, 0)
            self.assertFalse((dest / "how").exists())
            self.assertTrue((dest / "ding-mode").is_dir())

    def test_agents_md_is_added_once(self):
        with tempfile.TemporaryDirectory() as d:
            env = {"CODEX_HOME": str(Path(d) / "codex")}
            for _ in range(2):
                r = sh("bash", str(ROOT / "scripts" / "install-codex.sh"), "--dest", str(Path(d) / "s"),
                       "--agents-md", env=env)
                self.assertEqual(r.returncode, 0, r.stderr)
            text = (Path(d) / "codex" / "AGENTS.md").read_text()
            self.assertEqual(text.count("<!-- dstack -->"), 1)


class InitProject(unittest.TestCase):
    def test_creates_missing_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as d:
            proj = Path(d)
            (proj / "AGENTS.md").write_text("mine\n")
            (proj / ".gitignore").write_text("node_modules\n.env.local")  # no trailing newline
            r = sh("bash", str(ROOT / "scripts" / "init-project.sh"), str(proj))
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual((proj / "AGENTS.md").read_text(), "mine\n")
            self.assertTrue((proj / "CLAUDE.md").is_file())
            self.assertTrue((proj / ".github" / "workflows" / "ci.yml").is_file())
            self.assertTrue((proj / ".github" / "workflows" / "ai-issue.yml").is_file())
            self.assertTrue((proj / ".github" / "ISSUE_TEMPLATE" / "bug.yml").is_file())
            self.assertTrue((proj / ".github" / "ISSUE_TEMPLATE" / "feature.yml").is_file())
            self.assertTrue((proj / ".mcp.json").is_file())
            self.assertTrue((proj / ".claude" / "skills").is_symlink())
            gi = (proj / ".gitignore").read_text().splitlines()
            self.assertIn(".dstack/", gi)
            self.assertEqual(gi.count(".env.local"), 1)
            self.assertIn("node_modules", gi)
            self.assertIn("AGENTS.md", r.stdout)  # reported as existing
            # second run changes nothing
            before = sorted(str(p) for p in proj.rglob("*"))
            r = sh("bash", str(ROOT / "scripts" / "init-project.sh"), str(proj))
            self.assertEqual(sorted(str(p) for p in proj.rglob("*")), before)

    def test_dry_run_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            r = sh("bash", str(ROOT / "scripts" / "init-project.sh"), d, "--dry-run")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(list(Path(d).iterdir()), [])
            self.assertIn("[dry-run]", r.stdout)


class LogDecisions(unittest.TestCase):
    def test_appends_clean_rows(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / "sub" / "decisions.tsv"
            script = ROOT / "skills" / "log-decisions" / "scripts" / "log.sh"
            r = sh("bash", str(script), str(log), "build", "use upsert\tnot insert", "retries", "abc123", "kept")
            self.assertEqual(r.returncode, 0, r.stderr)
            rows = log.read_text().splitlines()
            self.assertEqual(rows[0].split("\t")[0], "time")
            self.assertEqual(len(rows[1].split("\t")), 6)
            self.assertEqual(sh("bash", str(script), str(log), "x").returncode, 64)


class SkillLint(unittest.TestCase):
    def test_repo_passes_lint(self):
        r = sh(sys.executable, str(ROOT / "scripts" / "check_skills.py"))
        self.assertEqual(r.returncode, 0, r.stdout)


if __name__ == "__main__":
    unittest.main()
