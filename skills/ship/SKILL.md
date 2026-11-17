---
name: ship
description: "Open a reviewable PR: small ordered commits with Conventional Commits titles, project checks green, cross-review done, Vercel preview checked, and a PR body that carries the evidence. Never merges. Use for /ship, '開 PR', 'ship this', or as the last step of every code playbook."
disable-model-invocation: true
---

# ship

The PR is the evidence package the human merges from. You never merge.

## 1. Clean up the branch

- On a feature branch, not `main` (`git switch -c <type>/<slug>` if needed).
- Remove debug logs, temporary pages, commented-out code, stray `.only`/`.skip`.
- Commits are small and ordered so each one builds; a failing test lands before its fix. Titles follow Conventional Commits (`feat:`, `fix:`, `refactor:`, `test:`, `chore:`, `docs:`). Rewrite local history only if the branch was never pushed or is yours alone.

## 2. Run the gates

1. The project's check command (see `AGENTS.md`; usually `npm run check`). Must pass. Paste the tail of the output.
2. **verify-app** evidence exists for UI/API changes (screenshots, console). Missing -> run it now.
3. **blast-radius** table for changes to shared code, DB schema, auth or payments.
4. **cross-review** has run on the current diff. A large change after the review -> run it again.

## 3. Open the PR

Push and create it with `gh pr create --base <base> --title "<conventional title>" --body-file .dstack/pr-body.md`, using `references/pr-body.md` as the body template. The PR opens ready for review, not as a draft.

## 4. Check the preview

- `gh pr checks <n> --watch` (or poll) until CI finishes.
- Vercel: find the preview deployment for the branch (Vercel MCP `list_deployments` / `get_deployment`, or the bot comment). If the build failed, read the build log and fix. If it is live, open it and repeat one key verify-app journey against the preview URL; check runtime errors with the Vercel MCP.
- Failures caused by your change -> fix, push, recheck. Flaky or unrelated -> say so with evidence.

## 5. Report

PR link, CI status, preview URL, the evidence list, the review verdict, and anything waiting on the human. Then stop. Merging, production deploys and remote migrations are the human's call.
