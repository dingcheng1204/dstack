# dstack principles

Twelve rules, adapted from pstack's principle skills for a small full-stack stack (Vite/React/TypeScript, Supabase, Vercel). Each entry says when it applies, the rule, and what it looks like in this stack.

## Core

### 1. laziness-protocol
**When:** sizing a diff, tempted to add a layer, helper, or option.
**Rule:** the smallest change that solves the problem. Prefer deleting code to adding it.
**Here:** no new abstraction for one caller. No config flag "for later". Reuse the existing Supabase client and API helper.

### 2. subtract-before-you-add
**When:** before an addition or refactor.
**Rule:** remove dead code, unused deps, stale skills and duplicate validators first, then build on the simpler base.
**Here:** delete the old component before writing its replacement; drop unused shadcn components you are about to touch.

### 3. foundational-thinking
**When:** before writing logic.
**Rule:** choose the core types and data structures first; the code that follows becomes obvious.
**Here:** write the zod schema and the table shape before the component or the function.

### 4. attack-the-premise
**When:** two or more fixes sharing one assumption failed the same check.
**Rule:** write the assumption down and test it directly before a third fix.
**Here:** "the webhook fires" / "RLS lets this user read the row" / "the env var exists in Preview". Test it with a log line or a direct query.

## Architecture

### 5. type-system-discipline
**When:** designing types, signatures, API payloads.
**Rule:** make illegal states unrepresentable; parse external data at the boundary; exhaust union variants.
**Here:** `strict` TypeScript, discriminated unions for status, zod `parse` on every API response, form, webhook body and LLM output. Generated Supabase types, never hand-written row types.

### 6. boundary-discipline
**When:** wiring validation, errors, adapters.
**Rule:** concentrate checks at system edges (HTTP handlers, webhooks, env, DB); keep business logic pure and trusting.
**Here:** validate in the Vercel function / edge function / Lambda handler, then pass typed values inward. Secrets only on the server.

### 7. make-operations-idempotent
**When:** webhooks, cron jobs, retries, migrations, payment callbacks.
**Rule:** running it twice converges to the same end state.
**Here:** upsert by a natural key, unique constraints on external IDs (ECPay `MerchantTradeNo`, email message IDs), `create ... if not exists` in migrations.

## Verification

### 8. prove-it-works
**When:** before saying done.
**Rule:** verify against the real artifact: run the feature, read the stored value, inspect the deployed preview. Not a proxy, not a self-report.
**Here:** **verify-app** in a browser, a real row via the Supabase MCP, a real response from the Vercel preview.

### 9. fix-root-causes
**When:** debugging.
**Rule:** trace the symptom to the first place the system went wrong and fix it there. A guard is a fix only if the state it handles is legitimate.
**Here:** a `?.` that hides an undefined from a wrong query is not a fix; fix the query.

### 10. test-behavior-not-implementation
**When:** writing or keeping a test.
**Rule:** assert what users of the code observe; the test fails when behavior breaks and survives refactors.
**Here:** Testing Library queries by role/label, not component internals; API tests on request/response, not on which helper was called.

## Delegation and meta

### 11. guard-the-context-window
**When:** big searches, long files, repeated reads, logs.
**Rule:** route bulk to a subagent; keep summaries and file pointers in the main thread.
**Here:** the `scout` subagent (Haiku) finds files and summarizes; the main thread reads only what it edits. This also saves Claude Pro usage.

### 12. encode-lessons-in-structure
**When:** you catch yourself writing the same instruction or correction twice.
**Rule:** turn it into a lint rule, a type, a CI step, a hook or a script instead of more text.
**Here:** "never import a provider SDK in `src/`" becomes an ESLint `no-restricted-imports` rule. Run **correct**.
