---
name: handoff
description: "Pause cleanly and write HANDOFF.md so another session or tool (a fresh Claude Code session, or Codex) can continue: goal, finish condition, done, next step, failed attempts, how to verify. Also resumes from an existing HANDOFF.md. Use for /handoff, '交接', 'usage is running out', '額度快沒了', 'switch to Codex', 'pick up where we left off'."
---

# handoff

Two modes. If `HANDOFF.md` exists and the user wants to continue, run **Resume**. Otherwise run **Write**.

## Write

1. **Reach a safe point.** Finish the current small step, or back it out. Nothing half-edited.
2. **Checkpoint.** Commit everything with `wip: <what> (handoff)` on the current feature branch and push it. Never on `main`.
3. **Write `HANDOFF.md`** at the repo root with the template in `references/handoff-template.md`. Be concrete: exact commands, file paths, branch, last passing check, the next three actions. Record failed approaches and why they failed so the next agent does not repeat them.
4. **Commit `HANDOFF.md`** in the same branch (`chore: handoff note`) and push.
5. **Tell the human** the one-line resume prompt for each tool:
   - Claude Code: `/dx:handoff resume` (or "read HANDOFF.md and continue")
   - Codex CLI: `codex "Read HANDOFF.md and AGENTS.md, then continue from 'Next steps'. Run the verify commands before you say done."`
   - From inside Claude Code with codex-plugin-cc: `/codex:rescue Read HANDOFF.md and continue from Next steps`

Keep it under 80 lines. The next agent has none of your context.

## Resume

1. Read `HANDOFF.md`, then `AGENTS.md`. `git switch` to the named branch and `git pull`.
2. Rerun the "Last known good" check to confirm the starting state. If it fails, investigate that first.
3. Continue from "Next steps", in order. Follow the playbook named in the note if any.
4. When the goal's finish condition passes, delete `HANDOFF.md` in the final commit (`chore: remove handoff note`) and continue with **ship** as usual.
5. Codex resuming Claude's work (or the reverse): the original writer is now the reviewer for **cross-review**.
