#!/usr/bin/env python3
"""Read a project's `.dstack.yml` (dstack settings) for the reusable ai-issue workflow and for doctor.

Standard library only, because the workflow runs it before Node or any package is installed. The format is a
small YAML subset, on purpose: flat `key: value` lines, `#` comments, quoted or bare strings, and one block
scalar (`hints: |`) for free text. Anything fancier is an error, so a typo can't silently change behavior.

Precedence for every value: a non-empty workflow input (`--set key=value`) > `.dstack.yml` > default.

CLI (used by the workflow):
  dstack_config.py --config .dstack.yml [--set key=value ...] [--github-output FILE] [--hints-file FILE]
Exit codes: 0 ok (unknown keys only warn), 2 the file can't be parsed.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

DEFAULTS: dict[str, str] = {
    "node_version": "22",  # ignored when node_version_file is set
    "node_version_file": "",
    "ui_paths": "src app apps components pages public",  # prefixes that count as visible (screenshot rule)
    "install_command": "npm ci",  # installs dependencies in both jobs (pnpm, pip, dotnet restore...)
    "e2e_command": "npm run test:e2e",  # browser tests the verify job runs itself
    "serve": "",  # how to serve the app for a browser walk, e.g. npm run build && npm run preview -- --port 4173
    "url": "",  # what to open once served, e.g. http://localhost:4173/?quality=test
    "slow_motion": "",  # appended to the URL to catch short effects, e.g. &timescale=0.1
    "author_model": "",  # empty = the action's default model
    "verify_model": "",
    "hints": "",  # free text for both agents (prefer AGENTS.md)
    "tracker": "github",  # where tickets live: github (issues) or jira
    "jira_base_url": "",  # https://your-site.atlassian.net (tracker: jira)
    "jira_project": "",  # Jira project key such as PROJ; tickets of other projects are refused
}
DESCRIPTIONS = {
    "node_version": "Node.js version when node_version_file is empty",
    "node_version_file": "file with the Node.js version, such as .nvmrc",
    "install_command": "command that installs dependencies",
    "ui_paths": "space-separated path prefixes that count as visible",
    "e2e_command": "browser-test command the verify job runs",
    "serve": "command that serves the app for the AI's browser walk",
    "url": "page to open after serving",
    "slow_motion": "URL suffix that slows the app down for screenshots",
    "author_model": "model for the author agent",
    "verify_model": "model for the verifier agent",
    "hints": "extra instructions for both agents",
    "tracker": "ticket tracker: github or jira",
    "jira_base_url": "Jira site, such as https://your-site.atlassian.net",
    "jira_project": "Jira project key, such as PROJ",
}

_KEY = re.compile(r"^([a-z_][a-z0-9_]*):(?:\s+(.*))?$")


class ConfigError(ValueError):
    pass


def _scalar(raw: str, lineno: int) -> str:
    v = raw.strip()
    if v.startswith("#"):
        return ""
    if v[:1] in ("'", '"'):
        q = v[0]
        end = v.find(q, 1)
        if end == -1:
            raise ConfigError(f"line {lineno}: unclosed {q} quote")
        rest = v[end + 1 :].strip()
        if rest and not rest.startswith("#"):
            raise ConfigError(f"line {lineno}: text after the closing quote")
        return v[1:end]
    # bare: drop a trailing comment (" #")
    return re.split(r"\s+#", v, maxsplit=1)[0].strip()


def parse(text: str) -> tuple[dict[str, str], list[str]]:
    """Returns (values, unknown_keys). Raises ConfigError on anything outside the supported subset."""
    values: dict[str, str] = {}
    unknown: list[str] = []
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        lineno = i + 1
        i += 1
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line[0] in " \t":
            raise ConfigError(f"line {lineno}: unexpected indentation (only `key: value` at the top level)")
        m = _KEY.match(line)
        if not m:
            raise ConfigError(f"line {lineno}: expected `key: value`")
        key, raw = m.group(1), m.group(2) or ""
        if key in values:
            raise ConfigError(f"line {lineno}: `{key}` is set twice")
        if raw.strip() in ("|", "|-", ">", ">-"):
            folded = raw.strip().startswith(">")
            block: list[str] = []
            while i < len(lines) and (not lines[i].strip() or lines[i][:1] in " \t"):
                block.append(lines[i])
                i += 1
            indents = [len(b) - len(b.lstrip()) for b in block if b.strip()]
            cut = min(indents) if indents else 0
            body = [b[cut:].rstrip() for b in block]
            while body and not body[-1]:
                body.pop()
            value = " ".join(x for x in body if x) if folded else "\n".join(body)
        else:
            if raw.strip()[:1] in ("[", "{", "&", "*", "!"):
                raise ConfigError(f"line {lineno}: lists, maps and anchors are not supported; use a plain string")
            value = _scalar(raw, lineno)
        values[key] = value
        if key not in DEFAULTS:
            unknown.append(key)
    return values, unknown


def resolve(config: dict[str, str], overrides: dict[str, str]) -> dict[str, str]:
    out = dict(DEFAULTS)
    for k, v in config.items():
        if k in DEFAULTS:
            out[k] = v
    for k, v in overrides.items():
        if k in DEFAULTS and v.strip():
            out[k] = v
    if out["node_version_file"]:
        out["node_version"] = ""
    return out


def validate(cfg: dict[str, str]) -> None:
    """Values that would make the workflow do the wrong thing. Raises ConfigError."""
    if cfg["tracker"] not in ("github", "jira"):
        raise ConfigError(f"tracker must be github or jira, not `{cfg['tracker']}`")
    if cfg["jira_project"] and not re.fullmatch(r"[A-Z][A-Z0-9_]{0,19}", cfg["jira_project"]):
        raise ConfigError(f"jira_project must be a project key such as PROJ, not `{cfg['jira_project']}`")
    if cfg["jira_base_url"] and not re.fullmatch(r"https://[A-Za-z0-9.-]+(:[0-9]+)?(/[A-Za-z0-9._~/-]*)?", cfg["jira_base_url"]):
        raise ConfigError("jira_base_url must be an https:// URL such as https://your-site.atlassian.net")
    if cfg["tracker"] == "jira" and not cfg["jira_base_url"]:
        raise ConfigError("tracker: jira needs jira_base_url")


def hints_text(cfg: dict[str, str]) -> str:
    parts = []
    if cfg["serve"] or cfg["url"]:
        walk = "To walk the app in a browser:"
        if cfg["serve"]:
            walk += f" start `{cfg['serve']}` in the background,"
        if cfg["url"]:
            walk += f" then open {cfg['url']}"
        parts.append(walk.rstrip(",") + ".")
    if cfg["slow_motion"]:
        parts.append(f"For short effects add `{cfg['slow_motion']}` to the URL before taking a screenshot.")
    if cfg["hints"]:
        parts.append(cfg["hints"])
    return "\n\n".join(parts) if parts else "(none)"


def load(path: Path, overrides: dict[str, str] | None = None) -> tuple[dict[str, str], list[str]]:
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    values, unknown = parse(text)
    cfg = resolve(values, overrides or {})
    validate(cfg)
    return cfg, unknown


def _github_output(cfg: dict[str, str]) -> str:
    lines = []
    for k, v in cfg.items():
        if k == "hints":
            continue  # free text goes through --hints-file
        if "\n" in v:
            raise ConfigError(f"`{k}` must be one line")
        lines.append(f"{k}={v}")
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config", default=".dstack.yml")
    ap.add_argument("--set", action="append", default=[], metavar="KEY=VALUE")
    ap.add_argument("--github-output")
    ap.add_argument("--hints-file")
    a = ap.parse_args(argv)
    overrides = {}
    for item in a.set:
        k, _, v = item.partition("=")
        overrides[k.strip()] = v
    try:
        cfg, unknown = load(Path(a.config), overrides)
        out = _github_output(cfg)
    except ConfigError as e:
        print(f"::error file={a.config}::{e}", file=sys.stderr)
        return 2
    for k in unknown:
        print(f"::warning file={a.config}::unknown key `{k}` (known: {', '.join(DEFAULTS)})", file=sys.stderr)
    if a.github_output:
        with open(a.github_output, "a", encoding="utf-8") as f:
            f.write(out)
    else:
        sys.stdout.write(out)
    if a.hints_file:
        Path(a.hints_file).write_text(hints_text(cfg) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
