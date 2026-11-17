# Playbook: refactor

Structure changes, behavior stays pinned.

1. **Pin behavior first.** Find the tests and verify-app journeys that cover the area. If coverage is thin, add characterization tests that assert today's observable behavior before touching code.
2. **Subtract before you add.** Delete dead code, unused exports and duplicate helpers first, in their own commit.
3. **Move in verifiable steps.** One mechanical change per commit (rename, extract, move, inline). Run typecheck and the pinned tests after each step. Prefer a codemod or script for repeated edits.
4. **Migrate callers and delete the old API in the same PR.** No compatibility shims unless a deployed client still needs them; if so, say which and when it can go.
5. **Verify** with the same tests and journeys as step 1; behavior output must be identical. Run **blast-radius** on anything shared (API helpers, DB types, auth).
6. Run **ship**.

**Reply:** what moved, proof behavior is unchanged (same tests, same journeys), what was deleted.
