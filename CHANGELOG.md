# Changelog

## 0.8.0 (2026-12-10)

**The end-to-end tests run once, and dstack checks apps that aren't websites.**

- **No more double test runs on AI PRs.** New `.dstack.yml` keys `e2e_workflow` (a project workflow that already runs the end-to-end tests, such as `deployed-e2e.yml` on the Vercel preview) and `verify_e2e` (`auto` / `always` / `never`). With `e2e_workflow` set and present on the base branch, the verify job skips its own run of the suite and the Playwright browser install (about 5 minutes less per AI run on Isometric Arena).
- **New reusable workflow `ai-test-report.yml`.** A project's test workflow calls it after its tests. When the tested commit is the head of an open `ai/` PR: failure → label `tests-failed` + a PR comment; passing again → label removed; Jira tracker → a `[dstack]` comment on the ticket. Other commits are left alone. The `deployed-e2e.yml` template has the `report` job.
- **App kinds.** New `app_kind`: `web` (default: browser walk + screenshots), `service` (start with `serve`, call with `curl`; evidence = request and response), `cli` and `desktop` (run `run_command`; evidence = command and output, plus screenshots the project's UI tests save), `library` (evidence = tests). Only web apps get the browser (MCP config now from a file). `run_command` is checked for shell syntax before it enters the tool allow-list. Any test can save screenshots or logs into `$DSTACK_EVIDENCE_DIR`; they show on the PR.
- **New template `app-e2e.yml`** for apps tested on another runner (a Windows exe on `windows-latest`, a Mac app, an API with a database), with the `report` job.
- **Gate:** evidence rule by app kind (a screenshot for web; a screenshot or a code block with command output in the verdict otherwise); end-to-end results from `e2e_workflow` are reported by that workflow, not the gate.
- **Playbooks:** with a verify job the author doesn't repeat it (no screenshots as evidence; for short effects it writes down the recipe); the verifier checks each app kind its own way and doesn't run the suite when it runs elsewhere.
- **doctor:** checks `e2e_workflow` exists and calls `ai-test-report.yml`, warns when a deployment test workflow exists but AI PRs still run the suite twice, and when `cli` / `desktop` lack `run_command` or `service` lacks `serve` / `url`.
- **Docs:** README's unattended section rewritten (flow chart with the single test run, an app-kind table); testing-layout, onboarding, issue-to-pr and how-it-works updated. Caller pins `v0.8.0`.

## 0.7.2 (2026-12-10)

From the second Jira run (Isometric Arena IA-3 -> PR #55: rainbow arrow rain).

- **issue playbook:** before replying, run every check step the project's CI runs on a PR (formatting, lint, typecheck, tests), not only the check command; a failing formatter check means running its write mode on the changed files. (PR #55's CI failed on `format:check`, which `npm run check` does not include.)
- **Short effects in screenshots:** the author writes down exactly how it caught a short effect (URL parameters, keys, hook value); the verifier reuses that recipe, polls the test hook in short steps and screenshots the moment the effect starts. (PR #55's verifier polled the hook but shot too late three times.)

## 0.7.1 (2026-12-10)

Fixes from the first real Jira run (Isometric Arena IA-2 -> PR #54).

- **Jira comments render light Markdown:** `**bold**`, `` `code` ``, `-` and `1.` lists and links become ADF marks and lists, instead of showing the raw characters.
- **docs/jira.md:** web request troubleshooting (401: `Bearer ` prefix / re-add a Hidden header; 403 "Resource not accessible": token needs Contents read and write; 404), and the newer Space settings → Automation → Create flow UI.

## 0.7.0 (2026-12-10)

**Tickets from Jira.** A Jira Cloud ticket can start the same issue -> AI PR flow: label it `ai-fix`, and the AI asks on the ticket, opens a PR and reports the verdict back there. GitHub issues work as before.

- **Tracker layer:** `skills/doctor/scripts/tracker.py` (stdlib) with GitHub and Jira backends: `get` (ticket and comments as an untrusted-data file; Jira's ADF turned into text), `comment` (plain text, `[dstack]` prefix, can't mention anyone), `link-pr` (Jira remote link), `branch`, `check-key`, `ping`. Jira Cloud uses `JIRA_EMAIL` + `JIRA_API_TOKEN`; without an email the token goes as a Bearer PAT (Data Center, untried).
- **`.dstack.yml`:** `tracker: github | jira`, `jira_base_url`, `jira_project` (validated: a Jira run refuses keys from other projects).
- **Workflow:** callers also listen for `repository_dispatch: types: [jira-ticket]` (payload `{"key": "PROJ-123"}`, sent by a Jira Automation rule). The claude job fetches the ticket by key, checks out `ai/<KEY>-<slug>` (or the branch of the ticket's open AI PR, for follow-ups), runs Claude in automation mode with push rights to that branch only, and posts the agent's final message plus the PR link on the ticket. The verify job reads the ticket too and posts `AI verify on PR #N: <verdict>` there. Jira credentials stay in shell steps; the agents never see them. A loop guard skips the run when the newest comment is dstack's own.
- **Playbooks:** `issue` and `verify-pr` speak of tickets: Jira keys in commits and PR titles (`PROJ-123: fix: …`), `Jira: <KEY>` instead of `Closes #n`, questions go to the ticket and the answer starts the next run.
- **doctor:** with `tracker: jira`, checks the settings, the caller's dispatch trigger and tag (v0.7.0+), the Jira secrets by name, and that the site answers (and the token, when set in your shell).
- **Docs:** `docs/jira.md` (EN + 繁中): Automation rules (start, answer), tokens, GitHub for Jira, limits. Caller pins `v0.7.0`.

## 0.6.0 (2026-12-10)

**Spend fewer Actions minutes; run on any stack.** Isometric Arena used 1,889 of 2,000 free minutes in ten days, almost all on the same browser tests run five times per AI PR.

- **Self-hosted runner:** new `runs-on` input (label or JSON list; default `ubuntu-latest`). On runners that aren't GitHub-hosted the jobs first check for `git gh jq python3 curl google-chrome`, and Playwright installs without `--with-deps` (no sudo). `doctor` fails a public repo that uses a self-hosted runner. Caller template shows it commented out.
- **`install_command`** in `.dstack.yml` (default `npm ci`) replaces the fixed `npm ci`; the npm cache is used only when `package-lock.json` exists. With `e2e_command`, pnpm / Python / .NET projects need no workflow edits.
- **Test layout:** `docs/testing-layout.md` (EN + 繁中): fast checks in CI, the full browser suite once on the Vercel preview, a smoke test on production. New template `skills/init-project/assets/deployed-e2e.yml` (`E2E_COMMAND`, `SMOKE_COMMAND`); `init-project` mentions it but does not add it. `doctor` warns when browser tests run both in CI and on the deployment, or when a Vercel project has none on the deployment (advice only).
- dstack CI lints the `ci.yml` and `deployed-e2e.yml` templates too. Caller pins `v0.6.0`.

## 0.5.0 (2026-12-10)

**Project settings move to `.dstack.yml`; every run reports what it cost.**

- **`.dstack.yml`** at the project root: `node_version(_file)`, `ui_paths`, `e2e_command`, `serve`, `url`, `slow_motion`, `author_model`, `verify_model`, `hints`. Read by a stdlib script (`skills/doctor/scripts/dstack_config.py`); the caller's `with:` inputs still override it. The verify job reads it from the base branch, so a PR cannot change its own verification. The caller template has no `with:` block any more, and `init-project` copies a commented `.dstack.yml`.
- `serve` / `url` / `slow_motion` turn into walk instructions for both agents, so projects no longer repeat them in `project-hints`.
- `e2e_command` replaces the fixed `npm run test:e2e`; `verify_model` picks the verifier's model.
- **Run summary:** the verify job always posts `### 📸 dstack run`: author and verifier turns and estimated cost (from the action's execution log, API-equivalent), browser-test result, and screenshots when there are any.
- **Cleanup:** screenshot folders of closed PRs are removed from `ai-screenshots` on later runs.
- Includes 0.4.2 (`vercel.json` on the screenshots branch so Vercel stops building it).
- `doctor` checks `.dstack.yml`: fails on a line it can't read, warns on unknown keys, a missing file, or no `serve`/`url`.
- Docs: the private-dstack steps (Access setting, `DSTACK_READ_TOKEN`) are gone now that dstack is public. Caller pins `v0.5.0`.

## 0.4.2 (2026-12-09)

- The `ai-screenshots` branch gets a `vercel.json` with `git.deploymentEnabled: false`, so Vercel no longer tries to build it (it has only images; every push sent a "Preview deployment failed: npm ci" email). Added to existing branches on the next run too.
- Caller template pins `v0.4.2`.

## 0.4.1 (2026-12-09)

First run of the reusable workflow (Isometric Arena #46 -> PR #47) worked end to end and showed three gaps:

- **Sibling events could cancel the ai-fix run.** An issue opened with three labels fires three events; only one run can wait in a concurrency group, so a sibling could cancel the run that mattered. The caller template now filters on the job (`if:`) and holds `concurrency:` there: skipped jobs never queue. `doctor` warns when a caller lacks it.
- **Screenshots show in the PR.** The verify job pushes the verifier's and the author's screenshots to an `ai-screenshots` branch (never merged or deployed) and comments them inline (`### 📸 AI screenshots`). It needs `contents: write` (the caller already grants it). Artifacts stay as a backup.
- **No approve without seeing it.** `verify-pr`: a visible change needs a screenshot that shows it (test-hook numbers are not enough); use the project's slow-motion option (`?timescale=` in AGENTS.md) and retry; otherwise `changes-requested: not seen in a screenshot`. Review: the reviewer subagent or its checklist applied directly, stated which.
- AGENTS.md template mentions a slow-motion option. Caller pins `v0.4.1`.

## 0.4.0 (2026-12-09)

**The issue -> AI PR flow is now a reusable workflow.** Copying the whole `ai-issue.yml` into every project meant editing each copy on every dstack change (0.2 -> 0.3.3 did that five times).

- New `.github/workflows/ai-issue.yml` in dstack (`on: workflow_call`): the `claude` (author) and `verify` jobs, unchanged in behavior from 0.3.3. Both check out dstack at the workflow's own commit (`job.workflow_sha`), so playbooks always match the workflow. Inputs: `node-version` / `node-version-file`, `ui-paths`, `project-hints` (written to a file both agents read), `author-model`.
- `init-project`'s `ai-issue.yml` is now a ~15-line caller: triggers, concurrency, `uses: dingcheng1204/dstack/.github/workflows/ai-issue.yml@v0.4.0`, `secrets: inherit`, permissions, inputs. Upgrading = bumping the tag.
- Private dstack: allow access from the owner's repositories (dstack Settings -> Actions -> General -> Access), callers keep `DSTACK_READ_TOKEN`.
- `doctor`: recognizes the caller, warns when a project still has a full copy (with what it misses), fails when `secrets: inherit` is missing.
- `AGENTS.md` template: a section on serving the app and test hooks for the AI's browser walk.
- dstack CI runs actionlint on the reusable workflow and the caller template.

## 0.3.3 (2026-12-09)

- `ai-issue.yml`: `@claude` follow-ups on PRs the AI opened could not run tests: claude-code-action's `restrict_untrusted_prs` treats PRs whose author lacks write access as untrusted, and that author is `claude[bot]`. The restriction is now off only for `claude[bot]` PRs, in both jobs; every other PR author keeps it. Template pins `v0.3.3`.

## 0.3.2 (2026-12-09)

Third real run (Isometric Arena #41 -> PR #42): the author agent (Sonnet, 25 of 80 turns) again skipped the review and the browser walk, this time saying so honestly. Rules in a playbook can't make an agent do work; the workflow now does it.

- **`verify` job** in `ai-issue.yml`, after the author's run, on the PR it opened (or the PR an `@claude` comment was on):
  - runs the repo's browser tests itself (`npm run test:e2e`), so the result is certain;
  - starts a separate, **read-only** Claude (Edit/Write disallowed) on the new **`verify-pr` playbook**: independent review with the `reviewer` subagent, does the change match the issue, browser walk of the PR's "verify on the preview" list with the Playwright MCP tools and one screenshot per journey, then exactly one PR comment `## AI verify` with `VERDICT: approve | changes-requested`;
  - a plain-shell **gate** labels the PR `needs-human-check` (and says why) when the tests failed, no verdict was posted during this run, the verdict is changes-requested, or files under `UI_PATHS` changed with no screenshot. It removes the label when all is clear.
  - screenshots: run artifact `ai-browser-verify`.
- `issue` playbook: with a verify job the author no longer has to review or walk the page; it must write a precise "verify on the preview" list (the verifier walks exactly that) and run its specs in the foreground.
- `BASH_DEFAULT_TIMEOUT_MS` 10 min / `BASH_MAX_TIMEOUT_MS` 20 min in both jobs, so browser tests aren't sent to the background and forgotten.
- A commented hint for running the author on Opus (`--model claude-opus-5-5`).
- `doctor` warns when the workflow has no verify job. Template pins `v0.3.2`.

## 0.3.1 (2026-12-09)

Second real run (Isometric Arena #37 -> PR #38) skipped two steps; the playbook now makes them hard to skip:

- **Browser check is required** for visible changes: the playbook names the exact ToolSearch query that loads the (deferred) `playwright` MCP tools, says e2e specs alone don't count, and how to catch short effects. Not done -> the outcome line says `browser: not verified`.
- **Review loop until approve** (max 3 rounds; only the last VERDICT counts). Still changes-requested -> the outcome line says so and lists the findings.
- **Self-check** before the reply; the outcome line names any missing check.
- `ai-issue.yml`: `show_full_output` on for private repos, so a skipped step can be traced in the Actions log. Pins `v0.3.1`.

## 0.3.0 (2026-12-09)

- **The AI gets a browser in issue runs.** `ai-issue.yml` installs Playwright's Chromium when the repo has a Playwright config, and starts the Playwright MCP server (`@playwright/mcp`) on the runner's Google Chrome with software WebGL. `mcp__playwright` and `npx playwright test` are allowed; screenshots are uploaded as the run's `ai-browser` artifact.
- `issue` playbook: anything a user can see or touch gets a browser check: an end-to-end spec run, the journey walked with the MCP tools, a screenshot; the reply reports it (or says the run had no browser).
- `doctor` warns when a workflow predates the browser setup. Template pins `v0.3.0`.

## 0.2.0 (2026-12-09)

First real run (Isometric Arena #31 -> PR #33) showed what to fix:

- The `issue` playbook opens the PR itself (`gh pr create`) instead of handing over a link; it checks for an existing PR first. It cannot merge, approve or enable auto-merge (`gh pr merge` is not in allowedTools); merging stays human.
- **Conflict check** in the gate: list existing bindings, controls, routes, data shapes and rules the change touches; keep them working or ask, never silently override.
- **Review is mandatory**: the `reviewer` subagent's VERDICT goes in the reply and the PR body; without it the outcome is "parked". `Task`/`Agent` are now in allowedTools so the subagent can run.
- `ai-issue.yml`: a "Check setup" step fails fast with a readable message when the Claude token is missing; dstack is checked out at a pinned tag (`v0.2.0`) and with `DSTACK_READ_TOKEN` when dstack is private (the default GITHUB_TOKEN cannot read another private repo).
- New **doctor** skill (`/dx:doctor`, `scripts/doctor.py`): checks a project's dstack setup from your machine (workflow, pinned version vs latest tag, labels, secret names, recent run failures) and prints the fix for each gap. Secrets are only checked by name.

## Earlier, unreleased in 0.1.0

- The `issue` playbook did not run `gh pr create` (replaced in 0.2.0).
- Future list: Jira bridge and bot-filed issues.
- New `issue` playbook in ding-mode: runs unattended in GitHub Actions from an issue labeled `ai-fix` (or an `@claude` comment), gates unclear tickets with questions, treats ticket text as untrusted data, and ends in a pushed branch with a one-click PR link that closes the issue.
- `init-project` adds `.github/workflows/ai-issue.yml` (claude-code-action with dstack loaded via `--plugin-dir`, no production secrets, limited shell) and bug / feature issue forms.
- `docs/issue-to-pr.md`: setup, daily use, safety and cost.

## 0.1.0 (2026-11-17)

First release.

- Plugin `dx` with 18 skills: ding-mode (6 playbooks, 12 principles), how, why, architect, tdd, blast-radius, create-verify, cross-review, ship, correct, handoff, log-decisions, milestone, stack-supabase, stack-vercel, init-project, sharpen, dstack-help.
- Subagents `scout` (Haiku, read-only) and `reviewer` (fallback same-family reviewer).
- Hooks: block env-file edits and destructive Bash; ask before production deploys, remote DB changes, pushes to main and merges; ESLint/ruff feedback after edits.
- Marketplace `dstack` listing `dx` and `dinxnai` (dingcheng1204/dinxnai-skills, `strict: false`).
- `scripts/install-codex.sh` links skills into `~/.agents/skills` for Codex CLI.
- Project templates via `init-project`: AGENTS.md, CLAUDE.md, CI with gitleaks, ESLint guardrails, strict tsconfig flags, `.mcp.json`.
- Tests for hooks and scripts; skill linter; CI.
