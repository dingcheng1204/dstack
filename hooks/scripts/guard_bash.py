#!/usr/bin/env python3
"""PreToolUse guard for Bash commands.

deny (exit 2): destructive commands that are never right for an agent.
ask  (JSON permissionDecision "ask"): irreversible actions the human must approve.

Set DSTACK_GUARD_OFF=1 to disable.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import sys

SEPARATORS = re.compile(r"&&|\|\||;|\||\n")


def segments(command: str) -> list[list[str]]:
    out: list[list[str]] = []
    for part in SEPARATORS.split(command):
        part = part.strip()
        if not part:
            continue
        try:
            tokens = shlex.split(part)
        except ValueError:
            tokens = part.split()
        # drop leading env assignments and common wrappers
        while tokens and (re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tokens[0]) or tokens[0] in {"sudo", "command", "env", "time"}):
            tokens = tokens[1:]
        if tokens:
            out.append(tokens)
    return out


def check_segment(t: list[str]) -> tuple[str, str] | None:
    """Return (decision, reason) or None."""
    cmd = os.path.basename(t[0])
    args = t[1:]

    # npx/bunx/pnpm dlx wrappers: look at the wrapped command
    if cmd in {"npx", "bunx"} and args:
        return check_segment(args)
    if cmd == "pnpm" and len(args) >= 2 and args[0] in {"dlx", "exec"}:
        return check_segment(args[1:])

    if cmd == "git" and args[:1] == ["push"]:
        rest = args[1:]
        lease = any(a.startswith("--force-with-lease") or a.startswith("--force-if-includes") for a in rest)
        force = any(a == "--force" or (a.startswith("-") and not a.startswith("--") and "f" in a[1:]) for a in rest)
        if force and not lease:
            return ("deny", "dstack: plain force-push is blocked. Use --force-with-lease on your own branch, never on main.")
        if any(re.search(r"(^|:)(main|master)$", a) for a in rest if not a.startswith("-")):
            return ("ask", "dstack: pushing directly to main/master. dstack ships through a PR. Approve only if intended.")
        return None

    if cmd == "rm":
        flags = "".join(a[1:] for a in args if a.startswith("-") and not a.startswith("--"))
        recursive = "r" in flags.lower() or "--recursive" in args
        targets = [a for a in args if not a.startswith("-")]
        dangerous = {"/", "~", "~/", "$HOME", "${HOME}", "..", "../", "/*", "~/*", ".git"}
        if recursive and any(x in dangerous for x in targets):
            return ("deny", f"dstack: refusing 'rm -r' on {', '.join(x for x in targets if x in dangerous)}.")
        return None

    if cmd == "supabase":
        joined = " ".join(args)
        if re.search(r"\bdb\s+reset\b", joined) and ("--linked" in args or any(a.startswith("--db-url") for a in args)):
            return ("deny", "dstack: 'supabase db reset' against a remote database is blocked. Reset only the local stack.")
        if re.search(r"\bdb\s+push\b", joined):
            return ("ask", "dstack: 'supabase db push' changes the remote database. The human must approve.")
        if re.search(r"\bfunctions\s+deploy\b", joined):
            return ("ask", "dstack: deploying Supabase edge functions to a remote project. The human must approve.")
        return None

    if cmd == "vercel":
        if "--prod" in args or "--production" in args or (args[:1] and args[0] in {"promote", "rollback"}):
            return ("ask", "dstack: this changes the Vercel production deployment. The human must approve.")
        if args[:2] == ["env", "rm"] or args[:2] == ["env", "add"]:
            return ("ask", "dstack: changing Vercel environment variables. The human must approve.")
        return None

    if cmd == "gh" and args[:2] == ["pr", "merge"]:
        return ("ask", "dstack: merging is the human's call. Approve only if you asked for it.")

    return None


def decide(command: str) -> tuple[str, str] | None:
    worst: tuple[str, str] | None = None
    for seg in segments(command):
        result = check_segment(seg)
        if result is None:
            continue
        if result[0] == "deny":
            return result
        worst = worst or result
    return worst


def main() -> int:
    if os.environ.get("DSTACK_GUARD_OFF") == "1":
        return 0
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    command = str((payload.get("tool_input") or {}).get("command") or "")
    result = decide(command)
    if result is None:
        return 0
    decision, reason = result
    if decision == "deny":
        print(reason, file=sys.stderr)
        return 2
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": reason,
        }
    }))
    return 0


if __name__ == "__main__":
    sys.exit(main())
