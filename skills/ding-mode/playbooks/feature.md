# Playbook: feature

You own the design. Shape first, code second, proof last.

1. **Trace** the affected area with **how** (delegate bulk reading to `scout`).
2. **Shape it** with **architect**: zod schemas, table + RLS draft, API request/response types, the caller's usage. If the human asked to approve the design, stop here and wait.
3. **Plan small units.** Each unit ends in a state you can check (types compile, a test passes, a screen renders). Typical order: migration + generated types -> server function -> client API helper -> UI -> feature flag or route.
4. **Build unit by unit.** After each unit run the narrowest check (typecheck, one test file). Commit each unit.
5. **Database changes** follow **stack-supabase** (local migration file, RLS on every new table, regenerate types). Deploy-related changes follow **stack-vercel**.
6. **Verify the feature** with **verify-app** on the real flow, including the unhappy path (empty state, error, unauthorized). Add the feature to the verify-app feature map if it is new.
7. Run the full check command.
8. Contested design or risky area (auth, money, data loss) -> say so; **cross-review** will run adversarial.
9. Run **ship**.

**Reply:** what you built, the shape you chose and the alternative you rejected, proof, open decisions.
