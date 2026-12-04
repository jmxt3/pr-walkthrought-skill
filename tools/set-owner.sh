#!/usr/bin/env bash
# set-owner.sh - after you create the GitHub repository, replace the OWNER placeholder in the docs and manifests.
# Usage: bash tools/set-owner.sh <github-user-or-org> [repo-name]      e.g. bash tools/set-owner.sh jmachete
set -euo pipefail
[ $# -ge 1 ] || { sed -n '2,3p' "$0" | sed 's/^# //'; exit 1; }
OWNER="$1"; REPO="${2:-PR-walkthrough-skill}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; cd "$ROOT"
FILES="README.md docs/antigravity.md install.sh CHANGELOG.md .claude-plugin/plugin.json .antigravity-plugin/plugin.json"
for f in $FILES; do
  [ -f "$f" ] || continue
  python3 - "$f" "$OWNER" "$REPO" <<'EOF'
import sys
p, owner, repo = sys.argv[1:]
s = open(p, encoding="utf-8").read()
s = s.replace("OWNER/PR-walkthrough-skill", f"{owner}/{repo}").replace("github.com/OWNER", f"github.com/{owner}")
open(p, "w", encoding="utf-8").write(s)
EOF
  echo "updated $f"
done
grep -rn "OWNER" $FILES || echo "no OWNER placeholders left"
