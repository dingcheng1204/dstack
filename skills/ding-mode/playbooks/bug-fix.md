# Playbook: bug-fix

Every shipped line traces to evidence. A change that "might help" is a hypothesis, not a fix.

1. **Reproduce it yourself** on the real surface: **verify-app** for UI, a real request for an API, a real query for data. Ask the human only if a stated, specific reason blocks you, after you tried. If it will not reproduce, tighten conditions or add logging until it does.
2. **Find the cause.** List candidate hypotheses. Seed them with **why** (recent commits touching the area). Rule them out one at a time with runtime evidence (logs, `console`, DB rows, network panel). Two failed fixes on one assumption -> attack the premise.
3. **Write the failing check.** If there is a cheap Vitest path, run **tdd**. Otherwise write down the exact repro steps you will rerun.
4. **Fix at the root.** Smallest change the evidence justifies. Crossing a boundary -> **architect** first.
5. **Verify on the same surface.** The original repro now passes; paste before/after. Run the project's check command.
6. **Remove debug noise** (temporary logs, test pages).
7. Commit the failing test first, the fix on top.
8. If the bug class could repeat, note it for **correct**.
9. Run **ship**.

**Reply:** what broke, root cause (with evidence), the fix, before/after proof, review verdict.
