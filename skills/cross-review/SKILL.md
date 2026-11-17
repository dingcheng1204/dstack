---
name: cross-review
description: "Get the current diff reviewed by a different model family than the one that wrote it: Codex reviews Claude's work (codex-plugin-cc or codex exec), Claude reviews Codex's work. Keeps only findings that can be reproduced. Use for /cross-review, '交叉審查', 'codex review', before opening a PR, or when stakes are high (auth, payments, migrations, concurrency)."
disable-model-invocation: true
---

# cross-review

The writer never approves its own work. A second model family catches different blind spots.

## 1. Decide mode and base

- **Base**: the branch the PR targets (usually `main`). Diff = `git diff <base>...HEAD` plus uncommitted changes.
- **Mode**: `standard` by default. Use `adversarial` when the diff touches auth, RLS, payments (ECPay, webhooks), migrations, concurrency/retries, or deletes data. Name the risk areas.

## 2. Run the reviewer

**You are Claude (normal case) -> Codex reviews.** Try in this order:

1. codex-plugin-cc is installed (`/codex:` commands exist): run `/codex:review --base <base>` or `/codex:adversarial-review --base <base> <risk areas>`. If you cannot invoke slash commands yourself, ask the human to type it and wait, or use option 2.
2. Codex CLI is on PATH (`command -v codex`): write the prompt from `references/review-prompt.md` (fill base, mode, risk areas) to `.dstack/review-prompt.md`, then run
   ```bash
   codex exec -s read-only "$(cat .dstack/review-prompt.md)" | tee .dstack/reviews/$(git rev-parse --short HEAD).md
   ```
3. Codex unavailable or out of quota: spawn the `reviewer` subagent with the same prompt. Mark the result **same-family review**.

**You are Codex (after a handoff) -> Claude reviews.** If `claude` is on PATH:
```bash
claude -p "$(cat .dstack/review-prompt.md)" --allowedTools "Read,Grep,Glob,Bash(git diff:*),Bash(git log:*),Bash(npm test:*),Bash(npx vitest:*)"
```

## 3. Triage every finding

For each finding, try to reproduce it: run the test, call the endpoint, query the row, walk the code path with `file:line`.

| Finding | Reproduced? | Evidence | Action |
|---|---|---|---|

- Reproduced -> fix it now (through the calling playbook), rerun the check.
- Not reproduced -> keep it in the table with why, do not change code for it.
- Real but out of scope or pre-existing on the base -> follow-up issue, not a blocker.

Block only for: a bug a user would hit, a failed check, a security/data-loss risk, or a doc the diff made wrong.

## 4. Output

The triage table goes into the PR description (the **ship** skill reads it). Say which reviewer ran (Codex standard / Codex adversarial / same-family) and the commit SHA it reviewed. A later large change needs a fresh review; a rebase or typo fix does not.
