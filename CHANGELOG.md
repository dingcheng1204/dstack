# Changelog

## 0.1.0 (2026-11-17)

First release.

- Plugin `dx` with 18 skills: ding-mode (6 playbooks, 12 principles), how, why, architect, tdd, blast-radius, create-verify, cross-review, ship, correct, handoff, log-decisions, milestone, stack-supabase, stack-vercel, init-project, sharpen, dstack-help.
- Subagents `scout` (Haiku, read-only) and `reviewer` (fallback same-family reviewer).
- Hooks: block env-file edits and destructive Bash; ask before production deploys, remote DB changes, pushes to main and merges; ESLint/ruff feedback after edits.
- Marketplace `dstack` listing `dx` and `dinxnai` (dingcheng1204/dinxnai-skills, `strict: false`).
- `scripts/install-codex.sh` links skills into `~/.agents/skills` for Codex CLI.
- Project templates via `init-project`: AGENTS.md, CLAUDE.md, CI with gitleaks, ESLint guardrails, strict tsconfig flags, `.mcp.json`.
- Tests for hooks and scripts; skill linter; CI.
