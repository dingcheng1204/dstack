---
name: dstack-help
description: "Answer questions about dstack itself without starting work: which skill or playbook fits, how to install it in Claude Code or Codex, how the Claude-writes / Codex-reviews loop works, and a ready prompt to type. Use for /dstack-help, 'dstack 怎麼用', 'which dstack skill should I use'."
disable-model-invocation: true
---

# dstack-help

Do not start the task. Find out what the user is trying to do, answer that part, and hand back a prompt they can type.

## Skill map

| Need | Skill | Claude Code | Codex |
|---|---|---|---|
| Any non-trivial task | ding-mode | `/dx:ding-mode <task>` | `$ding-mode <task>` |
| How does X work | how | `/dx:how <question>` | `$how` |
| Why is X like this | why | `/dx:why <target>` | `$why` |
| Design before code | architect | `/dx:architect <change>` | `$architect` |
| Failing test first | tdd | `/dx:tdd` | `$tdd` |
| What could this break | blast-radius | `/dx:blast-radius` | `$blast-radius` |
| Make a verify skill for this app | create-verify | `/dx:create-verify` | `$create-verify` |
| Other-model review | cross-review | `/dx:cross-review` | `$cross-review` |
| Open the PR | ship | `/dx:ship` | `$ship` |
| Stop repeating mistakes | correct | `/dx:correct` | `$correct` |
| Pause / switch tools | handoff | `/dx:handoff` / `/dx:handoff resume` | `$handoff` |
| Decision log | log-decisions | `/dx:log-decisions` | `$log-decisions` |
| Milestone with outside setup | milestone | `/dx:milestone m3-<slug>` | `$milestone` |
| Supabase / Vercel rules | stack-supabase, stack-vercel | load automatically when relevant | same |
| Set up a project | init-project | `/dx:init-project` | `$init-project` |
| Check the setup / why ai-fix failed | doctor | `/dx:doctor` | `$doctor` |
| Better prompt | sharpen | `/dx:sharpen <request>` | `$sharpen` |

Domain sets (separate `dinxnai` plugin): `ecpay-prerequisites` -> `ecpay-integration` -> `ecpay-checklist` (-> `ecpay-go-live`), `domain-prerequisites` -> `domain-setup` -> `domain-checklist`.

## Answering

1. Ask at most one question if the goal is unclear.
2. Name the skill or playbook, in one sentence say why, and give the exact prompt in a code block.
3. For install or setup questions, point to the dstack README sections: "安裝" and "Codex 整合". The README is in the dstack repo at https://github.com/dingcheng1204/dstack.
