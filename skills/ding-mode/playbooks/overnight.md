# Playbook: overnight

The human is away. Work toward a checkable finish, log every decision, never merge.

1. **Contract.** Make sure you have: the goal, a finish condition that can pass or fail ("all callers migrated and `npm run check` passes", not "work for 4 hours"), what you may do without asking, and the stop condition. Missing a finish condition -> write the strictest reasonable one at the top of `decisions.tsv` and use it.
2. **Isolate.** Work on a fresh branch (or worktree) off the base branch. Never on `main`.
3. **Start the log.** Run **log-decisions**. One row per decision from now on.
4. **Loop:** check the finish condition -> make the smallest justified change -> verify against the real artifact -> progress? commit : revert -> log one row. A plateau means change approach, not relax the finish condition.
5. **Parked decisions.** Anything on ding-mode's stop-and-ask list gets logged as `parked` with your recommendation; continue with other work.
6. **Usage limit close** -> run **handoff** so another session (Claude or Codex) can continue.
7. **Finish:** push the branch, run **cross-review** if quota allows, open the PR with **ship** (PR stays open, not merged).
8. **Truly stuck** after several approaches -> stop, write why in the log and in `HANDOFF.md`.

**Reply (for the morning):** the finish condition and whether it passed, the PR link, the "Look at these first" list from **log-decisions**, parked decisions.
