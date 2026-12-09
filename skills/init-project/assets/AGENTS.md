# <project name>

<One sentence: what the app does and for whom.>

Read this file before any work. Claude Code reads it through `CLAUDE.md`; Codex reads it directly.

## Stack

<Vite + React + TypeScript (strict) · Tailwind / shadcn · Supabase (Postgres, Auth) · Vercel (static + api/ functions) · <other: AWS Lambda, Resend, ECPay>>

## Commands

| Task | Command |
|---|---|
| Install | `<npm ci>` |
| Dev server | `<npm run dev>` (http://localhost:5173) |
| Everything CI runs | `<npm run check>` |
| Unit tests | `<npm test>` |
| Local database | `supabase start`, then `supabase db reset` |
| Regenerate DB types | `supabase gen types typescript --local > src/lib/database.types.ts` |

## Map

- `src/` browser code. Only public `VITE_*` env vars.
- `src/lib/supabase.ts` the one Supabase client.
- `api/` Vercel functions. Secrets and service-role access live here only.
- `supabase/migrations/` schema changes, one file per change.
- `docs/milestones/` milestone prerequisites, plan, checklist.
- `.agents/skills/` project skills (shared with Claude Code via `.claude/skills`), including `verify-app`.

## Working here (dstack)

- Start non-trivial work with `/dx:ding-mode` (Claude Code) or `$ding-mode` (Codex).
- Claude Code writes, Codex reviews (`cross-review`). The writer never approves its own work.
- "Done" requires: `<npm run check>` passes and the change was observed with `verify-app` (screenshots and console under `.dstack/evidence/`).
- Running low on usage: `handoff`, then continue in the other tool.

## For the AI's browser walk (dstack issue / verify runs)

- Serve the app: `<npm run build && npm run preview -- --port 4173>` (in the background), open `<http://localhost:4173/>`.
- Test hook: `<window.__app.state()>` (read-only) reports `<what>`; e2e specs: `<npx playwright test e2e/<name>.spec.ts>`.
- Slow or animated pages: `<?quality=test>`; slow motion for screenshots of short effects: `<?timescale=0.1>` (the verifier must see a change in a screenshot before it approves).

## Ask the human before

- production deploys, `vercel --prod`, promoting deployments
- `supabase db push` or any change to the remote database, deleting data
- anything touching real payments or payment configuration
- force-pushing shared branches, rewriting `main`

## Judgment rules

- Validate every external input with zod at the boundary (API handlers, webhooks, forms, LLM output).
- Every new table gets RLS policies in the same migration. Intentionally public tables: <none>.
- Webhooks and cron jobs are idempotent (unique external IDs, upserts).
- <project-specific rules>

## Rules and what enforces them

Maintained by the `correct` skill. A rule without enforcement is a candidate for a lint, type or CI check.

| Rule | Enforced by | Added |
|---|---|---|
| No model SDKs, service-role keys or payment secrets in `src/` | ESLint `no-restricted-imports` / `no-restricted-syntax` (`eslint.dstack.js`) | <date> |
| No committed secrets | CI `gitleaks` job | <date> |
| Code compiles, lints, tests pass, builds | CI `check` job | <date> |
| Every public table has RLS | `stack-supabase` RLS query before shipping | <date> |
