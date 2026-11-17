---
name: stack-vercel
description: "House rules for Vercel: env vars per environment, secrets never in VITE_ variables, preview deployments as the verification surface, reading build logs and runtime errors through the Vercel MCP, and never deploying to production without asking. Use whenever a change touches vercel.json, api/ functions, env vars, domains, or a deployment failed."
---

# stack-vercel

## Environment variables

- Three environments: Development (`.env.local`, pulled with `vercel env pull .env.local`), Preview, Production. A new variable must exist in every environment that runs the code; list it in `.env.example` (name only) and in the milestone prerequisites.
- Anything prefixed `VITE_` is bundled into the browser. Only public values (Supabase URL, publishable key, feature flags) may be `VITE_*`. Secrets (service-role key, ECPay HashKey/HashIV, Resend key, LLM keys) are server-only, read in `api/` functions.
- Check presence without printing values: Vercel MCP project env listing, or `vercel env ls`. Never decrypt or echo secret values.

## Functions and routing

- Server code lives in `api/` (Vercel Functions). Validate input with zod at the top of each handler; return typed errors.
- SPA routes need the rewrite in `vercel.json` (`{"source": "/(.*)", "destination": "/index.html"}`), placed after `api` routes so functions still resolve.
- Long work (scraping, LLM batches) does not belong in a request; use a cron (`vercel.json` `crons`) or a queue, and make it idempotent.

## Deployments as evidence

- Every PR gets a preview. After pushing: find it (Vercel MCP `list_deployments` filtered by branch, or the PR bot comment), wait for `READY`.
- Build failed -> read the build log (Vercel MCP deployment events / build logs), fix, push.
- Runtime check -> open the preview, rerun one verify-app journey there, then Vercel MCP `get_runtime_errors` / `get_runtime_logs` for the deployment. New errors block the PR.

## Ask the human first

`vercel --prod`, promoting or rolling back a production deployment, changing production env vars, domains or DNS. Prepare the exact action and its expected effect; the human approves it.
