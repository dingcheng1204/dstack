#!/usr/bin/env python3
"""Read a project's `.dstack.yml` (dstack settings) for the reusable ai-issue workflow and for doctor.

Standard library only, because the workflow runs it before Node or any package is installed. The format is a
small YAML subset, on purpose: flat `key: value` lines, `#` comments, quoted or bare strings, and one block
scalar (`hints: |`) for free text. Anything fancier is an error, so a typo can't silently change behavior.

Precedence for every value: a non-empty workflow input (`--set key=value`) > `.dstack.yml` > default.

CLI (used by the workflow):
  dstack_config.py --config .dstack.yml [--set key=value ...] [--github-output FILE] [--hints-file FILE]
                   [--e2e-workflow-exists yes|no]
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
    "app_kind": "web",  # web | service | cli | desktop | library: how the verifier exercises the change
    "ui_paths": "src app apps components pages public",  # prefixes whose changes need evidence (screenshot rule)
    "install_command": "npm ci",  # installs dependencies in both jobs (pnpm, pip, dotnet restore...)
    "e2e_command": "npm run test:e2e",  # end-to-end tests the verify job runs itself (unless e2e_workflow runs them)
    "e2e_workflow": "",  # e.g. deployed-e2e.yml: a project workflow that already runs the end-to-end tests
    "verify_e2e": "auto",  # auto | always | never: does the verify job run e2e_command itself?
    "run_command": "",  # cli / desktop: how to run the built app for a manual check, e.g. node dist/cli.js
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
    "app_kind": "web, service, cli, desktop or library",
    "ui_paths": "space-separated path prefixes whose changes need evidence",
    "e2e_workflow": "project workflow file that runs the end-to-end tests (verify job then skips them)",
    "verify_e2e": "auto, always or never: whether the verify job runs e2e_command",
    "run_command": "command that runs the built app (cli / desktop)",
    "e2e_command": "end-to-end test command",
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

APP_KINDS = ("web", "service", "cli", "desktop", "library")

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
    if cfg["app_kind"] not in APP_KINDS:
        raise ConfigError(f"app_kind must be one of {', '.join(APP_KINDS)}, not `{cfg['app_kind']}`")
    if cfg["verify_e2e"] not in ("auto", "always", "never"):
        raise ConfigError(f"verify_e2e must be auto, always or never, not `{cfg['verify_e2e']}`")
    if cfg["e2e_workflow"] and not re.fullmatch(r"[A-Za-z0-9._-]+\.ya?ml", cfg["e2e_workflow"]):
        raise ConfigError("e2e_workflow must be a workflow file name in .github/workflows, such as deployed-e2e.yml")
    # run_command goes into the agents' tool allow-list: plain words only, no shell syntax or quotes.
    if cfg["run_command"] and not re.fullmatch(r"[A-Za-z0-9 ._/:=@+,-]+", cfg["run_command"]):
        raise ConfigError("run_command may only hold letters, digits, spaces and . _ / : = @ + , - (no quotes, $, ;, |, &)")


def e2e_mode(cfg: dict[str, str], workflow_exists: bool) -> str:
    """Where the end-to-end tests run for an AI PR: `local` (the verify job), `external` (e2e_workflow) or `off`."""
    if cfg["verify_e2e"] == "always":
        return "local"
    if cfg["verify_e2e"] == "never":
        return "external" if cfg["e2e_workflow"] and workflow_exists else "off"
    return "external" if cfg["e2e_workflow"] and workflow_exists else "local"


def hints_text(cfg: dict[str, str]) -> str:
    parts = []
    kind = cfg["app_kind"]
    serve, url, run = cfg["serve"], cfg["url"], cfg["run_command"]
    if kind == "web" and (serve or url):
        walk = "To walk the app in a browser:"
        if serve:
            walk += f" start `{serve}` in the background,"
        if url:
            walk += f" then open {url}"
        parts.append(walk.rstrip(",") + ".")
    elif kind == "service":
        parts.append("App kind: service (an API, no browser). To check a change by hand:"
                     + (f" start `{serve}` in the background," if serve else "")
                     + (f" then call it with curl at {url}." if url else " then call it with curl.")
                     + " Evidence is the request and the response, pasted as a code block.")
    elif kind == "cli":
        parts.append("App kind: cli (no browser). To check a change by hand, run"
                     + (f" `{run} <arguments>`" if run else " the program")
                     + " for each case and paste the command and its output as a code block.")
    elif kind == "desktop":
        parts.append("App kind: desktop (no browser walk). To check a change by hand, build it and run"
                     + (f" `{run}`" if run else " it")
                     + " where this runner can (a GUI may not open here). Evidence is the command output, the"
                     " project's own UI tests, and screenshots those tests save into $DSTACK_EVIDENCE_DIR.")
    elif kind == "library":
        parts.append("App kind: library (nothing to run by hand). Evidence is tests: name the ones that cover the change.")
    if cfg["slow_motion"] and kind == "web":
        parts.append(f"For short effects add `{cfg['slow_motion']}` to the URL before taking a screenshot.")
    if cfg["e2e_workflow"] and cfg["verify_e2e"] != "always":
        parts.append(f"The full end-to-end suite runs in the project's `{cfg['e2e_workflow']}` workflow, not in the verify"
                     " job. Author: run only the specs that cover your change. Verifier: run none; their result"
                     " reaches the PR as that workflow's own check.")
    parts.append("Any test or tool may save screenshots or logs into $DSTACK_EVIDENCE_DIR; the workflow shows them on the PR.")
    if cfg["hints"]:
        parts.append(cfg["hints"])
    return "\n\n".join(parts)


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
    ap.add_argument("--e2e-workflow-exists", choices=["yes", "no"],
                    help="whether e2e_workflow exists on the base branch; adds e2e_mode=local|external|off to the output")
    a = ap.parse_args(argv)
    overrides = {}
    for item in a.set:
        k, _, v = item.partition("=")
        overrides[k.strip()] = v
    try:
        cfg, unknown = load(Path(a.config), overrides)
        out = _github_output(cfg)
        if a.e2e_workflow_exists:
            out += f"e2e_mode={e2e_mode(cfg, a.e2e_workflow_exists == 'yes')}\n"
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
