#!/usr/bin/env python3
"""Lint every SKILL.md and agent file in this repo (standard library only).

Checks:
- frontmatter exists, `name` equals the folder name, kebab-case, <= 64 chars
- `description` exists and is <= 1024 characters
- SKILL.md body is <= 160 lines (keep skills short; details go in references/)
- relative links and backticked paths to references/, playbooks/, scripts/, assets/ resolve
- plugin.json, marketplace.json and hooks.json are valid JSON with required keys
- agents/*.md have name and description
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAX_BODY_LINES = 160
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
LOCAL_REF_RE = re.compile(r"(?:\]\(|`)((?:references|playbooks|scripts|assets)/[A-Za-z0-9_./-]+)")


def parse_frontmatter(text: str) -> tuple[dict[str, str], str] | None:
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---\n", 4)
    if end == -1:
        return None
    meta: dict[str, str] = {}
    for line in text[4:end].splitlines():
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if m:
            value = m.group(2).strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            meta[m.group(1)] = value
    return meta, text[end + 5:]


def check_skill(skill_dir: Path, errors: list[str]) -> None:
    f = skill_dir / "SKILL.md"
    rel = f.relative_to(ROOT)
    parsed = parse_frontmatter(f.read_text(encoding="utf-8"))
    if parsed is None:
        errors.append(f"{rel}: missing or malformed frontmatter")
        return
    meta, body = parsed
    name = meta.get("name", "")
    if name != skill_dir.name:
        errors.append(f"{rel}: name '{name}' must equal folder '{skill_dir.name}'")
    if not NAME_RE.match(name) or len(name) > 64:
        errors.append(f"{rel}: name '{name}' must be kebab-case and <= 64 chars")
    desc = meta.get("description", "")
    if not desc:
        errors.append(f"{rel}: description is required")
    elif len(desc) > 1024:
        errors.append(f"{rel}: description is {len(desc)} chars (max 1024)")
    lines = body.count("\n")
    if lines > MAX_BODY_LINES:
        errors.append(f"{rel}: body has {lines} lines (max {MAX_BODY_LINES}); move detail to references/")
    for md in sorted(set(skill_dir.glob("**/*.md"))):
        for ref in LOCAL_REF_RE.findall(md.read_text(encoding="utf-8")):
            ref = ref.rstrip(".,)")
            base = skill_dir if md == f or md.parent == skill_dir else md.parent
            if not (skill_dir / ref).exists() and not (base / ref).exists():
                errors.append(f"{md.relative_to(ROOT)}: reference '{ref}' does not exist")


def check_json(errors: list[str]) -> None:
    def load(path: Path):
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as e:
            errors.append(f"{path.relative_to(ROOT)}: {e}")
            return None

    plugin = load(ROOT / ".claude-plugin" / "plugin.json")
    if plugin is not None:
        for key in ("name", "version", "description"):
            if key not in plugin:
                errors.append(f".claude-plugin/plugin.json: missing '{key}'")
    market = load(ROOT / ".claude-plugin" / "marketplace.json")
    if market is not None:
        for key in ("name", "owner", "plugins"):
            if key not in market:
                errors.append(f".claude-plugin/marketplace.json: missing '{key}'")
        names = [p.get("name") for p in market.get("plugins", [])]
        if plugin is not None and plugin.get("name") not in names:
            errors.append("marketplace.json does not list this repo's plugin")
    hooks = load(ROOT / "hooks" / "hooks.json")
    if hooks is not None:
        for event, groups in hooks.get("hooks", {}).items():
            for g in groups:
                for h in g.get("hooks", []):
                    m = re.search(r"\$\{CLAUDE_PLUGIN_ROOT\}/([^\"\s]+)", h.get("command", ""))
                    if m and not (ROOT / m.group(1)).exists():
                        errors.append(f"hooks.json ({event}): script {m.group(1)} does not exist")


def check_agents(errors: list[str]) -> None:
    for f in sorted((ROOT / "agents").glob("*.md")):
        parsed = parse_frontmatter(f.read_text(encoding="utf-8"))
        if parsed is None or not parsed[0].get("name") or not parsed[0].get("description"):
            errors.append(f"{f.relative_to(ROOT)}: agent needs name and description frontmatter")
        elif parsed[0]["name"] != f.stem:
            errors.append(f"{f.relative_to(ROOT)}: name must equal file name '{f.stem}'")


def main() -> int:
    errors: list[str] = []
    skills = sorted(p for p in (ROOT / "skills").iterdir() if p.is_dir())
    for d in skills:
        if not (d / "SKILL.md").exists():
            errors.append(f"skills/{d.name}: missing SKILL.md")
            continue
        check_skill(d, errors)
    check_json(errors)
    check_agents(errors)
    if errors:
        print("\n".join(errors))
        print(f"\n{len(errors)} problem(s)")
        return 1
    print(f"OK: {len(skills)} skills, agents and manifests valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())
