# <id>: checklist

Verified on: <local / preview URL / production>, <date>

| # | Acceptance item | How to verify | Evidence | Result |
|---|---|---|---|---|
| 1 | <user can do X> | verify-app `features/<file>.md` | <screenshot path> | ☐ |
| 2 | <row Y is written once, even on retry> | <SQL query> | <result> | ☐ |
| 3 | <email Z arrives> | <provider log / inbox> | <message id> | ☐ |
| 4 | <unauthorized user cannot see Y> | verify-app as second user + RLS query | | ☐ |

Result: ✅ pass, ❌ fail (add cause and fix below), ⏭ not applicable (say why).

## Failures

- #<n>: <cause> -> <fix>, rerun on <date>: <result>
