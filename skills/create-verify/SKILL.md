---
name: create-verify
description: "Generate a project-local verify-app skill that drives this web app like a user (Chrome DevTools MCP or Playwright MCP), with a feature map of journeys and expected results, so every later change can be proven with screenshots and console output. Use for /create-verify, '建立驗證 skill', or when a project has no .agents/skills/verify-app/."
disable-model-invocation: true
---

# create-verify

You are writing a skill for the next agent, who will read it cold in the middle of a task. Every command and selector must be real for this repo. No placeholders survive.

## 1. Interview the repo (ask the human only what you cannot observe)

- **Surface**: web UI (Vite dev server, Vercel preview), API routes, background jobs.
- **Run**: the dev command from `package.json` (`npm run dev`, `pnpm dev`), port, required env (`.env.example`), seed data, how to sign in (test account? magic link? Supabase auth with a test user?).
- **Drive**: Chrome DevTools MCP (`navigate_page`, `take_snapshot`, `click`, `fill`, `take_screenshot`, `list_console_messages`, `list_network_requests`) or Playwright MCP. Check `.mcp.json`; if neither is configured, add `"chrome-devtools": {"command": "npx", "args": ["-y", "chrome-devtools-mcp@latest"]}` under `mcpServers` and tell the human to restart the session.
- **Observe**: screenshots, console errors, network responses, rows via the Supabase MCP (read-only queries), emails in the provider dashboard/logs.
- **Isolate**: can a second dev server run on another port? If not, say so.

If the app does not start as-is, fix that or report exactly why before generating.

## 2. Generate the skill

Create `.agents/skills/verify-app/SKILL.md` using `references/verify-app-template.md` as the shape. Fill every section: Launch (command + ready signal + teardown), Doctor (one read-only check that the instance is worth driving), Sign-in, Drive (real routes, ARIA labels, button text, `data-testid`s), Evidence (what to capture, saved under `.dstack/evidence/<date>-<slug>/`), Cleanup (stop only what you started; never delete evidence).

Make Claude Code see it too: if `.claude/skills` does not exist, create it as a symlink to `../.agents/skills` (`ln -s ../.agents/skills .claude/skills`). If `.claude/skills` already exists as a directory, add a symlink `.claude/skills/verify-app -> ../../.agents/skills/verify-app`.

## 3. Seed the feature map

Create `.agents/skills/verify-app/features/README.md` (index) and one file per top user journey (start with 3-5: sign-in, the core feature, the paid/protected path, settings). Each file has four sections:

- **What it is** (user's point of view)
- **How to reach it** (route, buttons)
- **Drive it** (exact MCP steps)
- **Expected end state** (what is visible, which row/value changes, which console must stay clean) and **Gotchas**

If seed data lacks a precondition, the journey reports a failure with the reason; never weaken it to pass.

## 4. Prove it before handing over

Run the generated skill once end to end: launch, doctor, sign in, drive ONE journey, capture evidence, clean up, confirm the evidence still exists. Fix what failed. A generated skill that never ran is a draft.

## 5. Report

The files created, the journey you proved with its screenshot path, journeys not yet proven, and anything the human must provide (test account, seed script).

Keep the map honest: when a feature changes, the playbooks update its journey file in the same PR.
