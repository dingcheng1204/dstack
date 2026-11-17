# <id>: plan

## Shape

<architect output: zod schemas, tables + RLS, API contracts, caller usage.>

## Build units

| # | Unit | Check | Status |
|---|---|---|---|
| 1 | Migration + regenerated types | `supabase db reset` locally, typecheck | ☐ |
| 2 | Server function | unit test / curl | ☐ |
| 3 | Client API helper | typecheck + test | ☐ |
| 4 | UI | verify-app journey | ☐ |

## Out of scope

- <...>
