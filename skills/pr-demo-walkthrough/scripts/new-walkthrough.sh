#!/usr/bin/env bash
# new-walkthrough.sh - create a walkthrough folder with the builder, capture helpers and a manifest template.
# Usage: bash <skill>/scripts/new-walkthrough.sh walkthrough/<pr-or-branch>
# Safe to re-run: it refreshes the scripts and never overwrites an existing walkthrough.json.
set -euo pipefail
if [ $# -lt 1 ] || [ "$1" = "-h" ] || [ "$1" = "--help" ]; then
  sed -n '2,4p' "$0" | sed 's/^# //'; exit 0
fi
SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEST="$1"
mkdir -p "$DEST/shots" "$DEST/audio"
for f in build.py code_beats.py annotate.js snap.py tl-slide.js; do cp "$SKILL_DIR/scripts/$f" "$DEST/$f"; done
if [ ! -f "$DEST/walkthrough.json" ]; then
  sed "s/__DATE__/$(date +%Y-%m-%d)/" "$SKILL_DIR/assets/walkthrough.template.json" > "$DEST/walkthrough.json"
  echo "created $DEST/walkthrough.json (fill it in)"
else
  echo "kept existing $DEST/walkthrough.json"
fi
[ -f "$DEST/.gitignore" ] || printf 'build/\n.playwright-cli/\n.tldraw/\naudio/*.words.json\n' > "$DEST/.gitignore"
if command -v playwright-cli >/dev/null 2>&1 && [ ! -f "$DEST/.playwright/cli.config.json" ]; then
  (cd "$DEST" && playwright-cli install >/dev/null 2>&1) && echo "configured playwright-cli (bundled Chromium) in $DEST/.playwright" || true
fi
cat <<EOF
Ready: $DEST
  1. Capture evidence into $DEST/shots (see references/capture.md)
  2. Fill in $DEST/walkthrough.json   (schema: references/manifest.md)
  3. cd $DEST && python3 build.py      (add --no-video for the report only)
EOF
