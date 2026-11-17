---
name: milestone
description: "Plan and track a product milestone in three files, the same shape as the dinxnai skill sets: prerequisites (accounts, keys, settings the human does by hand) -> build -> checklist (acceptance items verified with evidence). Writes docs/milestones/<id>/. Use for /milestone, '新里程碑', 'm3', or when a feature needs outside setup."
disable-model-invocation: true
---

# milestone

Turns "build milestone m3" into three files the human and any agent can follow. The `milestone` playbook in **ding-mode** drives the build; this skill writes and updates the files.

## 1. Define

Ask for or derive: milestone id (`m<N>-<slug>`), the user-visible outcome in one sentence, and what is explicitly out of scope. Read earlier milestones in `docs/milestones/` to continue numbering and reuse conventions.

## 2. Route domain work

- Payments (ECPay / 綠界) -> the `ecpay-*` set from the `dinxnai` plugin covers prerequisites, build and checklist for that part. Reference it from the files below instead of re-writing it.
- Custom domain / email sender -> the `domain-*` set.
- Not installed -> note "install the dinxnai plugin" as the first prerequisite.

## 3. Write the files

Create `docs/milestones/<id>/` with the templates in `references/`:

- `prerequisites.md`: each account, secret (name only, never the value), env var per environment (Local / Preview / Production), dashboard setting, external service, and who does it. Check every item you can check yourself (env var listed in Vercel, table exists, DNS resolves, MCP reachable) and tick it with the evidence.
- `plan.md`: the architect output (shape) and the ordered build units with their checks.
- `checklist.md`: acceptance items. Each item maps to a verify-app journey, a query or a command, plus an empty Evidence and Result column.

## 4. During and after the build

- Update `checklist.md` with evidence and ✅ / ❌ as items are verified. Never tick from reading code.
- A ❌ gets a one-line cause and fix; rerun only that item after fixing.
- When every item is ✅, the milestone is ready for **ship**. Add new journeys to the verify-app feature map.

## 5. New reusable domain?

If this milestone integrated a service you will reuse in other projects (a new payment provider, an email provider, auth), suggest turning its prerequisites/checklist into a new set in the `dinxnai-skills` repo, following that repo's existing format.
