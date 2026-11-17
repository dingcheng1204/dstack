---
name: correct
description: "Find the mistakes agents keep repeating in this repo and make each one impossible: architecture first, then types, then a lint or CI check whose error names the fix, then a test, docs last. Proves each new check fails on a real past mistake and keeps a rule table in AGENTS.md. Use for /correct, '同樣的錯又來了', or after correcting an agent twice."
disable-model-invocation: true
---

# correct

Assume every future contributor is an agent that sees only the files it opened, copies the nearest example, and takes the shortest path that compiles. Change the repo so the right change is the easy one.

## 1. Find mistake classes

Read recent commits, reverts, PR review comments (`gh pr list --state all --limit 30`, `gh pr view <n> --comments`), cross-review triage tables, `decisions.tsv`, and the rules already in `AGENTS.md`/`CLAUDE.md`. The human may also name one. Group mistakes into classes. **A class counts once it happened twice.**

## 2. Fix each class at the highest level that works

1. **Architecture.** One owner per piece of state, one supported way per task. Hide internals so the wrong import fails. Delete the old way an agent would copy.
2. **Types.** Make the bad state unwritable (discriminated unions, branded IDs, generated Supabase types, zod at boundaries).
3. **Lint / CI.** A rule whose error message names the file or function to use instead. Typical tools here: ESLint `no-restricted-imports` / `no-restricted-syntax`, typescript-eslint rules, a small script in `scripts/` run by `npm run check`, a CI step (gitleaks, `supabase gen types` diff, RLS check). If the bad pattern is already common, fail only on new occurrences.
4. **Test.** Fix or delete tests that pass while behavior is broken.
5. **Docs / AGENTS.md** last, only for judgment calls. Nothing fails when an agent skips them.

## 3. Prove and commit

For each new check: show it **fails on a real past mistake** (check out or recreate the offending snippet and run the check), then passes on the fixed code. Run the same command locally and in CI. One commit per class. Exceptions go on the offending line with a reason and an expiry date.

## 4. Keep the rule table

Maintain this table in `AGENTS.md` under `## Rules and what enforces them`:

| Rule | Enforced by | Added |
|---|---|---|
| No provider SDK or secret in `src/` | ESLint `no-restricted-imports` | 2026-11-17 |

When the human corrects you again on a rule that is already in the table with no enforcement, that is a repeat: enforce it in the same change. Remove a row once its mistake cannot happen.

**Reply:** each class with its evidence, the level chosen and why a higher level did not work, the proof the check fails on the old mistake.
