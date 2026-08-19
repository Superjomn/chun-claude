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
# ~/.codex/skills is not configurable, so link each skill in individually.
# Per-skill (not the whole dir) so ~/.codex/skills/.system stays visible.
CODEX_SKILLS="$HOME/.codex/skills"
mkdir -p "$CODEX_SKILLS"

names=()
for dir in "$REPO"/skills/*/; do
  names+=("$(basename "$dir")")
done
if [ ${#names[@]} -eq 0 ]; then
  echo "error: no skills found under $REPO/skills" >&2
  exit 1
fi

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
  dir="${dir%/}"
  name="$(basename "$dir")"
  target="$CODEX_SKILLS/$name"
  if [ -e "$target" ] && [ ! -L "$target" ]; then
    echo "warning: $target already exists and is not a symlink; skipping" >&2
    skipped=$((skipped + 1))
    continue
  fi
  ln -sfn "$dir" "$target"
  linked=$((linked + 1))
done
echo "codex: linked $linked skill(s) into $CODEX_SKILLS"

# --- pi ----------------------------------------------------------------------
# Point pi's skills list at the repo instead of the stale plugin cache snapshot.
PI_SETTINGS="$HOME/.pi/agent/settings.json"
if [ ! -f "$PI_SETTINGS" ]; then
  echo "pi: $PI_SETTINGS not found; skipping"
elif ! command -v python3 >/dev/null 2>&1; then
  echo "pi: python3 not found; skipping $PI_SETTINGS" >&2
else
  REPO="$REPO" PI_SETTINGS="$PI_SETTINGS" python3 -c '
import json, os, shutil, sys

path = os.environ["PI_SETTINGS"]
repo_skills = os.path.join(os.environ["REPO"], "skills")

try:
    with open(path) as f:
        settings = json.load(f)
except ValueError as e:
    sys.exit("pi: %s is not valid JSON (%s); leaving it alone" % (path, e))

skills = settings.get("skills", [])
kept = [s for s in skills if "chun-claude" not in s and s != repo_skills]
kept.append(repo_skills)

if kept != skills:
    shutil.copyfile(path, path + ".before-chun-claude.bak")
    settings["skills"] = kept
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(settings, f, indent=2)
        f.write("\n")
    os.replace(tmp, path)
    print("pi: updated %s -> %s" % (path, repo_skills))
else:
    print("pi: already up to date (%s)" % repo_skills)
'
fi

# --- Claude ------------------------------------------------------------------
# Nothing to link: the plugin loads via .claude-plugin/marketplace.json.
# Not symlinking the plugin cache on purpose — a marketplace re-install
# silently clobbers it.
echo "claude: no linking needed; run '/plugin marketplace update chun-claude' if the cache is stale"

[ "$skipped" -eq 0 ] || exit 1
