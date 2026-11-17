#!/usr/bin/env python3
"""PreToolUse guard for file edits.

Blocks edits to real env files (.env, .env.local, .env.production, ...) and to
anything inside .git/. Templates such as .env.example stay editable.

Exit 2 blocks the tool call and shows stderr to Claude.
Set DSTACK_GUARD_OFF=1 to disable.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import PurePath

ALLOWED_ENV_TEMPLATES = {".env.example", ".env.sample", ".env.template", ".env.dist"}


def blocked_reason(file_path: str) -> str | None:
    if not file_path:
        return None
    parts = PurePath(file_path).parts
    name = parts[-1] if parts else ""
    if ".git" in parts[:-1]:
        return f"dstack: refusing to edit {file_path} inside .git/."
    if name in ALLOWED_ENV_TEMPLATES:
        return None
    if name == ".env" or name.startswith(".env."):
        return (
            f"dstack: refusing to edit {file_path}. Env files hold secrets and are edited by the human. "
            "Add the variable NAME to .env.example and tell the human which value to set where "
            "(.env.local, Vercel Preview/Production)."
        )
    return None


def main() -> int:
    if os.environ.get("DSTACK_GUARD_OFF") == "1":
        return 0
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    tool_input = payload.get("tool_input") or {}
    path = tool_input.get("file_path") or tool_input.get("notebook_path") or ""
    reason = blocked_reason(str(path))
    if reason:
        print(reason, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
