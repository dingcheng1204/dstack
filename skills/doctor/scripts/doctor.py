#!/usr/bin/env python3
"""dstack doctor: check that a project is set up for dstack's issue -> AI PR flow.

Run from the project's root. Uses `git` and an authenticated `gh` (REST API only); standard library only.
Secrets are checked by NAME ONLY (the secrets list API returns no values); values are never read or printed.

Exit code: 0 when nothing is missing (warnings allowed), 1 when something must be fixed.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dstack_config  # noqa: E402  (same folder; stdlib only)
import tracker  # noqa: E402

DSTACK_REPO = "dingcheng1204/dstack"
WORKFLOW = Path(".github/workflows/ai-issue.yml")

Runner = Callable[[list[str]], "tuple[int, str]"]


def run(cmd: list[str]) -> tuple[int, str]:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as e:
        return 127, str(e)
    return p.returncode, (p.stdout if p.returncode == 0 else p.stderr).strip()


@dataclass
class Report:
    lines: list[str] = field(default_factory=list)
    failed: int = 0
    warned: int = 0

    def ok(self, msg: str) -> None:
        self.lines.append(f"OK    {msg}")

    def fail(self, msg: str, fix: str) -> None:
        self.failed += 1
        self.lines.append(f"FIX   {msg}\n      -> {fix}")

    def warn(self, msg: str, fix: str) -> None:
        self.warned += 1
        self.lines.append(f"WARN  {msg}\n      -> {fix}")


def _json(rc_out: tuple[int, str]):
    rc, out = rc_out
    if rc != 0:
        return None
    try:
        return json.loads(out)
    except json.JSONDecodeError:
        return None


def version_key(tag: str) -> tuple[int, ...]:
    return tuple(int(x) for x in re.findall(r"\d+", tag)) or (0,)


E2E_RE = re.compile(r"playwright test|test:e2e|cypress run|npm run e2e")


def workflow_texts(root: Path) -> dict[str, str]:
    d = root / ".github" / "workflows"
    if not d.is_dir():
        return {}
    return {f.name: f.read_text(encoding="utf-8", errors="replace")
            for f in sorted(d.iterdir()) if f.suffix in (".yml", ".yaml")}


def check_test_layout(root: Path, r: "Report") -> None:
    """Where the browser tests run. Advice only: never fails, never edits files."""
    texts = workflow_texts(root)
    on_deploy = [n for n, t in texts.items()
                 if re.search(r"^\s*(deployment_status|repository_dispatch):", t, re.M) and E2E_RE.search(t)]
    on_ci = [n for n, t in texts.items()
             if n not in on_deploy and n != WORKFLOW.name
             and re.search(r"^\s*(pull_request|push):", t, re.M) and E2E_RE.search(t)]
    vercel = (root / "vercel.json").is_file() or (root / ".vercel").is_dir()
    template = "dstack's skills/init-project/assets/deployed-e2e.yml"
    if on_ci and on_deploy:
        r.warn(f"browser tests run in CI ({', '.join(on_ci)}) and again on the deployed site ({', '.join(on_deploy)}): "
               "the same tests on the same code, spending Actions minutes twice",
               "keep CI to fast checks and run the full suite on the preview, a smoke test on production "
               "(see dstack docs/testing-layout.md)")
    elif on_deploy:
        r.ok(f"browser tests run on the deployed site ({', '.join(on_deploy)}), not in CI")
    elif vercel and on_ci:
        r.warn(f"browser tests run in CI ({', '.join(on_ci)}) but never on the Vercel deployment",
               f"consider {template}: full suite on the preview instead of CI, smoke test on production")
    elif vercel:
        r.warn("the app deploys to Vercel but no workflow runs browser tests on the deployment",
               f"copy {template} into .github/workflows/ once the project has Playwright tests")


def check_ai_e2e(root: Path, cfg: dict[str, str], r: "Report") -> None:
    """Do AI PRs run the end-to-end tests once? And can the verifier exercise this kind of app?"""
    texts = workflow_texts(root)
    wf = cfg.get("e2e_workflow", "")
    if wf:
        if wf not in texts:
            r.fail(f"e2e_workflow is {wf}, but .github/workflows/{wf} does not exist, so the verify job runs the "
                   "end-to-end tests itself", f"add {wf} (templates: deployed-e2e.yml, app-e2e.yml) or remove e2e_workflow")
        elif "ai-test-report.yml" not in texts[wf]:
            r.warn(f"{wf} runs the end-to-end tests for AI PRs but does not call dstack's ai-test-report.yml, "
                   "so a failure there never flags the AI PR or its ticket",
                   f"add the `report` job from dstack's deployed-e2e.yml / app-e2e.yml template to {wf}")
        else:
            r.ok(f"end-to-end tests run once for AI PRs, in {wf}, and failures flag the PR (ai-test-report)")
    else:
        elsewhere = [n for n, t in texts.items() if n != WORKFLOW.name and "ai-test-report.yml" in t]
        on_deploy = [n for n, t in texts.items()
                     if re.search(r"^\s*(deployment_status|repository_dispatch):", t, re.M) and E2E_RE.search(t)]
        twice = elsewhere or on_deploy
        if twice and cfg.get("verify_e2e", "auto") != "never":
            r.warn(f"{', '.join(twice)} already runs the end-to-end tests, and the verify job runs them again on AI PRs",
                   f"set `e2e_workflow: {twice[0]}` in .dstack.yml (and give it the report job) so they run once")
    kind = cfg.get("app_kind", "web")
    if kind in ("cli", "desktop") and not cfg.get("run_command"):
        r.warn(f"app_kind is {kind} but run_command is empty, so the agents can't run the app to check a change",
               "set run_command in .dstack.yml, such as `node dist/cli.js` or `dotnet run --project src/App`")
    if kind == "service" and not (cfg.get("serve") and cfg.get("url")):
        r.warn("app_kind is service but serve or url is empty, so the agents can't start and call it",
               "set serve (how to start it) and url (its base URL) in .dstack.yml")


def check_runner(text: str, private: bool, r: "Report") -> None:
    m = re.search(r"^\s*runs-on:\s*(.+)$", text, re.M)
    if not m:
        return
    value = m.group(1).strip().strip("'\"")
    if "self-hosted" not in value:
        r.ok(f"AI runs use the runner {value}")
    elif private:
        r.ok(f"AI runs use a self-hosted runner ({value}): no Actions minutes")
    else:
        r.fail("a public repo runs AI jobs on a self-hosted runner, so code from anyone's PR could run on your machine",
               "use GitHub-hosted runners (free on public repos): remove `runs-on:` from the caller's `with:`")


def jira_ping(base_url: str) -> str:
    """Anonymous serverInfo, plus /myself when JIRA_* are set in this shell. Values are never printed."""
    return tracker.Jira(base_url).ping()


def check(root: Path, sh: Runner = run, ping: Callable[[str], str] = jira_ping) -> Report:
    r = Report()
    cfg: dict[str, str] = dict(dstack_config.DEFAULTS)
    caller = ""

    # REST only (`gh api`): works where GraphQL is blocked, and needs no extra gh scopes.
    rc, remote = sh(["git", "-C", str(root), "remote", "get-url", "origin"])
    m = re.search(r"github\.com[:/]([^/\s]+/[^/\s]+?)(?:\.git)?/?$", remote) if rc == 0 else None
    repo_info = _json(sh(["gh", "api", f"repos/{m.group(1)}"])) if m else None
    if not repo_info:
        r.fail("gh cannot see this repo", "run `gh auth login`, and run doctor from the project's root")
        return r
    repo = repo_info["full_name"]
    default = repo_info.get("default_branch") or "main"
    r.ok(f"repo {repo} (default branch {default})")

    # 1. Workflow file, and the dstack version it pins.
    wf = root / WORKFLOW
    ref = None
    if not wf.is_file():
        r.fail(f"{WORKFLOW} is missing", "run /dx:init-project (it only adds missing files)")
    else:
        text = wf.read_text(encoding="utf-8")
        caller = text
        reusable = re.search(r"uses:\s*" + re.escape(DSTACK_REPO) + r"/\.github/workflows/ai-issue\.yml@([^\s#]+)", text)
        copied = re.search(r"repository:\s*" + re.escape(DSTACK_REPO) + r"\s*\n\s*ref:\s*([^\s#]+)", text)
        ref = (reusable or copied).group(1) if (reusable or copied) else None
        if ref is None:
            r.fail(f"{WORKFLOW} does not use dstack", "recopy init-project's ai-issue.yml (it calls dstack's reusable workflow)")
        elif ref == "main":
            r.warn(f"{WORKFLOW} follows dstack@main, so dstack changes reach this repo unannounced",
                   "pin it to a dstack release tag (list them with `gh api repos/dingcheng1204/dstack/tags`)")
        else:
            how = "calls dstack's reusable workflow" if reusable else "pins dstack"
            r.ok(f"{WORKFLOW} {how} {ref}")
        if copied and not reusable:
            # A full copy of the workflow (before 0.4.0): every dstack change means editing it by hand.
            r.warn("the workflow is a full copy of dstack's (template older than 0.4.0)",
                   "replace it with init-project's ~15-line ai-issue.yml that calls dstack's reusable workflow; "
                   "move project-specific hints to its `project-hints` input or AGENTS.md")
            if "Bash(gh pr create" not in text:
                r.warn("the workflow cannot open PRs (template older than 0.2.0)", "switch to the reusable workflow")
            if "verify-pr.md" not in text:
                r.warn("no independent verify job after the AI's PR (template older than 0.3.2)", "switch to the reusable workflow")
            if "mcp__playwright" not in text:
                r.warn("the AI has no browser in its runs (template older than 0.3.0)", "switch to the reusable workflow")
            if "DSTACK_READ_TOKEN" not in text:
                r.warn("the dstack checkout has no `token:`; it fails while dstack is private", "switch to the reusable workflow")
        if reusable and "github.event.label.name == 'ai-fix'" not in text:
            r.warn("the caller has no job-level `if:` (template older than 0.4.1); sibling label events can cancel the ai-fix run",
                   "recopy init-project's ai-issue.yml: the `if:` and `concurrency:` move onto the job")
        if reusable and "secrets: inherit" not in text:
            r.fail("the reusable workflow gets no secrets", "add `secrets: inherit` to the job that calls it")
        if reusable:
            check_runner(text, bool(repo_info.get("private")), r)

    # 1b. .dstack.yml (project settings the reusable workflow reads).
    conf = root / ".dstack.yml"
    if not conf.is_file():
        r.warn(".dstack.yml is missing, so the workflow uses defaults (Node 22, generic UI paths, no serve hints)",
               "run /dx:init-project to add the template, then fill in node_version_file, ui_paths, serve and url")
    else:
        try:
            values, unknown = dstack_config.parse(conf.read_text(encoding="utf-8"))
        except dstack_config.ConfigError as e:
            r.fail(f".dstack.yml can't be read: {e}", "fix that line; the format is flat `key: value` plus `hints: |`")
        else:
            cfg = dstack_config.resolve(values, {})
            try:
                dstack_config.validate(cfg)
            except dstack_config.ConfigError as e:
                r.fail(f".dstack.yml: {e}", "see the tracker lines in init-project's dstack.yml and docs/jira.md")
                cfg = dict(dstack_config.DEFAULTS)
            r.ok(".dstack.yml reads fine" + (f" ({len(values)} keys)" if values else ""))
            for k in unknown:
                r.warn(f".dstack.yml has an unknown key `{k}`", "known keys: " + ", ".join(dstack_config.DEFAULTS))
            if not (values.get("serve") or values.get("url")):
                r.warn(".dstack.yml says nothing about serving the app, so the verifier has to guess how to walk it",
                       "set serve and url (and slow_motion if the app has one)")

    # 1c. Jira as the tracker: the caller must listen for Jira's dispatch, and the site must answer.
    if cfg["tracker"] == "jira":
        if "repository_dispatch" not in caller or "jira-ticket" not in caller:
            r.fail(f"tracker is jira but {WORKFLOW} does not listen for `repository_dispatch: types: [jira-ticket]`",
                   "recopy init-project's ai-issue.yml (dstack v0.7.0+)")
        elif ref and ref != "main" and version_key(ref) < version_key("v0.7.0"):
            r.fail(f"tracker is jira but the caller pins {ref}; Jira tickets need dstack v0.7.0+", f"set `@v0.7.0` or newer in {WORKFLOW}")
        else:
            r.ok("caller listens for Jira tickets (repository_dispatch jira-ticket)")
        if not cfg["jira_project"]:
            r.warn("jira_project is empty, so a ticket from any project on the site can start a run",
                   "set jira_project: <KEY> in .dstack.yml")
        try:
            r.ok("Jira: " + ping(cfg["jira_base_url"]))
        except tracker.TrackerError as e:
            r.warn(f"Jira did not answer: {e}", "check jira_base_url; with JIRA_EMAIL/JIRA_API_TOKEN in your shell doctor also tests the token")

    # 1d. Where the browser tests run (advice).
    check_test_layout(root, r)
    check_ai_e2e(root, cfg, r)

    # 2. Label and comment events run the workflow from the default branch only.
    if _json(sh(["gh", "api", f"repos/{repo}/contents/{WORKFLOW.as_posix()}?ref={default}"])) is None:
        r.fail(f"{WORKFLOW} is not on {default}; adding ai-fix does nothing until it is",
               f"merge the PR that adds it into {default}")
    else:
        r.ok(f"workflow is on {default}")

    # 3. dstack: latest release, and whether it is private.
    dstack = _json(sh(["gh", "api", f"repos/{DSTACK_REPO}"]))
    tags = _json(sh(["gh", "api", f"repos/{DSTACK_REPO}/tags", "--jq", "[.[].name]"])) or []
    if tags:
        latest = max(tags, key=version_key)
        if ref and ref != "main" and version_key(ref) < version_key(latest):
            r.warn(f"dstack {latest} is out (this repo pins {ref})", f"set `ref: {latest}` in {WORKFLOW} after reading dstack's CHANGELOG")
    dstack_private = bool(dstack and dstack.get("private"))

    # 4. Labels.
    names = set(_json(sh(["gh", "api", f"repos/{repo}/labels?per_page=100", "--jq", "[.[].name]"])) or [])
    if "ai-fix" in names:
        r.ok("label ai-fix exists")
    else:
        r.fail("label ai-fix is missing", 'gh label create ai-fix --color 7057ff --description "Let the AI try this"')

    # 5. Secrets, by name only.
    secrets = _json(sh(["gh", "api", f"repos/{repo}/actions/secrets", "--jq", "[.secrets[].name]"]))
    if secrets is None:
        r.warn("cannot list repo secrets (needs admin on the repo)",
               f"check https://github.com/{repo}/settings/secrets/actions by hand")
    else:
        snames = set(secrets)
        if snames & {"CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY"}:
            r.ok("Claude secret is set (" + ", ".join(sorted(snames & {"CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY"})) + ")")
        else:
            r.fail("no CLAUDE_CODE_OAUTH_TOKEN (or ANTHROPIC_API_KEY) secret",
                   f"run `claude setup-token`, then `gh secret set CLAUDE_CODE_OAUTH_TOKEN -R {repo}` and paste it")
        if dstack_private and "DSTACK_READ_TOKEN" not in snames:
            r.fail("dstack is private and DSTACK_READ_TOKEN is not set",
                   "fine-grained token: only dingcheng1204/dstack, Contents: Read-only; then "
                   f"`gh secret set DSTACK_READ_TOKEN -R {repo}`")
        elif dstack_private:
            r.ok("DSTACK_READ_TOKEN is set (dstack is private)")
        if cfg["tracker"] == "jira":
            cloud = ".atlassian.net" in cfg["jira_base_url"]
            need = ["JIRA_API_TOKEN"] + (["JIRA_EMAIL"] if cloud else [])
            missing = [n for n in need if n not in snames]
            if missing:
                r.fail("Jira secret missing: " + ", ".join(missing),
                       "API token from https://id.atlassian.com/manage-profile/security/api-tokens, then "
                       + " and ".join(f"`gh secret set {n} -R {repo}`" for n in missing))
            else:
                r.ok("Jira secrets are set (" + ", ".join(need) + ")")

    # 6. The Claude GitHub App cannot be seen with a user token; the last run tells.
    runs = _json(sh(["gh", "api", f"repos/{repo}/actions/workflows/{WORKFLOW.name}/runs?per_page=10", "--jq",
                     "[.workflow_runs[] | {databaseId: .id, status, conclusion}]"])) or []
    done = [x for x in runs if x.get("status") == "completed" and x.get("conclusion") not in ("skipped", "cancelled")]
    if not done:
        r.warn("no AI run yet, so the Claude GitHub App is unchecked",
               "make sure https://github.com/apps/claude is installed on this repo, then try ai-fix on a small issue")
    elif done[0].get("conclusion") == "success":
        r.ok("last AI run succeeded (Claude GitHub App works)")
    else:
        r.fail(f"last AI run failed (run {done[0]['databaseId']})",
               f"read it with `gh run view {done[0]['databaseId']} --log-failed`")
    return r


def main(argv: list[str]) -> int:
    root = Path(argv[1]) if len(argv) > 1 else Path.cwd()
    report = check(root)
    print("dstack doctor\n")
    print("\n".join(report.lines))
    print(f"\n{report.failed} to fix, {report.warned} warnings")
    return 1 if report.failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
