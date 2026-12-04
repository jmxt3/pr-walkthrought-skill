#!/usr/bin/env bash
# install.sh - install the pr-demo-walkthrough skill for your AI coding assistants.
#
#   ./install.sh                          install for every assistant found on this machine (your home folder)
#   ./install.sh --tool claude,codex      only these: claude codex antigravity gemini cursor copilot agents all
#   ./install.sh --project ~/code/my-app  install into a repository (commit it to share with your team)
#   ./install.sh --link                   symlink instead of copy (stays in sync with this checkout)
#   ./install.sh --uninstall              remove it from the same places
#   ./install.sh --dry-run                show what would happen
#   ./install.sh --list                   print where each assistant looks for skills
#   ./install.sh --agy                    Antigravity: install as a plugin with `agy plugin install` (add --uninstall to remove)
#
# Works from a clone, or piped:  curl -fsSL https://raw.githubusercontent.com/OWNER/PR-walkthrough-skill/main/install.sh | bash
set -euo pipefail

SKILL=pr-demo-walkthrough
REPO_URL="${PRW_REPO_URL:-https://github.com/OWNER/PR-walkthrough-skill}"
TOOLS="" PROJECT="" MODE=copy ACTION=install DRY=0 AGY=0

usage() { sed -n '2,13p' "$0" 2>/dev/null | sed 's/^# \{0,1\}//'; }
while [ $# -gt 0 ]; do
  case "$1" in
    --tool|--tools) TOOLS="$2"; shift 2 ;;
    --tool=*|--tools=*) TOOLS="${1#*=}"; shift ;;
    --project) PROJECT="$2"; shift 2 ;;
    --project=*) PROJECT="${1#*=}"; shift ;;
    --link) MODE=link; shift ;;
    --uninstall) ACTION=uninstall; shift ;;
    --dry-run) DRY=1; shift ;;
    --list) ACTION=list; shift ;;
    --agy) AGY=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "unknown option: $1" >&2; usage; exit 2 ;;
  esac
done

run() { if [ "$DRY" = 1 ]; then echo "  [dry-run] $*"; else "$@"; fi; }
verb() { if [ "$DRY" = 1 ]; then echo "would $1"; else echo "$2"; fi; }
is_ours() { [ -L "$1" ] || grep -q "^name: $SKILL\$" "$1/SKILL.md" 2>/dev/null; }

# ---------------------------------------------------------------- Antigravity plugin via the agy CLI
if [ "$AGY" = 1 ]; then
  command -v agy >/dev/null 2>&1 || { echo "agy (Antigravity CLI) not found. Get it from https://antigravity.google/download, or install the plain skill folder instead: ./install.sh --tool antigravity" >&2; exit 1; }
  HERE=""
  if [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "$(dirname "${BASH_SOURCE[0]}")/.antigravity-plugin/plugin.json" ]; then HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; fi
  if [ "$ACTION" = uninstall ]; then run agy plugin uninstall "$SKILL"; exit 0; fi
  copy="$HOME/.gemini/config/skills/$SKILL"
  if { [ -e "$copy" ] || [ -L "$copy" ]; } && is_ours "$copy"; then
    echo "  removing the plain folder copy at $copy so Antigravity does not list the skill twice"; run rm -rf "$copy"
  fi
  if [ -n "$HERE" ]; then
    echo "  agy plugin validate $HERE   (warnings about other tools' files, such as .claude-plugin/ or AGENTS.md, are expected)"
    run agy plugin validate "$HERE" || { echo "agy plugin validate reported errors; not installing" >&2; exit 1; }
    run agy plugin install "$HERE"
  else
    run agy plugin install "$REPO_URL"
  fi
  run agy plugin list
  cat <<EOF

Done. Start a new conversation (or run /skills reload in the CLI), then type /$SKILL or ask for a demo walkthrough.
In the Antigravity App the plugin appears under Customizations > Installed.  Remove it with: ./install.sh --agy --uninstall
EOF
  exit 0
fi

# ---------------------------------------------------------------- locate the skill source (clone when piped)
SRC=""
if [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "$(dirname "${BASH_SOURCE[0]}")/skills/$SKILL/SKILL.md" ]; then
  SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/skills/$SKILL"
elif [ "$ACTION" = install ]; then
  command -v git >/dev/null || { echo "git is required to download the skill" >&2; exit 1; }
  TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
  echo "downloading $REPO_URL ..."
  git clone --depth 1 --quiet "$REPO_URL" "$TMP/repo"
  SRC="$TMP/repo/skills/$SKILL"
  [ "$MODE" = link ] && { echo "--link needs a local clone; copying instead"; MODE=copy; }
fi

# ---------------------------------------------------------------- where each assistant looks
# user scope                                         project scope
dir_for() { # tool scope -> skills directory
  local t="$1" base
  if [ -n "$PROJECT" ]; then base="$PROJECT"
    case "$t" in
      claude) echo "$base/.claude/skills" ;;
      copilot) echo "$base/.github/skills" ;;
      codex|gemini|cursor|antigravity|agents) echo "$base/.agents/skills" ;;
    esac
  else base="$HOME"
    case "$t" in
      claude) echo "$base/.claude/skills" ;;
      antigravity) echo "$base/.gemini/config/skills" ;;
      copilot) echo "$base/.copilot/skills" ;;
      codex|gemini|cursor|agents) echo "$base/.agents/skills" ;;
    esac
  fi
}
label() { case "$1" in
  claude) echo "Claude Code" ;; codex) echo "OpenAI Codex" ;; antigravity) echo "Google Antigravity" ;;
  gemini) echo "Gemini CLI" ;; cursor) echo "Cursor" ;; copilot) echo "GitHub Copilot" ;; agents) echo "Any Agent Skills tool (.agents)" ;; esac; }
ALL="claude codex antigravity gemini cursor copilot"

if [ "$ACTION" = list ]; then
  printf '%-34s %-34s %s\n' "Assistant" "User scope" "Project scope"
  for t in $ALL agents; do
    u="$(PROJECT= dir_for "$t")"; p="$(PROJECT=. dir_for "$t")"
    printf '%-34s %-34s %s\n' "$(label "$t")" "${u/#"$HOME"/\~}" "${p#./}"
  done
  echo; echo "Antigravity as a plugin: ./install.sh --agy   (runs agy plugin install; lands in ~/.gemini/config/plugins/$SKILL)"
  echo "Claude desktop / claude.ai / Cowork: upload dist/$SKILL.zip in Settings > Capabilities > Skills."
  exit 0
fi

# ---------------------------------------------------------------- choose tools
detect() {
  local found="agents"   # ~/.agents/skills: read by Codex, Gemini CLI, Cursor and other Agent Skills tools
  { [ -d "$HOME/.claude" ] || command -v claude >/dev/null 2>&1; } && found="$found claude"
  { [ -d "$HOME/.gemini" ] || command -v agy >/dev/null 2>&1 || [ -d "/Applications/Antigravity.app" ]; } && found="$found antigravity"
  { [ -d "$HOME/.copilot" ] || command -v copilot >/dev/null 2>&1; } && found="$found copilot"
  echo "$found"
}
if [ -z "$TOOLS" ]; then
  if [ -n "$PROJECT" ]; then TOOLS="claude agents"; else TOOLS="$(detect)"; fi
elif [ "$TOOLS" = all ]; then TOOLS="$ALL"
else TOOLS="${TOOLS//,/ }"; fi
for t in $TOOLS; do case " $ALL agents " in *" $t "*) ;; *) echo "unknown tool: $t (use: $ALL agents all)" >&2; exit 2 ;; esac; done
[ -n "$PROJECT" ] && { [ -d "$PROJECT" ] || { echo "project folder not found: $PROJECT" >&2; exit 1; }; PROJECT="$(cd "$PROJECT" && pwd)"; }

# ---------------------------------------------------------------- act (one destination may serve several tools)
done_dirs=" "
for t in $TOOLS; do
  d="$(dir_for "$t")"; dest="$d/$SKILL"
  case "$done_dirs" in *" $d "*) echo "  $(label "$t"): shares $d"; continue ;; esac
  done_dirs="$done_dirs$d "
  if [ "$ACTION" = uninstall ]; then
    if [ -e "$dest" ] || [ -L "$dest" ]; then
      is_ours "$dest" || { echo "  skip $dest (not this skill)"; continue; }
      run rm -rf "$dest"; echo "  $(verb remove removed)  $dest"
    else echo "  absent   $dest"; fi
    continue
  fi
  if [ -e "$dest" ] || [ -L "$dest" ]; then
    is_ours "$dest" || { echo "  skip $dest: a different skill with this name exists" >&2; continue; }
    run rm -rf "$dest"
  fi
  run mkdir -p "$d"
  if [ "$MODE" = link ]; then run ln -s "$SRC" "$dest"; else run cp -R "$SRC" "$dest"; run chmod -R u+rwX,go+rX "$dest"; run chmod 755 "$dest"/scripts/*.sh "$dest"/scripts/*.py; fi
  echo "  $( [ "$MODE" = link ] && verb link linked || verb install installed)  $(label "$t") -> $dest"
done

[ "$ACTION" = uninstall ] && exit 0
cat <<EOF

Done. Next:
  1. Check dependencies:  bash "$(dir_for "${TOOLS%% *}")/$SKILL/scripts/doctor.sh"
  2. Restart your assistant (or reload skills), then ask: "make a demo walkthrough of my PR"
     Claude Code: /$SKILL    Codex: \$$SKILL    Antigravity / Copilot: /$SKILL    Gemini CLI: it activates on request
EOF
