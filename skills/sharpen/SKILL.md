---
name: sharpen
description: "Rewrite a short task request into a deeper prompt before sending it: what a top professional would also do, the raw material to start from, the methods and tools, and an outside check that proves the result. Returns the rewritten prompt only; does not do the task. Use for /sharpen or '幫我把 prompt 寫好'."
disable-model-invocation: true
---

# sharpen

Make the task deeper, not bigger. Do not start the task.

1. Read the user's request and, briefly, the repo context it refers to (`AGENTS.md`, the files it names).
2. Answer four questions in a few lines each:
   1. What would a top professional in this area do here that the request does not ask for?
   2. What raw material would they start from instead of what was already digested (logs, real data, the spec, the actual error, the user flow)?
   3. Which specific methods and tools would they use (in this stack: Vitest, verify-app with Chrome DevTools MCP, Supabase advisors, Vercel runtime logs, zod)?
   4. What, other than the agent or the user saying so, would prove the result is right?
3. Rewrite the prompt to ask for exactly that. It should start with `/dx:ding-mode`, state a finish condition that can pass or fail, ask the agent to prototype any choice an experiment can settle, and leave product or preference choices to the user.
4. Return the rewritten prompt in a code block, then one line on what changed. Nothing else.
