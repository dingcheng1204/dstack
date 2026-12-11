"""Tests for skills/doctor/scripts/doctor.py with a fake `gh`."""
from __future__ import annotations

import re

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
        "gh api repos/dingcheng1204/dstack/tags": ["v0.1.0", "v0.2.0", "v0.3.0", "v0.3.1", "v0.3.2", "v0.3.3", "v0.4.0", "v0.4.1", "v0.4.2", "v0.5.0", "v0.6.0", "v0.7.0", "v0.7.1", "v0.7.2", "v0.8.0"],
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
        self.assertTrue(any("reusable workflow v0.8.0" in l for l in r.lines))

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
        newer = fake(**{"gh api repos/dingcheng1204/dstack/tags": ["v0.8.0", "v0.10.0"]})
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

    def add(self, d: Path, name: str, text: str) -> None:
        p = d / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def test_browser_tests_in_ci_and_on_deploy_warns(self):
        d = self.project()
        self.add(d, ".github/workflows/ci.yml", "on:\n  pull_request:\njobs:\n  e2e:\n    steps:\n      - run: npm run test:e2e\n")
        self.add(d, ".github/workflows/deployed-e2e.yml",
                 "on:\n  deployment_status:\njobs:\n  e2e:\n    steps:\n      - run: npx playwright test\n")
        r = doctor.check(d, fake())
        self.assertEqual(r.failed, 0)
        self.assertIn("spending Actions minutes twice", "\n".join(r.lines))

    def test_deploy_only_layout_is_ok_and_vercel_without_it_warns(self):
        d = self.project()
        self.add(d, ".github/workflows/ci.yml", "on:\n  pull_request:\njobs:\n  check:\n    steps:\n      - run: npm run check\n")
        self.add(d, "vercel.json", "{}")
        r = doctor.check(d, fake())
        self.assertIn("no workflow runs browser tests on the deployment", "\n".join(r.lines))
        deployed = "on:\n  repository_dispatch:\njobs:\n  e2e:\n    steps:\n      - run: npm run test:e2e\n"
        self.add(d, ".github/workflows/deployed-e2e.yml", deployed)
        r = doctor.check(d, fake())
        self.assertEqual(r.warned, 1, "\n".join(r.lines))
        self.assertIn("the verify job runs them again on AI PRs", "\n".join(r.lines))

    def test_e2e_workflow_runs_tests_once(self):
        deployed = "on:\n  repository_dispatch:\njobs:\n  e2e:\n    steps:\n      - run: npm run test:e2e\n"
        report = "  report:\n    uses: dingcheng1204/dstack/.github/workflows/ai-test-report.yml@v0.8.0\n"
        d = self.project(config="serve: npm start\ne2e_workflow: deployed-e2e.yml\n")
        self.add(d, "vercel.json", "{}")
        r = doctor.check(d, fake())
        self.assertIn("does not exist", "\n".join(r.lines))
        self.add(d, ".github/workflows/deployed-e2e.yml", deployed)
        r = doctor.check(d, fake())
        self.assertIn("does not call dstack's ai-test-report.yml", "\n".join(r.lines))
        self.add(d, ".github/workflows/deployed-e2e.yml", deployed + report)
        r = doctor.check(d, fake())
        self.assertEqual((r.failed, r.warned), (0, 0), "\n".join(r.lines))
        self.assertIn("run once for AI PRs, in deployed-e2e.yml", "\n".join(r.lines))

    def test_app_kind_needs_a_way_to_run(self):
        r = doctor.check(self.project(config="app_kind: cli\n"), fake())
        self.assertIn("run_command is empty", "\n".join(r.lines))
        r = doctor.check(self.project(config="app_kind: service\nserve: npm start\n"), fake())
        self.assertIn("serve or url is empty", "\n".join(r.lines))
        r = doctor.check(self.project(config="app_kind: cli\nrun_command: node dist/cli.js\n"), fake())
        self.assertNotIn("run_command is empty", "\n".join(r.lines))

    def test_self_hosted_runner_fails_on_public_repo_only(self):
        caller = TEMPLATE.replace("    secrets: inherit\n", "    secrets: inherit\n    with:\n      runs-on: self-hosted\n")
        self.assertIn("runs-on: self-hosted", caller)
        private = fake(**{"gh api repos/me/app": {"full_name": "me/app", "default_branch": "main", "private": True}})
        r = doctor.check(self.project(caller), private)
        self.assertEqual(r.failed, 0, "\n".join(r.lines))
        self.assertIn("no Actions minutes", "\n".join(r.lines))
        public = fake(**{"gh api repos/me/app": {"full_name": "me/app", "default_branch": "main", "private": False}})
        r = doctor.check(self.project(caller), public)
        self.assertEqual(r.failed, 1)

    JIRA_CONF = "serve: npm start\ntracker: jira\njira_base_url: https://acme.atlassian.net\njira_project: PROJ\n"

    def test_jira_fully_set_up(self):
        secrets = fake(**{"gh api repos/me/app/actions/secrets": ["CLAUDE_CODE_OAUTH_TOKEN", "DSTACK_READ_TOKEN", "JIRA_EMAIL", "JIRA_API_TOKEN"]})
        r = doctor.check(self.project(config=self.JIRA_CONF), secrets, ping=lambda url: f"{url} answers")
        self.assertEqual((r.failed, r.warned), (0, 0), "\n".join(r.lines))
        text = "\n".join(r.lines)
        self.assertIn("listens for Jira tickets", text)
        self.assertIn("Jira secrets are set (JIRA_API_TOKEN, JIRA_EMAIL)", text)

    def test_jira_missing_pieces(self):
        def down(url):
            raise doctor.tracker.TrackerError("acme.atlassian.net: Name or service not known")
        old_caller = TEMPLATE.replace("jira-ticket", "other")
        r = doctor.check(self.project(old_caller, self.JIRA_CONF.replace("jira_project: PROJ\n", "")), fake(), ping=down)
        text = "\n".join(r.lines)
        for needle in ["does not listen for `repository_dispatch", "Jira secret missing: JIRA_API_TOKEN, JIRA_EMAIL",
                       "jira_project is empty", "Jira did not answer"]:
            self.assertIn(needle, text)
        self.assertEqual(r.failed, 2, text)
        r = doctor.check(self.project(re.sub(r"@v[0-9.]+", "@v0.6.0", TEMPLATE), self.JIRA_CONF), fake(), ping=lambda u: "ok")
        self.assertIn("need dstack v0.7.0+", "\n".join(r.lines))

    def test_jira_bad_config_fails(self):
        r = doctor.check(self.project(config="serve: x\ntracker: jira\n"), fake(), ping=lambda u: "ok")
        self.assertEqual(r.failed, 1, "\n".join(r.lines))
        self.assertIn("needs jira_base_url", "\n".join(r.lines))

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
