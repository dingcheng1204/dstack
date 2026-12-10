---
name: doctor
description: "Check that a project is set up for dstack's issue -> AI PR flow, from the developer's machine: workflow file and the dstack version it pins, workflow on the default branch, ai-fix label, Claude and DSTACK_READ_TOKEN secrets (by name only), Jira settings and secrets when .dstack.yml has tracker: jira, and whether the last AI run failed. Prints the exact fix for each gap. Use for /doctor, 'dstack doctor', '檢查 dstack 設定', 'why did ai-fix not run', or after init-project."
disable-model-invocation: true
---

# doctor

Check a project's dstack setup and walk the user through each fix. Read-only except for steps the user agrees to.

## Steps

1. From the project's root run `python3 scripts/doctor.py` (path relative to this skill's folder). It needs an authenticated `gh` (`gh auth status`).
2. Show the result as a short checklist: `OK`, `FIX` (must do), `WARN` (should do).
3. For each `FIX`, in order:
   - Something you can do safely (create the label, add a missing workflow line on a branch): offer it, do it after a yes.
   - Something only the user can do (create a token, install the GitHub App, merge a PR): give the exact link and the fields to set, and wait.
4. Run the script again until nothing is left to fix. Paste the final output.

## Secrets

- Never ask the user to paste a token into the chat, and never print a secret value.
- To store one, tell the user to run `gh secret set <NAME> -R <owner/repo>` in their own terminal: it reads the value without echoing it.
- The script checks secrets by name only. It cannot see whether a token is valid or still unexpired: if the names are right and runs still fail, read the failed run's log.

## What the script cannot see

- Whether the Claude GitHub App is installed (a user token cannot read that). It infers it from the last AI run; with no run yet, ask the user to check https://github.com/settings/installations.
- Project-specific secrets such as a Vercel env var for an intake function. Check those with the project's own docs.
