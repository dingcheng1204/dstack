# Changelog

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
