#!/usr/bin/env bash
# Copy dstack project assets into a repo without overwriting anything.
# Usage: init.sh [target-dir] [--dry-run]
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
assets="$here/../assets"

target="."
dry=0
for arg in "$@"; do
  case "$arg" in
    --dry-run) dry=1 ;;
    -h|--help) echo "usage: init.sh [target-dir] [--dry-run]"; exit 0 ;;
    *) target="$arg" ;;
  esac
done

if [ ! -d "$target" ]; then
  echo "error: target '$target' is not a directory" >&2
  exit 1
fi
target="$(cd "$target" && pwd)"

created=()
existing=()

copy() { # copy <asset> <dest-relative>
  local src="$assets/$1" dest="$target/$2"
  if [ -e "$dest" ] || [ -L "$dest" ]; then
    existing+=("$2")
    return
  fi
  if [ "$dry" -eq 0 ]; then
    mkdir -p "$(dirname "$dest")"
    cp "$src" "$dest"
  fi
  created+=("$2")
}

copy AGENTS.md AGENTS.md
copy CLAUDE.md CLAUDE.md
copy ci.yml .github/workflows/ci.yml
copy pull_request_template.md .github/pull_request_template.md
copy ai-issue.yml .github/workflows/ai-issue.yml
copy dstack.yml .dstack.yml
copy issue-bug.yml .github/ISSUE_TEMPLATE/bug.yml
copy issue-feature.yml .github/ISSUE_TEMPLATE/feature.yml
copy eslint.dstack.js eslint.dstack.js
copy tsconfig.dstack.json tsconfig.dstack.json
copy mcp.json .mcp.json

# .gitignore: append missing lines only
gi="$target/.gitignore"
missing=()
while IFS= read -r line; do
  [ -z "$line" ] && continue
  if [ ! -f "$gi" ] || ! grep -qxF -- "$line" "$gi"; then
    missing+=("$line")
  fi
done < "$assets/gitignore.append"
if [ "${#missing[@]}" -gt 0 ]; then
  if [ "$dry" -eq 0 ]; then
    { [ -s "$gi" ] && [ -n "$(tail -c1 "$gi")" ] && echo; printf '%s\n' "${missing[@]}"; } >> "$gi"
  fi
  created+=(".gitignore (+${#missing[@]} lines)")
fi

# Shared project skills: .agents/skills, visible to Claude Code via .claude/skills
if [ ! -d "$target/.agents/skills" ]; then
  [ "$dry" -eq 0 ] && mkdir -p "$target/.agents/skills"
  created+=(".agents/skills/")
fi
if [ ! -e "$target/.claude/skills" ] && [ ! -L "$target/.claude/skills" ]; then
  if [ "$dry" -eq 0 ]; then
    mkdir -p "$target/.claude"
    ln -s ../.agents/skills "$target/.claude/skills"
  fi
  created+=(".claude/skills -> ../.agents/skills")
else
  existing+=(".claude/skills (keep it; link new project skills into it, e.g. verify-app)")
fi

prefix=""
[ "$dry" -eq 1 ] && prefix="[dry-run] "
echo "${prefix}dstack init in $target"
echo
echo "Created:"
if [ "${#created[@]}" -eq 0 ]; then echo "  (nothing)"; else printf '  + %s\n' "${created[@]}"; fi
echo
echo "Already existed (merge by hand, see the init-project skill):"
if [ "${#existing[@]}" -eq 0 ]; then echo "  (nothing)"; else printf '  = %s\n' "${existing[@]}"; fi
echo
echo "Next: add a 'check' script to package.json, merge eslint.dstack.js and tsconfig.dstack.json, fill AGENTS.md."
echo "Issue -> AI PR: add the CLAUDE_CODE_OAUTH_TOKEN secret and the ai-fix label (see .github/workflows/ai-issue.yml), then fill in .dstack.yml."
echo "Browser tests on Vercel previews: copy dstack's skills/init-project/assets/deployed-e2e.yml when you have Playwright tests (docs/testing-layout.md)."
