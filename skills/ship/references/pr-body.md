## Why

<The goal in one or two sentences. Link the issue or milestone.>

## What changed

- <user-visible change>
- <notable internal change>

## Evidence

| Check | Result |
|---|---|
| `npm run check` | <pass, with the last lines of output> |
| verify-app | <journeys run, screenshot paths under .dstack/evidence/...> |
| Preview | <Vercel preview URL, journey re-run there> |
| DB / side effects | <query + result, or n/a> |

## Review

Reviewer: <Codex standard | Codex adversarial | same-family (Codex unavailable)> on <short SHA>

| Finding | Reproduced? | Action |
|---|---|---|

## Blast radius

<Table from blast-radius, or "n/a: change is local to <file>".>

## Risks and follow-ups

- <what could still go wrong, how to roll back>
- <follow-up issues>

## Needs the human

- <decisions, manual setup, production deploy, remote migration>
