---
name: how
description: "Explain how a part of the codebase actually works, without changing code: entry points, data flow, where state lives, which file owns what. Use for 'how does X work', '這段怎麼運作', 'where should this live', or before changing an unfamiliar area."
---

# how

Read-only. Change no files.

1. **Scope.** Restate what the user wants explained. If ambiguous, state your interpretation and go; they can redirect.
2. **Delegate the reading.** Spawn the `scout` subagent (or an Explore subagent; in Codex, read directly) with this brief:
   > Explore this codebase to explain: <question>. Report entry points, the call path step by step with `file:line`, where state lives (React state, query cache, Supabase tables, env vars), external services touched, and anything surprising. Read-only. Under 400 words.
3. **Confirm the load-bearing claims.** Open the 2-4 lines the explanation depends on most and check them yourself. If the behavior depends on runtime (env, data, RLS), observe it instead of guessing.
4. **Present** for a senior engineer new to this area:
   - one-paragraph summary
   - the flow as a numbered list with `file:line`
   - a small mermaid diagram if more than four parts interact
   - "where to change X" if the user is about to edit
   - what you did not verify

Use **why** for motivation ("why is it like this"), **blast-radius** for "what breaks if I change it".
