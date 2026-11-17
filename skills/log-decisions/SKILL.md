---
name: log-decisions
description: "Keep a reviewable decision trail in decisions.tsv during long or unattended runs (time, phase, decision, reason, evidence, result), then summarize it for the human with a 'Look at these first' list. Use for /log-decisions, 'keep a decision log', '記錄決策', overnight runs, or 'catch me up on what you did'."
---

# log-decisions

## Logging mode (during the run)

1. If `decisions.tsv` does not exist at the repo root, copy `references/decisions-template.tsv` there. When several runs share the repo, use `.dstack/audit/<task-slug>.tsv` instead.
2. Append one row per decision with `scripts/log.sh` (path relative to this skill):
   ```bash
   bash <skill-dir>/scripts/log.sh decisions.tsv "<phase>" "<decision>" "<reason>" "<evidence>" "<result>"
   ```
   - **phase**: setup, repro, design, build, verify, review, ship, parked
   - **decision**: what you chose, including what you rejected
   - **reason**: why, one sentence
   - **evidence**: pointer (commit SHA, file:line, command, screenshot path)
   - **result**: kept / reverted / parked / failed
3. Log at every fork: chosen approach, reverted attempt, relaxed or tightened check, skipped step, anything parked for the human.
4. The log stays local unless the work is large enough that a reviewer needs it; then commit it with the PR.

## Summary mode ("catch me up")

1. Read the log and `git log` since the run started.
2. If another model family is available, ask it to read the log and point at the riskiest rows (Codex via **cross-review**'s methods, or the `reviewer` subagent).
3. Reply with:
   - **Finish condition**: passed / not passed, with evidence
   - **Look at these first**: 3-7 rows that deserve scrutiny (relaxed checks, reverted fixes, parked decisions, anything touching auth/money/data), each with the row's evidence pointer
   - **Everything else**: one line per phase
   - **Waiting on you**: parked decisions with recommendations
