---
name: architect
description: "Settle the shape before code: zod schemas, Supabase tables and RLS, API request/response types, module boundaries and the caller's usage. Sketches two options and picks one. Use for /architect, 'design this first', '先設計', or any change that crosses a module, API, or database boundary."
disable-model-invocation: true
---

# architect

Output is a design, not an implementation. Write code only after the human (or the calling playbook) says go.

## 1. Trace

List every system the change touches: UI routes/components, client API helpers, server functions (Vercel, Supabase Edge, Lambda), tables, external services, env vars. Use **how** if the area is unfamiliar.

## 2. Sketch two shapes

For each option write, as code blocks:

- **Data**: zod schemas for inputs/outputs; the table (columns, types, constraints, unique keys) and its RLS policies in SQL.
- **API contract**: endpoint or function name, request and response types, error cases as a discriminated union.
- **Caller's usage**: 5-15 lines showing how a component or job calls it.
- **Module placement**: which files are new or changed.

The two options must differ in a real way (where state lives, sync vs async, one table vs two, client vs server work), not in naming.

## 3. Pick

Choose the option where:

- each piece of state has exactly one owner
- each task has one supported way to do it
- callers need to know the least
- secrets and service-role access stay on the server
- retries and webhooks are idempotent (unique keys, upserts)

Say in two sentences why the other lost.

## 4. Hand off

Write the chosen design to `docs/design/<slug>.md` when the change spans several PRs; otherwise keep it in the reply. List the implementation units in order (migration + types -> server -> client helper -> UI), each with its check.

Stay in the loop: if implementation forces a workaround twice, stop and redesign instead of patching.
