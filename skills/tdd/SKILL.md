---
name: tdd
description: "Fix a bug by writing a focused failing test first (Vitest / Testing Library / pytest), confirming it fails for the right reason, then fixing. Use only when asked for TDD or a regression test, or when the bug has an obvious cheap local test path. Skip when the test would be expensive or vague."
---

# tdd

Make the broken behavior executable before touching production code.

## When to skip

Skip and say so when the test would need broad harness setup, a live third-party service, production-only data, brittle mocks, timing hacks, or large fixture churn. Use the closest real check instead: a script, a verify-app journey, a curl against the preview. **No new test is better than a bad test.** A bad test mostly tests mocks, mirrors the implementation, or would be deleted right after.

## Steps

1. **Understand**: intended behavior, current behavior, the smallest observable reproduction.
2. **Pick the narrowest existing test style** for that code path: `*.test.ts(x)` next to the file with Vitest; Testing Library queries by role/label for components; request/response tests for API handlers; pytest for Python workers and Lambdas.
3. **Write one failing test** that would have caught the bug. It asserts intended behavior from the user's side, not internal calls.
4. **Run it and read the failure.** It must fail for the bug's reason. Wrong reason -> fix the test first.
5. **Fix** with the smallest production change.
6. **Run it again** (passes), then the file's suite, then the project's check command.
7. **Commit** the test first, the fix second, so history shows red then green.

## Guardrails

- Never change a test to match wrong behavior.
- Never delete or `.skip` a failing test to get green; report it.
- Mock only at real boundaries (network, Supabase client, time), never the unit under test.
