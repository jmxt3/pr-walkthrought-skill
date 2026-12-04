#!/usr/bin/env bash
# package.sh - validate, then build the shareable archives in dist/:
#   dist/pr-demo-walkthrough.zip    upload in claude.ai / Claude desktop (Settings > Capabilities > Skills), or unzip into any skills folder
#   dist/pr-demo-walkthrough.skill  same archive; Claude desktop shows a "Save skill" button for it
# Usage: bash tools/package.sh
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; cd "$ROOT"
SKILL=pr-demo-walkthrough
python3 tools/validate.py
STAGE="$(mktemp -d)"; trap 'rm -rf "$STAGE"' EXIT
cp -R "skills/$SKILL" "$STAGE/$SKILL"
find "$STAGE" \( -name .DS_Store -o -name __pycache__ -o -name '*.pyc' \) -prune -exec rm -rf {} +
find "$STAGE" -type d -exec chmod 755 {} +; find "$STAGE" -type f -exec chmod 644 {} +
chmod 755 "$STAGE/$SKILL"/scripts/*.sh "$STAGE/$SKILL"/scripts/*.py
mkdir -p dist
# zip in the temp folder, then copy: zip's replace-by-rename fails on some synced or network folders
(cd "$STAGE" && TZ=UTC find "$SKILL" -exec touch -t 202601010000 {} + && zip -qrX "$STAGE/$SKILL.zip" "$SKILL")
cat "$STAGE/$SKILL.zip" > "dist/$SKILL.zip"
cat "$STAGE/$SKILL.zip" > "dist/$SKILL.skill"
(cd dist && { command -v sha256sum >/dev/null && sha256sum "$SKILL.zip" "$SKILL.skill" || shasum -a 256 "$SKILL.zip" "$SKILL.skill"; } > SHA256SUMS)
echo "built:"; ls -l dist | sed 1d
