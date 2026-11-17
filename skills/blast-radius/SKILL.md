---
name: blast-radius
description: "Find what a change could break outside its diff, then prove the one or two facts its safety depends on by running real code. Use for 'blast radius', '影響範圍', 'what could this break', or before shipping a small diff in shared code (API helpers, DB types, auth, payments)."
---

# blast-radius

Listing callers is not the job; grep does that in a second. The job is the breakage grep will not show you: changed semantics, a different null, a renamed column a view still uses, an env var that differs in Preview, an RLS policy that now hides rows.

## Steps

1. **State the change** in one sentence and what it is supposed to leave unchanged.
2. **Map the reach** (delegate to `scout` if large): direct callers, indirect consumers (generated types, SQL views/functions, edge functions, cron jobs, webhooks), other repos or deployed clients, data already stored in the old shape.
3. **Find the load-bearing facts**: the 1-2 statements that, if false, make the change unsafe. Example: "every caller already handles `null`", "no stored row has `status = 'trial'`", "Preview and Production use the same env var name".
4. **Prove each fact as far down this ladder as is cheap**, and say where it stopped:
   1. you said so (worthless alone)
   2. you pointed at the line (`file:line`, library source)
   3. you walked the failure path and it cannot happen
   4. you ran it: a small script or test that calls the real code or queries the real (non-prod) data and fails loudly if you are wrong
   5. you reproduced it in the running app (verify-app)
5. **Report**:

| Area | Risk | Fact it depends on | Proof level | Evidence |
|---|---|---|---|---|

End with a verdict: safe / safe if <condition> / unsafe because <fact>. Put the table in the PR description when used by **ship**.
