"""Tests for the dstack Claude Code hooks. Run: python3 -m unittest discover -s tests"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "hooks" / "scripts"


def run_hook(script: str, payload: dict, env: dict | None = None) -> subprocess.CompletedProcess:
    full_env = dict(os.environ)
    full_env.pop("DSTACK_GUARD_OFF", None)
    full_env.update(env or {})
    return subprocess.run(
        [sys.executable, str(SCRIPTS / script)],
        input=json.dumps(payload), capture_output=True, text=True, env=full_env, timeout=60,
    )


def bash(cmd: str) -> subprocess.CompletedProcess:
    return run_hook("guard_bash.py", {"tool_name": "Bash", "tool_input": {"command": cmd}})


def decision(p: subprocess.CompletedProcess) -> str:
    if p.returncode == 2:
        return "deny"
    if p.stdout.strip():
        return json.loads(p.stdout)["hookSpecificOutput"]["permissionDecision"]
    return "allow"


class GuardFiles(unittest.TestCase):
    def edit(self, path: str) -> subprocess.CompletedProcess:
        return run_hook("guard_files.py", {"tool_name": "Edit", "tool_input": {"file_path": path}})

    def test_blocks_env_files(self):
        for p in [".env", "/repo/.env.local", "/repo/apps/web/.env.production", ".env.development.local"]:
            with self.subTest(p=p):
                r = self.edit(p)
                self.assertEqual(r.returncode, 2)
                self.assertIn("Env files hold secrets", r.stderr)

    def test_allows_templates_and_normal_files(self):
        for p in [".env.example", "/repo/.env.sample", "src/env.ts", "/repo/environment.md", "README.md"]:
            with self.subTest(p=p):
                self.assertEqual(self.edit(p).returncode, 0)

    def test_blocks_git_internals(self):
        self.assertEqual(self.edit("/repo/.git/config").returncode, 2)

    def test_notebook_path_and_garbage_input(self):
        r = run_hook("guard_files.py", {"tool_input": {"notebook_path": "/x/.env"}})
        self.assertEqual(r.returncode, 2)
        p = subprocess.run([sys.executable, str(SCRIPTS / "guard_files.py")], input="not json",
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0)

    def test_off_switch(self):
        r = run_hook("guard_files.py", {"tool_input": {"file_path": ".env"}}, {"DSTACK_GUARD_OFF": "1"})
        self.assertEqual(r.returncode, 0)


class GuardBash(unittest.TestCase):
    def test_denies(self):
        for cmd in [
            "git push --force",
            "git push -f origin feat/x",
            "git push -uf origin feat/x",
            "rm -rf /",
            "rm -rf ~",
            "sudo rm -fr $HOME",
            "supabase db reset --linked",
            "npx supabase db reset --db-url postgres://x",
            "npm test && git push --force origin main",
        ]:
            with self.subTest(cmd=cmd):
                self.assertEqual(decision(bash(cmd)), "deny")

    def test_asks(self):
        for cmd in [
            "vercel --prod",
            "npx vercel deploy --prod",
            "vercel promote https://x.vercel.app",
            "vercel env add SECRET production",
            "supabase db push",
            "supabase functions deploy notify",
            "git push origin main",
            "gh pr merge 12 --squash",
        ]:
            with self.subTest(cmd=cmd):
                self.assertEqual(decision(bash(cmd)), "ask")

    def test_allows(self):
        for cmd in [
            "git push --force-with-lease origin feat/x",
            "git push -u origin feat/x",
            "git push --follow-tags origin feat/x",
            "rm -rf node_modules dist",
            "supabase db reset",
            "supabase migration new add_alerts",
            "vercel env ls",
            "vercel",
            "npm run check",
            "gh pr create --fill",
            "echo 'git push --force is blocked'",
        ]:
            with self.subTest(cmd=cmd):
                self.assertEqual(decision(bash(cmd)), "allow")


class PostEdit(unittest.TestCase):
    def test_ignores_missing_or_unknown_files(self):
        r = run_hook("post_edit_check.py", {"tool_input": {"file_path": "/nope/x.ts"}})
        self.assertEqual(r.returncode, 0)
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "notes.md"
            f.write_text("hi")
            r = run_hook("post_edit_check.py", {"tool_input": {"file_path": str(f)}})
            self.assertEqual(r.returncode, 0)

    def test_reports_eslint_errors_via_project_binary(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "package.json").write_text("{}")
            bin_dir = root / "node_modules" / ".bin"
            bin_dir.mkdir(parents=True)
            fake = bin_dir / "eslint"
            fake.write_text("#!/bin/sh\necho \"$2: 1:1 error no-unused-vars\"\nexit 1\n")
            fake.chmod(0o755)
            src = root / "src" / "a.ts"
            src.parent.mkdir()
            src.write_text("const x = 1\n")
            r = run_hook("post_edit_check.py", {"tool_input": {"file_path": str(src)}})
            self.assertEqual(r.returncode, 2)
            self.assertIn("no-unused-vars", r.stderr)
            fake.write_text("#!/bin/sh\nexit 2\n")  # config error -> ignored
            r = run_hook("post_edit_check.py", {"tool_input": {"file_path": str(src)}})
            self.assertEqual(r.returncode, 0)


if __name__ == "__main__":
    unittest.main()
