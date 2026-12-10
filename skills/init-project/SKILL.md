---
name: init-project
description: "Set up an existing web repo for dstack: AGENTS.md (with CLAUDE.md importing it), a CI workflow (check + gitleaks), an issue -> AI PR workflow with bug and feature issue forms, an ESLint rule set that keeps secrets and model SDKs out of the browser bundle, strict TypeScript flags, .mcp.json for Chrome DevTools / Playwright / Context7, .agents/skills shared with Claude Code, and .gitignore entries. Never overwrites existing files. Use for /init-project, '初始化專案', 'set up dstack in this repo'."
disable-model-invocation: true
---

# init-project

## 1. Copy what is missing

Run the bundled script from the repo root (path relative to this skill):

```bash
bash <skill-dir>/scripts/init.sh .            # or: bash <skill-dir>/scripts/init.sh . --dry-run
```

It copies each asset only if the target does not exist, appends missing `.gitignore` lines, creates `.agents/skills/` and links `.claude/skills` to it when `.claude/skills` does not exist yet. It prints which files were created and which already existed and need a manual merge.

## 2. Merge by hand what already existed

- **package manager**: detect it (`bun.lock` -> bun, `pnpm-lock.yaml` -> pnpm, `package-lock.json` -> npm) and adapt `.github/workflows/ci.yml` and `.github/workflows/ai-issue.yml` (bun: `oven-sh/setup-bun@v2`, `bun install --frozen-lockfile`, `bun run check`; pnpm: `pnpm/action-setup@v4`, `pnpm install --frozen-lockfile`).
- **`check` script** in `package.json`: one command that runs everything CI runs, in this order, using what the project has:
  `"check": "tsc --noEmit && eslint . && vitest run && vite build"` (drop the parts the project lacks; keep `typecheck` / `lint` / `test` scripts if they exist and chain them).
- **ESLint**: merge `assets/eslint.dstack.js` into `eslint.config.js` (`import dstack from './eslint.dstack.js'` then spread `...dstack` at the end of the exported array). Adjust the restricted package list to what the project could misuse. Run `npx eslint .` and fix or explicitly allow-list existing violations with a dated comment.
- **TypeScript**: add the flags from `assets/tsconfig.dstack.json` to the app's tsconfig `compilerOptions`. If `noUncheckedIndexedAccess` produces many errors, keep it off, list it in the PR as a follow-up, and do not mass-insert `!`.
- **CLAUDE.md**: if one exists, move its project facts into `AGENTS.md` and leave `CLAUDE.md` as `@AGENTS.md` plus Claude-only notes.
- **Old copied skills**: if `.claude/skills/` holds copies of `ecpay-*` or `domain-*` skills, list them; once the `dinxnai` plugin is installed they can be deleted (ask before deleting).

## 3. Fill AGENTS.md

Replace every `<...>` with facts from the repo: stack, commands, folder map, verify steps, intentionally public tables, project-specific rules. Keep it under 120 lines. No secrets.

## 4. Prove it

- Run the `check` script locally; it must pass (or list exactly what fails and why).
- `git status` shows only intended files.
- Commit on a branch (`chore: set up dstack`), then run **ship**. CI on the PR must go green.

## 5. Suggest next steps (do not do them unasked)

- **create-verify** to build the verify-app skill.
- Turn on branch protection for `main` requiring the `check` job: `gh api -X PUT repos/<owner>/<repo>/branches/main/protection ...` or the GitHub settings page. This is the human's call.
- Install codex-plugin-cc for **cross-review**.
- Issue -> AI branch + PR link (`.github/workflows/ai-issue.yml`): the human runs `claude setup-token` and saves it as the repo secret `CLAUDE_CODE_OAUTH_TOKEN` (or `ANTHROPIC_API_KEY` for shared repos), installs the Claude GitHub App, and creates the `ai-fix` label. Until then the workflow fails on any `ai-fix` label, so say so in the PR. Delete the workflow if the project does not want it. Set `app_kind` in `.dstack.yml` from the repo (web app, API service, CLI, desktop app or library) and fill `serve`/`url` or `run_command` to match. If the project's end-to-end tests run in a workflow of their own (Vercel preview: copy `assets/deployed-e2e.yml`; another OS such as a Windows exe: `assets/app-e2e.yml`), set `e2e_workflow` to that file so the verify job doesn't run them a second time. Tickets in Jira: ask whether the team uses Jira; if so set `tracker: jira`, `jira_base_url` and `jira_project` in `.dstack.yml` and point the human to dstack's docs/jira.md for the Automation rules and the JIRA_EMAIL / JIRA_API_TOKEN secrets.
