---
name: why
description: "Find out why code is the way it is from the record, not by guessing: git history, PR discussions, issues, and Notion notes. Use for 'why is this like this', '為什麼這樣寫', before deleting a guard or workaround, or when a regression needs its origin."
---

# why

Answer from the record. Change no files.

1. **Locate the target**: the lines, function or config in question.
2. **Walk the history:**
   - `git log -L <start>,<end>:<file>` or `git log -S '<string>' --oneline` to find the commits that introduced and changed it.
   - `git show <sha>` for each relevant commit; read the message and the surrounding diff.
   - `gh pr list --search <sha> --state all` then `gh pr view <n> --comments` for the PR discussion.
   - Linked issues, `docs/`, `decisions.tsv`, `docs/milestones/`.
   - If the Notion MCP is connected, search Notion for the feature or milestone name.
3. **Shallow clone?** If history is cut off (`git rev-parse --is-shallow-repository` prints `true`), fetch more with `git fetch --depth=500` before concluding the record is empty.
4. **Answer:**
   - the reason, quoting what the authors wrote, with links or hashes
   - your inferences, labeled as inferred
   - what the record does not say
   - verdict for the user's intent: "safe to remove", "keep: it guards X", or "unknown: test Y first"

If the record is thin and the decision matters, suggest the cheapest experiment that would settle it.
