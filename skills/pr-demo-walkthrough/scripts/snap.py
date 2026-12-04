#!/usr/bin/env python3
"""Render terminal / CLI / API output as a styled terminal page, ready to screenshot with playwright-cli.

  python3 snap.py input.txt out.html ["regex of lines to outline in red"]

input.txt: the exact command line(s) and output you captured, for example:
  printf '$ curl -s localhost:3000/health\\n' > shots/term.txt; curl -s localhost:3000/health >> shots/term.txt
Then serve the folder (python3 -m http.server 8801) and screenshot http://localhost:8801/shots/term.html.
"""
import html, re, sys
if len(sys.argv) < 3 or sys.argv[1] in ("-h", "--help"): print(__doc__); sys.exit(0 if len(sys.argv) > 1 else 1)
src, out = sys.argv[1:3]; mark = re.compile(sys.argv[3]) if len(sys.argv) > 3 else None
rows = "".join(f'<div class="l{" mark" if mark and mark.search(ln) else ""}">{html.escape(ln) or "&nbsp;"}</div>' for ln in open(src).read().rstrip("\n").split("\n"))
open(out, "w").write(f"""<!doctype html><meta charset=utf-8><style>body{{margin:0;background:#1e1e1e;padding:28px;display:inline-block;min-width:900px}}
.bar{{background:#333;color:#aaa;font:13px system-ui;padding:6px 12px;border-radius:8px 8px 0 0}}.box{{background:#111;padding:14px 0;border-radius:0 0 8px 8px}}
.l{{font:17px/1.6 ui-monospace,Menlo,Consolas,monospace;color:#d4d4d4;white-space:pre;padding:0 16px}}.mark{{outline:3px solid #ff2d2d;outline-offset:-2px;border-radius:4px;color:#fff}}</style>
<div class=bar>terminal</div><div class=box>{rows}</div>""")
print(f"wrote {out}")
