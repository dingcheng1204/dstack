"""Tests for skills/doctor/scripts/doctor.py with a fake `gh`."""
from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("doctor", ROOT / "skills" / "doctor" / "scripts" / "doctor.py")
doctor = importlib.util.module_from_spec(spec)
sys.modules["doctor"] = doctor  # dataclasses look the module up
spec.loader.exec_module(doctor)

TEMPLATE = (ROOT / "skills" / "init-project" / "assets" / "ai-issue.yml").read_text(encoding="utf-8")
CONFIG = (ROOT / "skills" / "init-project" / "assets" / "dstack.yml").read_text(encoding="utf-8")


def fake(**over):
    """A gh that answers like a fully set-up repo, unless overridden by command prefix."""
    answers = {
        "git -C": "https://github.com/me/app.git",
        "gh api repos/me/app": {"full_name": "me/app", "default_branch": "main"},
        "gh api repos/me/app/contents": {"path": ".github/workflows/ai-issue.yml"},
        "gh api repos/dingcheng1204/dstack/tags": ["v0.1.0", "v0.2.0", "v0.3.0", "v0.3.1", "v0.3.2", "v0.3.3", "v0.4.0", "v0.4.1", "v0.4.2", "v0.5.0"],
        "gh api repos/dingcheng1204/dstack": {"private": True},
        "gh api repos/me/app/labels": ["ai-fix", "bug"],
        "gh api repos/me/app/actions/secrets": ["CLAUDE_CODE_OAUTH_TOKEN", "DSTACK_READ_TOKEN"],
        "gh api repos/me/app/actions/workflows": [{"databaseId": 9, "status": "completed", "conclusion": "success"}],
    }
    answers.update(over)

    def sh(cmd):
        line = " ".join(cmd)
        # longest matching prefix wins (tags before the bare repo)
        for key in sorted(answers, key=len, reverse=True):
            if line.startswith(key):
                v = answers[key]
                if v is None:
                    return 1, "HTTP 404"
                return 0, v if isinstance(v, str) else json.dumps(v)
        return 1, f"unexpected command: {line}"

    return sh


class Doctor(unittest.TestCase):
    def project(self, workflow: str | None = TEMPLATE, config: str | None = CONFIG) -> Path:
        d = Path(tempfile.mkdtemp())
        if config is not None:
            (d / ".dstack.yml").write_text(config, encoding="utf-8")
        if workflow is not None:
            (d / ".github" / "workflows").mkdir(parents=True)
            (d / ".github" / "workflows" / "ai-issue.yml").write_text(workflow, encoding="utf-8")
        return d

    def test_fully_set_up_repo_passes(self):
        r = doctor.check(self.project(), fake())
        self.assertEqual(r.failed, 0, "\n".join(r.lines))
        self.assertEqual(r.warned, 0, "\n".join(r.lines))
        self.assertTrue(any("reusable workflow v0.5.0" in l for l in r.lines))

    def test_missing_pieces_each_get_a_fix(self):
        r = doctor.check(self.project(None), fake(**{
            "gh api repos/me/app/contents": None,
            "gh api repos/me/app/labels": ["bug"],
            "gh api repos/me/app/actions/secrets": [],
            "gh api repos/me/app/actions/workflows": [{"databaseId": 7, "status": "completed", "conclusion": "failure"}],
        }))
        text = "\n".join(r.lines)
        for needle in ["ai-issue.yml is missing", "not on main", "label ai-fix is missing",
                       "no CLAUDE_CODE_OAUTH_TOKEN", "DSTACK_READ_TOKEN is not set", "gh run view 7 --log-failed"]:
            self.assertIn(needle, text)
        self.assertEqual(r.failed, 6)

    def test_old_copied_workflow_gets_upgrade_warnings(self):
        old = """jobs:
  claude:
    steps:
      - uses: actions/checkout@v4
        with:
          repository: dingcheng1204/dstack
          ref: main
          path: .dstack-plugin
"""
        r = doctor.check(self.project(old), fake())
        self.assertEqual(r.failed, 0, "\n".join(r.lines))
        text = "\n".join(r.lines)
        for needle in ["follows dstack@main", "full copy of dstack's", "cannot open PRs", "no independent verify job",
                       "has no browser", "has no `token:`"]:
            self.assertIn(needle, text)

    def test_reusable_caller_needs_inherited_secrets_and_a_current_tag(self):
        r = doctor.check(self.project(TEMPLATE.replace("secrets: inherit", "")), fake())
        self.assertIn("gets no secrets", "\n".join(r.lines))
        r = doctor.check(self.project(TEMPLATE.replace("github.event.label.name == 'ai-fix'", "true")), fake())
        self.assertIn("no job-level `if:`", "\n".join(r.lines))
        newer = fake(**{"gh api repos/dingcheng1204/dstack/tags": ["v0.5.0", "v0.10.0"]})
        r = doctor.check(self.project(), newer)
        self.assertEqual(r.failed, 0, "\n".join(r.lines))
        self.assertIn("dstack v0.10.0 is out", "\n".join(r.lines))

    def test_public_dstack_does_not_need_the_read_token_and_unlistable_secrets_warn(self):
        r = doctor.check(self.project(), fake(**{
            "gh api repos/dingcheng1204/dstack": {"private": False},
            "gh api repos/me/app/actions/secrets": ["CLAUDE_CODE_OAUTH_TOKEN"],
        }))
        self.assertEqual(r.failed, 0, "\n".join(r.lines))
        r = doctor.check(self.project(), fake(**{"gh api repos/me/app/actions/secrets": None}))
        self.assertIn("cannot list repo secrets", "\n".join(r.lines))
        self.assertEqual(r.failed, 0)

    def test_no_runs_yet_is_a_warning_and_skipped_runs_are_ignored(self):
        r = doctor.check(self.project(), fake(**{"gh api repos/me/app/actions/workflows": [
            {"databaseId": 1, "status": "completed", "conclusion": "skipped"}]}))
        self.assertEqual(r.failed, 0)
        self.assertIn("no AI run yet", "\n".join(r.lines))

    def test_dstack_yml_missing_broken_or_unknown_keys(self):
        r = doctor.check(self.project(config=None), fake())
        self.assertEqual(r.failed, 0)
        self.assertIn(".dstack.yml is missing", "\n".join(r.lines))
        r = doctor.check(self.project(config="ui_paths: [a]\n"), fake())
        self.assertEqual(r.failed, 1)
        self.assertIn("can't be read", "\n".join(r.lines))
        r = doctor.check(self.project(config="serve: npm start\nmystery: 1\n"), fake())
        self.assertEqual(r.failed, 0)
        self.assertIn("unknown key `mystery`", "\n".join(r.lines))
        self.assertNotIn("says nothing about serving", "\n".join(r.lines))

    def test_no_gh_access_stops_early(self):
        r = doctor.check(self.project(), fake(**{"gh api repos/me/app": None}))
        self.assertEqual(r.failed, 1)
        self.assertIn("gh auth login", r.lines[0])

    def test_never_prints_secret_values(self):
        source = (ROOT / "skills" / "doctor" / "scripts" / "doctor.py").read_text(encoding="utf-8")
        self.assertNotIn("secrets.get", source)
        self.assertIn("[.secrets[].name]", source)


if __name__ == "__main__":
    unittest.main()
