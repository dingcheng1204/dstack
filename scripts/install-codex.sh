#!/usr/bin/env bash
# Make dstack (and optionally dinxnai-skills) skills visible to Codex CLI by
# symlinking each skill folder into ~/.agents/skills (Codex's user skill dir).
#
# Usage:
#   scripts/install-codex.sh                       # dstack skills only
#   scripts/install-codex.sh --dinxnai ../dinxnai-skills
#   scripts/install-codex.sh --agents-md           # also add a dstack note to ~/.codex/AGENTS.md
#   scripts/install-codex.sh --dest <dir>          # another skills dir
#   scripts/install-codex.sh --uninstall           # remove links that point into these repos
set -euo pipefail

repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
dest="${HOME}/.agents/skills"
dinxnai=""
agents_md=0
uninstall=0

while [ "$#" -gt 0 ]; do
  case "$1" in
    --dinxnai) dinxnai="$2"; shift 2 ;;
    --dest) dest="$2"; shift 2 ;;
    --agents-md) agents_md=1; shift ;;
    --uninstall) uninstall=1; shift ;;
    -h|--help) sed -n '2,12p' "$0"; exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 64 ;;
  esac
done

# Default: a sibling checkout of dinxnai-skills, if present.
if [ -z "$dinxnai" ] && [ -d "$repo/../dinxnai-skills/skills" ]; then
  dinxnai="$repo/../dinxnai-skills"
fi

sources=("$repo/skills")
if [ -n "$dinxnai" ]; then
  if [ ! -d "$dinxnai/skills" ]; then
    echo "error: $dinxnai has no skills/ folder" >&2
    exit 1
  fi
  sources+=("$(cd "$dinxnai" && pwd)/skills")
fi

mkdir -p "$dest"
linked=0; skipped=0; removed=0

for src in "${sources[@]}"; do
  for skill in "$src"/*/; do
    skill="${skill%/}"
    [ -f "$skill/SKILL.md" ] || continue
    name="$(basename "$skill")"
    target="$dest/$name"
    if [ "$uninstall" -eq 1 ]; then
      if [ -L "$target" ] && [ "$(readlink "$target")" = "$skill" ]; then
        rm "$target"; removed=$((removed + 1))
      fi
      continue
    fi
    if [ -L "$target" ]; then
      rm "$target"
    elif [ -e "$target" ]; then
      echo "skip: $target exists and is not a symlink (remove it to let dstack manage it)"
      skipped=$((skipped + 1))
      continue
    fi
    ln -s "$skill" "$target"
    linked=$((linked + 1))
  done
done

if [ "$uninstall" -eq 1 ]; then
  echo "Removed $removed skill links from $dest"
  exit 0
fi

echo "Linked $linked skills into $dest ($skipped skipped)"
[ -z "$dinxnai" ] && echo "Tip: pass --dinxnai <path-to-dinxnai-skills> to also link the ECPay / domain skills."

if [ "$agents_md" -eq 1 ]; then
  codex_md="${CODEX_HOME:-$HOME/.codex}/AGENTS.md"
  mkdir -p "$(dirname "$codex_md")"
  if [ -f "$codex_md" ] && grep -q '<!-- dstack -->' "$codex_md"; then
    echo "$codex_md already has the dstack section"
  else
    cat >> "$codex_md" <<'EOF'

<!-- dstack -->
## dstack
- Skills from dstack are installed in ~/.agents/skills. For non-trivial coding work, use the ding-mode skill ($ding-mode) and follow its playbooks.
- When a repo has HANDOFF.md and the user asks to continue, use the handoff skill in resume mode.
- When reviewing work another model wrote, use the cross-review skill's rules: only keep findings you can reproduce, cite file:line.
- Never deploy to production, push to a remote database, or merge PRs without the user's approval.
<!-- /dstack -->
EOF
    echo "Added dstack section to $codex_md"
  fi
fi
echo "Restart Codex to pick up new skills."
