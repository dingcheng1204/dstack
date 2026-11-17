---
name: verify-app
description: "Drive <APP NAME> like a user to prove behavior: start the dev server (or open a Vercel preview), sign in, run journeys from the feature map with Chrome DevTools MCP, and capture screenshots, console and network evidence. Use before saying a UI or API change is done, for /verify-app, or '驗證畫面'."
---

# verify-app: <APP NAME>

## Launch

```bash
<exact dev command, e.g. npm run dev -- --port 5173>
```

Ready when: <log line, e.g. "Local: http://localhost:5173/">. Preview instead: <how to find the Vercel preview URL, e.g. `gh pr checks` or the Vercel MCP `list_deployments`>.

Teardown: stop the process you started (keep its PID from launch). Never `pkill node`.

## Doctor

One read-only check before driving:

- `curl -s -o /dev/null -w '%{http_code}' <url>` returns 200
- <any health endpoint or Supabase connectivity check>

## Sign-in

<Test account source (env var names, never values), magic-link handling, or how to create a test user in the local/stage Supabase project.>

## Drive

Use Chrome DevTools MCP:

1. `navigate_page` to `<url>/<route>`
2. `take_snapshot` and find elements by role/label/text, e.g. button "<label>"
3. `click` / `fill` using the snapshot's element uid
4. `wait_for` the expected text

Journeys live in `features/`. Pick the files whose feature the change touches.

## Evidence

Save under `.dstack/evidence/<YYYY-MM-DD>-<slug>/`:

- `before.png` / `after.png` (`take_screenshot`)
- `console.txt` (`list_console_messages`; must contain no errors unless expected)
- `network.txt` for API changes (`list_network_requests`, status codes)
- DB proof for data changes: the read-only query and its result

Proof standard: the real user path, not test-only endpoints; capture the action and the resulting state; verify side effects (rows, emails) alongside the screen.

## Cleanup

Stop servers you started. Remove scratch data you created in non-production databases. Keep `.dstack/evidence/`.

## Gotchas

<Ports, auth redirects to production URLs, rate limits, feature flags.>
