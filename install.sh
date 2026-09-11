#!/usr/bin/env bash
# Mirror this repo's skills to the other agent CLIs on this machine.
# Convergent: re-running after a rename or removal prunes the stale entries.
set -euo pipefail
shopt -s nullglob

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd -P)"

# Machine-global config must point at the main checkout: linked worktrees live
# under .worktrees/ (gitignored, prunable) and would leave dangling links.
# --git-common-dir may be relative to the repo, so resolve it from there.
common="$(cd "$SCRIPT_DIR" && cd "$(git rev-parse --git-common-dir)" && pwd -P)"
main_root="$(dirname "$common")"
top="$(cd "$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel)" && pwd -P)"
if [ "$top" != "$main_root" ]; then
  echo "error: refusing to install from linked worktree $top; run $main_root/install.sh" >&2
  exit 1
fi
REPO="$SCRIPT_DIR"

# --- Codex -------------------------------------------------------------------
# Link each skill individually to preserve other installed skills.
# Per-skill (not the whole dir) so ~/.codex/skills/.system stays visible.
CODEX_SKILLS="$HOME/.codex/skills"

names=()
for dir in "$REPO"/skills/*/; do
  [ -f "$dir/SKILL.md" ] || continue
  names+=("$(basename "$dir")")
done
if [ ${#names[@]} -eq 0 ]; then
  echo "error: no skills found under $REPO/skills" >&2
  exit 1
fi

# Validate pi settings before changing any registration.
PI_SETTINGS="$HOME/.pi/agent/settings.json"
if [ -f "$PI_SETTINGS" ] && command -v python3 >/dev/null 2>&1; then
  python3 "$REPO/scripts/update_pi_settings.py" "$PI_SETTINGS" "$REPO" --check
fi
mkdir -p "$CODEX_SKILLS"

# Prune symlinks we previously made whose skill no longer exists (renames).
for link in "$CODEX_SKILLS"/*; do
  [ -L "$link" ] || continue
  case "$(readlink "$link")" in
    "$REPO"/skills/*) ;;
    *) continue ;;
  esac
  name="$(basename "$link")"
  still_present=0
  for current in "${names[@]}"; do
    if [ "$current" = "$name" ]; then still_present=1; fi
  done
  [ "$still_present" -eq 0 ] || continue
  rm "$link"
  echo "codex: pruned stale link $name"
done

linked=0
skipped=0
for dir in "$REPO"/skills/*/; do
  [ -f "$dir/SKILL.md" ] || continue
  dir="${dir%/}"
  name="$(basename "$dir")"
  target="$CODEX_SKILLS/$name"
  if [ -e "$target" ] && [ ! -L "$target" ]; then
    echo "warning: $target already exists and is not a symlink; skipping" >&2
    skipped=$((skipped + 1))
    continue
  fi
  if [ -L "$target" ]; then
    case "$(readlink "$target")" in
      "$REPO"/skills/*) ;;
      *)
        echo "warning: $target links to another source; skipping" >&2
        skipped=$((skipped + 1))
        continue
        ;;
    esac
  fi
  ln -sfn "$dir" "$target"
  linked=$((linked + 1))
done
echo "codex: linked $linked skill(s) into $CODEX_SKILLS"

# --- pi ----------------------------------------------------------------------
# Point pi's skills list at the repo instead of the stale plugin cache snapshot.
if [ ! -f "$PI_SETTINGS" ]; then
  echo "pi: $PI_SETTINGS not found; skipping"
elif ! command -v python3 >/dev/null 2>&1; then
  echo "pi: python3 not found; skipping $PI_SETTINGS" >&2
else
  python3 "$REPO/scripts/update_pi_settings.py" "$PI_SETTINGS" "$REPO"
fi

# --- Claude ------------------------------------------------------------------
# Nothing to link: the plugin loads via .claude-plugin/marketplace.json.
# Not symlinking the plugin cache on purpose — a marketplace re-install
# silently clobbers it.
echo "claude: no linking needed; run '/plugin marketplace update chun-claude' if the cache is stale"

[ "$skipped" -eq 0 ] || exit 1
