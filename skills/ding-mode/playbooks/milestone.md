# Playbook: milestone

A product milestone that needs outside setup (accounts, keys, DNS, payments, email). Runs in three stages, the same shape as the `dinxnai` skill sets: prerequisites -> build -> checklist. Use the **milestone** skill to write the three files; this playbook drives them.

1. **Name the milestone** (`m3-<slug>`) and its user-visible outcome in one sentence.
2. **Domain check.** Payments (ECPay) -> run `ecpay-prerequisites`, `ecpay-integration`, `ecpay-checklist` from the `dinxnai` plugin instead of steps 3-5 for that part. Custom domain -> `domain-prerequisites`, `domain-setup`, `domain-checklist`. Not installed -> tell the human to install `dinxnai` and continue with the rest.
3. **Prerequisites.** Run **milestone** to write `docs/milestones/<id>/prerequisites.md`: every account, secret, env var, dashboard setting and external service. The human does the manual items; you never type or commit secrets. Check each item you can check (env var present in Vercel, table exists, DNS resolves) and mark it.
4. **Build.** Follow the `feature` playbook for the code.
5. **Checklist.** Fill `docs/milestones/<id>/checklist.md`: each acceptance item maps to a verify-app journey or a query, run it, record evidence and pass/fail.
6. All items pass -> run **ship**. Any fail -> fix and rerun that item only.

**Reply:** milestone outcome, prerequisites status, checklist table with evidence, what the human still has to do by hand.
