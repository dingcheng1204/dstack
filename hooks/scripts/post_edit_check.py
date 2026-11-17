#!/usr/bin/env python3
"""PostToolUse check after a file edit.

- JS/TS files: run the project's own ESLint on the edited file.
- Python files: run ruff if it is installed.
- DSTACK_TSC=1: also run the project's tsc --noEmit (slower).

Problems are fed back to Claude with exit 2 (the edit already happened; Claude
sees stderr and fixes it). Missing tools, config errors and timeouts are ignored
so the hook never blocks work for reasons unrelated to the edit.
Set DSTACK_GUARD_OFF=1 to disable.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

JS_EXT = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}
MAX_OUTPUT = 4000


def project_root(start: Path) -> Path | None:
    for d in [start, *start.parents]:
        if (d / "package.json").is_file():
            return d
    return None


def run(cmd: list[str], cwd: Path, timeout: int) -> tuple[int, str] | None:
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return p.returncode, (p.stdout + p.stderr).strip()


def main() -> int:
    if os.environ.get("DSTACK_GUARD_OFF") == "1":
        return 0
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    raw = (payload.get("tool_input") or {}).get("file_path")
    if not raw:
        return 0
    path = Path(raw)
    if not path.is_absolute():
        path = Path(payload.get("cwd") or os.getcwd()) / path
    if not path.is_file():
        return 0

    problems: list[str] = []

    if path.suffix in JS_EXT:
        root = project_root(path.parent)
        if root is not None:
            eslint = root / "node_modules" / ".bin" / "eslint"
            if eslint.exists():
                r = run([str(eslint), "--no-warn-ignored", str(path)], root, 90)
                # 1 = lint errors found; 2 = config/crash (ignored)
                if r is not None and r[0] == 1 and r[1]:
                    problems.append(f"ESLint found problems in {path.name}:\n{r[1]}")
            tsc = root / "node_modules" / ".bin" / "tsc"
            if os.environ.get("DSTACK_TSC") == "1" and tsc.exists() and path.suffix in {".ts", ".tsx"}:
                r = run([str(tsc), "--noEmit", "-p", str(root)], root, 150)
                if r is not None and r[0] != 0 and r[1]:
                    problems.append(f"tsc --noEmit failed:\n{r[1]}")

    elif path.suffix == ".py" and shutil.which("ruff"):
        r = run(["ruff", "check", str(path)], path.parent, 60)
        if r is not None and r[0] == 1 and r[1]:
            problems.append(f"ruff found problems in {path.name}:\n{r[1]}")

    if problems:
        text = "\n\n".join(problems)
        if len(text) > MAX_OUTPUT:
            text = text[:MAX_OUTPUT] + "\n... (truncated)"
        print("dstack post-edit check:\n" + text + "\nFix these before moving on.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
