#!/usr/bin/env bash
# tldraw-setup.sh - one-time build of a headless TLDraw page used to render diagram slides.
# Usage: bash <skill>/scripts/tldraw-setup.sh [dir]     (default dir: ./.tldraw)
# Result: <dir>/site/index.html. Serve it (python3 -m http.server 8802 --directory <dir>/site) and run tl-slide.js against it.
# Licence note: TLDraw runs free on localhost (development) with a small "Get a license for production" watermark.
set -euo pipefail
if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then sed -n '2,5p' "$0" | sed 's/^# //'; exit 0; fi
DIR="${1:-.tldraw}"
if [ -f "$DIR/site/app.js" ]; then echo "already built: $DIR/site"; exit 0; fi
mkdir -p "$DIR/site"; cd "$DIR"
[ -f package.json ] || echo '{"name": "pr-walkthrough-tldraw", "private": true}' > package.json   # npm init rejects folder names like .tldraw
npm install --silent react@19 react-dom@19 tldraw esbuild
cat > app.jsx <<'EOF'
import React from 'react'
import { createRoot } from 'react-dom/client'
import { Tldraw, createShapeId, toRichText } from 'tldraw'
import 'tldraw/tldraw.css'
window.__tl = { createShapeId, toRichText }
createRoot(document.getElementById('root')).render(
  <div style={{ position: 'fixed', inset: 0 }}>
    <Tldraw hideUi onMount={(editor) => { window.editor = editor; window.__ready = true }} />
  </div>)
EOF
npx esbuild app.jsx --bundle --outfile=site/app.js --loader:.css=css --loader:.svg=dataurl --loader:.woff2=dataurl \
  --loader:.png=dataurl --define:process.env.NODE_ENV='"development"' --minify --log-level=warning
echo '<!doctype html><meta charset="utf-8"><link rel="stylesheet" href="app.css"><body style="margin:0"><div id="root"></div><script src="app.js"></script>' > site/index.html
echo "built $(pwd)/site"
