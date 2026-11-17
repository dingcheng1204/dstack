# Playbook: investigation

Read-only. Answer a question with citations. Change no files.

1. Restate the question and what a complete answer must contain.
2. Decide the kind: "how does it work" -> **how**; "why is it like this" -> **why**; "is it safe to change" -> **blast-radius**. Several kinds -> run each.
3. Delegate bulk reading to the `scout` subagent with exact questions. Read yourself only the lines you will cite.
4. If the answer depends on runtime behavior, observe it (run the code, query the DB read-only, open the page) instead of reasoning about it.
5. Write the answer: the direct answer first, then evidence as `file:line`, commit hashes, or command output. Mark inferences as inferred.
6. List what the record does not answer, and the cheapest way to find out.

**Reply:** answer, evidence, open questions. No PR.
