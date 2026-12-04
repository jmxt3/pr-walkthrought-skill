#!/usr/bin/env python3
"""PR Demo Walkthrough builder: walkthrough.json -> report.md, report.html, report.pdf, SCRIPT.md, walkthrough.mp4 (+ .srt)

  python3 build.py [walkthrough.json] [--tts piper|say|openai|gemini|none] [--voice NAME_OR_PATH] [--speed 1.0]
                   [--no-video] [--no-pdf] [--hd] [--port 8830] [--no-segments]

Needs: python3 + Pillow, ffmpeg/ffprobe, playwright-cli (frames + PDF). Optional: piper-tts (offline voice),
faster-whisper (word-timed captions), macOS `say`, OPENAI_API_KEY or GEMINI_API_KEY for cloud voices.
Run from the walkthrough folder. Images in the manifest are relative to it.
"""
import argparse, base64, glob, html, json, math, os, re, shutil, subprocess, sys, textwrap, threading, time, urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import code_beats as cb

ap = argparse.ArgumentParser()
ap.add_argument("manifest", nargs="?", default="walkthrough.json")
ap.add_argument("--tts", default="auto", help="auto|piper|say|openai|gemini|none")
ap.add_argument("--voice", default=None)
ap.add_argument("--speed", type=float, default=1.0)
ap.add_argument("--no-video", action="store_true"); ap.add_argument("--no-pdf", action="store_true")
ap.add_argument("--hd", action="store_true", help="keep 1920x1080 (default downscales to 1280x720)")
ap.add_argument("--port", type=int, default=8830); ap.add_argument("--no-segments", action="store_true")
A = ap.parse_args()
if not os.path.exists(A.manifest): sys.exit(f"manifest not found: {A.manifest} (create one with scripts/new-walkthrough.sh)")
if not shutil.which("ffmpeg") or not shutil.which("ffprobe"): sys.exit("ffmpeg and ffprobe are required (macOS: brew install ffmpeg, Ubuntu: sudo apt install ffmpeg)")
try: import PIL  # noqa
except ImportError: sys.exit("Pillow is required: python3 -m pip install pillow")
M = json.load(open(A.manifest, encoding="utf-8"))
ROOT = os.path.abspath(os.path.dirname(A.manifest) or "."); ROOT_JS = ROOT.replace("\\", "/"); os.chdir(ROOT)
B = "build"; os.makedirs(B, exist_ok=True); os.makedirs("audio", exist_ok=True)
W, H, FPS, FADE, LEAD, TAIL = 1920, 1080, 30, 0.4, 0.6, 0.8
PW = shutil.which("playwright-cli")
S = M.get("summary", {}); STEPS = M["steps"]; BRAND = M.get("brand") or M.get("repo", "")
REPO = M.get("repo") or re.sub(r"https?://github.com/([^/]+/[^/]+)/.*", r"\1", M.get("pr", "")) or ""
NUM = M.get("number") or (re.findall(r"/pull/(\d+)", M.get("pr", "")) or [""])[0]
# ----------------------------------------------------------------------------- pre-flight: report every problem in the manifest at once
_need = {"compare": ("before", "after"), "screenshot": ("shot",), "diagram": ("shot",), "diff": ("diff",), "code": ("code",)}
_probs = [f"missing top-level '{k}'" for k in ("title", "steps") if not M.get(k)]
_md = M.get("mergeDanger")
if _md is not None and (not isinstance(_md, dict) or (_md.get("door") and _md["door"] not in ("one-way", "two-way"))):
    _probs.append("mergeDanger.door must be 'one-way' or 'two-way'")
for _i, _s in enumerate(M.get("steps", []), 1):
    _k = _s.get("kind", "screenshot"); _tag = f"step {_s.get('id', _i)}"
    if _k not in _need: _probs.append(f"{_tag}: unknown kind '{_k}' (use {', '.join(_need)})"); continue
    for _f in ("id", "title", "claim", "prove") + _need[_k]:
        if not _s.get(_f): _probs.append(f"{_tag}: missing '{_f}'")
    for _f in ("before", "after", "shot"):
        if _s.get(_f) and not os.path.exists(_s[_f]): _probs.append(f"{_tag}: image not found: {_s[_f]}")
    _probs.extend(cb.validate_step_visuals(_s, _tag))
if _probs: sys.exit("walkthrough.json needs fixing:\n  - " + "\n  - ".join(_probs))
TYPE_LABEL = {"bugfix": "Bug fix", "feature": "Feature", "improvement": "Improvement", "refactor": "Refactor", "infra": "Infra", "docs": "Docs"}.get(M.get("type", ""), M.get("type", "Change").title())

def run(cmd, **kw): return subprocess.run(cmd, check=True, capture_output=True, text=True, **kw)
def dur(p): return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]).stdout.strip())
def esc(s): return html.escape(str(s))
def b64(p): return "data:image/" + ("svg+xml" if p.endswith(".svg") else "png") + ";base64," + base64.b64encode(open(p, "rb").read()).decode()
def words_of(t): return [w for w in re.split(r"\s+", t.strip()) if w]

# ----------------------------------------------------------------------------- syntax highlight (ported from tldraw's build.mjs)
KW = set("abstract as async await boolean break case catch class const constructor continue default delete do else enum export extends false finally for from function get if implements import in instanceof interface is let new null number of override private protected public readonly return set static string super switch this throw true try type typeof undefined void while yield any never unknown def elif lambda not and or pass raise with self None True False print".split())
TOK = re.compile(r"(//.*$|#.*$)|(/\*[\s\S]*?\*/)|('(?:\\.|[^'\\])*')|(\"(?:\\.|[^\"\\])*\")|(`(?:\\.|[^`\\])*`)|(\b\d+(?:\.\d+)?\b)|(\b[A-Za-z_$][\w$]*\b)|(@\w+)")
def hl(line):
    out, last = "", 0
    for m in TOK.finditer(line):
        out += esc(line[last:m.start()]); t = m.group(0)
        if m.group(1) or m.group(2): out += f'<span class="t-c">{esc(t)}</span>'
        elif m.group(3) or m.group(4) or m.group(5): out += f'<span class="t-s">{esc(t)}</span>'
        elif m.group(6): out += f'<span class="t-n">{esc(t)}</span>'
        elif m.group(8): out += f'<span class="t-d">{esc(t)}</span>'
        elif m.group(7): out += f'<span class="t-k">{esc(t)}</span>' if t in KW else (f'<span class="t-t">{esc(t)}</span>' if t[0].isupper() else esc(t))
        last = m.end()
    return (out + esc(line[last:])) or "&nbsp;"
def diff_html(d):
    rows = []
    for n, l in enumerate(d.split("\n"), 1):
        if l.startswith("@@"): cls, mark, body = "dl-hunk", "⋯", l
        elif l.startswith("+++") or l.startswith("---"): cls, mark, body = "dl-meta", " ", l
        elif l.startswith("+"): cls, mark, body = "dl-add", "+", l[1:]
        elif l.startswith("-"): cls, mark, body = "dl-del", "−", l[1:]
        else: cls, mark, body = "", " ", l[1:] if l.startswith(" ") else l
        rows.append(f'<div class="dl {cls}" data-line="{n}"><span class="dm">{mark}</span><span class="dc">{hl(body)}</span></div>')
    return "".join(rows)
def code_html(c): return "".join(f'<div class="cl" data-line="{n+1}"><span class="ln">{n+1}</span><span class="lc">{hl(l)}</span></div>' for n, l in enumerate(c.split("\n")))

# ----------------------------------------------------------------------------- report: Markdown + SCRIPT.md
def figs(s): return [(s["before"], "Before"), (s["after"], "After")] if s.get("before") else ([(s["shot"], None)] if s.get("shot") else [])
md = [f"# {M['title']}", "", f"**{TYPE_LABEL}** · [{REPO} #{NUM}]({M.get('pr','')}) · {M.get('author','')} · {M.get('date','')} · `{M.get('branch','')}` → `{M.get('base','main')}`", ""]
md += ["## Summary", "", f"**Goal.** {S.get('goal','')}", "", f"**Before.** {S.get('before','')}", "", f"**After.** {S.get('after','')}", ""]
if M.get("changes"):
    md += ["## What changed", "", "| Area | Files | Change |", "|---|---|---|"] + [f"| {c['area']} | `{c['files']}` | {c['what']} |" for c in M["changes"]] + [""]
if M.get("loc"):
    md += ["| Section | LOC change |", "|---|---|"] + [f"| {l['section']} | +{l['add']} / -{l['del']} |" for l in M["loc"]] + [""]
md += ["## Demo steps", ""]
for s in STEPS:
    md += [f"### {s['id']}. {s['title']}", "", f"*{s['claim']}*", ""]
    if s.get("kind") == "diff": md += [f"`{s.get('filename','')}`", "", "```diff", s["diff"], "```", ""]
    if s.get("kind") == "code": md += [f"`{s.get('filename','')}`", "", f"```{s.get('language','')}", s["code"], "```", ""]
    if s.get("kind") in ("diff", "code"): md += cb.companion_md(s)
    for p, lab in figs(s): md += [f"![{lab or s['title']}]({p})", ""]
    md += ["**How to test**", ""] + [f"{i}. {a}" for i, a in enumerate(s.get("howToTest", []), 1)] + ["", f"**Prove:** {s['prove']}", ""]
    if s.get("facts"): md += ["**Interesting facts**", ""] + [f"- {f}" for f in s["facts"]] + [""]
md += cb.merge_danger_md(M.get("mergeDanger"))
if M.get("risks"): md += ["## Risks and limits", ""] + [f"- {r}" for r in M["risks"]] + [""]
if M.get("checklist"): md += ["## Presenter checklist", ""] + [f"- [ ] {c}" for c in M["checklist"]] + [""]
open("report.md", "w", encoding="utf-8").write("\n".join(md))
sc = [f"# Script: {M['title']}", "", f"**Opening.** {S.get('intro','')}", ""]
for s in STEPS: sc += [f"## {s['id']}. {s['title']}", "", f"**Say.** {s.get('narration','')}", "", "**Do.** " + " → ".join(s.get("howToTest", [])), "", f"**Prove.** {s['prove']}", ""]
sc += ["## Closing", "", S.get("closing", ""), ""]
open("SCRIPT.md", "w", encoding="utf-8").write("\n".join(sc))

# ----------------------------------------------------------------------------- report: HTML (self-contained, print-ready)
CSS = """
:root{--ink:#111827;--mute:#6b7280;--line:#e5e7eb;--soft:#f8fafc;--acc:#1d4ed8;--ok:#15803d;--red:#dc2626}
*{box-sizing:border-box;-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{margin:0;color:var(--ink);font:15px/1.55 Inter,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;background:#fff}
.wrap{max-width:1040px;margin:0 auto;padding:48px 40px}
.kicker{font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:var(--mute);font-weight:600}
h1{font-size:40px;line-height:1.1;letter-spacing:-.02em;margin:8px 0 14px}
.badges{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:18px}
.badge{font-size:12px;font-weight:600;padding:4px 10px;border-radius:999px;border:1px solid var(--line);color:#374151;background:#fff}
.badge.type{background:#eff6ff;border-color:#bfdbfe;color:var(--acc)}
.meta{display:grid;grid-template-columns:repeat(4,1fr);gap:14px 24px;padding:16px 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line);font-size:13px}
.meta b{display:block;font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--mute);font-weight:600;margin-bottom:2px}
.meta a{color:var(--acc);text-decoration:none}
h2{font-size:22px;letter-spacing:-.01em;margin:40px 0 14px;padding-bottom:8px;border-bottom:2px solid var(--ink)}
.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
.card{background:var(--soft);border:1px solid var(--line);border-radius:10px;padding:14px 16px;font-size:14px}
.card b{display:block;font-size:11px;letter-spacing:.1em;text-transform:uppercase;color:var(--mute);margin-bottom:6px}
table{width:100%;border-collapse:collapse;font-size:13.5px;margin:6px 0}
th{text-align:left;font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--mute);padding:8px 10px;border-bottom:1px solid var(--line)}
td{padding:9px 10px;border-bottom:1px solid var(--line);vertical-align:top}
code,.mono{font-family:ui-monospace,"SF Mono",Menlo,Consolas,monospace;font-size:12.5px;background:#f3f4f6;padding:1px 5px;border-radius:4px}
.two{display:grid;grid-template-columns:2fr 1fr;gap:24px;align-items:start}
.step{border:1px solid var(--line);border-radius:12px;padding:22px 24px;margin:18px 0}.step-h{break-after:avoid}.figs,.codebox,.prove,.grid2{break-inside:avoid}tr{break-inside:avoid}
.step-h{display:flex;gap:14px;align-items:flex-start}
.num{flex:none;width:34px;height:34px;border-radius:50%;background:var(--ink);color:#fff;display:grid;place-items:center;font-weight:700;font-size:14px}
.step h3{margin:4px 0 2px;font-size:19px;letter-spacing:-.01em}
.claim{color:#374151;margin:0 0 14px;font-size:14.5px}
.figs{display:grid;gap:12px;margin:12px 0 16px}.figs.pair{grid-template-columns:1fr 1fr}
figure{margin:0}figure img{width:100%;display:block;border:1px solid var(--line);border-radius:8px;background:#fff}
figcaption{display:inline-block;margin-bottom:6px;font-size:11px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:#fff;background:#111827;padding:3px 8px;border-radius:4px}
figcaption.after{background:var(--ok)}
.codebox{border:1px solid #d0d7de;border-radius:8px;overflow:hidden;margin:12px 0 16px;font:12.5px/1.6 ui-monospace,"SF Mono",Menlo,Consolas,monospace;background:#f6f8fa}
.codebox .fb{display:flex;gap:10px;align-items:center;padding:7px 12px;border-bottom:1px solid #d0d7de;background:#fff;font-family:Inter,sans-serif;font-size:12px;color:#57606a}
.codebox .fb .lang{font-size:10px;letter-spacing:.1em;text-transform:uppercase;font-weight:700;border:1px solid #d0d7de;border-radius:4px;padding:1px 6px}
.dl,.cl{display:flex;white-space:pre;padding:0 12px}.dm,.ln{width:22px;flex:none;color:#8c959f;text-align:center}.ln{width:34px;text-align:right;padding-right:12px}
.dl-add{background:#dafbe1}.dl-del{background:#ffebe9}.dl-hunk{background:#ddf4ff;color:#57606a}.dl-meta{color:#6e7781}
.t-c{color:#6e7781;font-style:italic}.t-s{color:#0a3069}.t-n{color:#0550ae}.t-k{color:#cf222e}.t-t{color:#1f883d}.t-d{color:#8250df}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:6px}
h4{margin:10px 0 6px;font-size:11px;letter-spacing:.1em;text-transform:uppercase;color:var(--mute)}
ol,ul{margin:0;padding-left:20px}li{margin:3px 0}
.prove{display:flex;gap:10px;align-items:flex-start;background:#f0fdf4;border:1px solid #bbf7d0;border-radius:8px;padding:10px 12px;margin-top:12px;font-size:14px}
.prove .ck{flex:none;width:20px;height:20px;border-radius:50%;background:var(--ok);color:#fff;display:grid;place-items:center;font-size:12px;font-weight:800}
.app{display:grid;grid-template-columns:1fr 1fr;gap:24px}
.foot{margin-top:40px;padding-top:12px;border-top:1px solid var(--line);font-size:12px;color:var(--mute);display:flex;justify-content:space-between}
@media print{.wrap{padding:0;max-width:none}h2{margin-top:28px}.step{margin:14px 0}.foot{display:none}@page{margin:16mm 14mm}}
"""
def step_html(s):
    k = s.get("kind", "screenshot")
    if k == "compare":
        ev = '<div class="figs pair">' + "".join(f'<figure><figcaption class="{l.lower()}">{l}</figcaption><img src="{b64(p)}"></figure>' for p, l in figs(s)) + "</div>"
    elif k in ("diff", "code"):
        body = diff_html(s["diff"]) if k == "diff" else code_html(s["code"])
        new_cls = " codebox--new" if (k == "diff" and cb.is_mostly_added(s["diff"])) else ""
        box = f'<div class="codebox{new_cls}"><div class="fb"><span class="lang">{esc(s.get("language","ts"))}</span><span>{esc(s.get("filename",""))}</span></div><div style="padding:8px 0">{body}</div></div>'
        ev = f'<div class="code-split">{box}{cb.companion_html(s, b64, esc, mode="report")}</div>' if cb.has_companion(s) else box
    elif s.get("shot"):
        ev = f'<div class="figs"><figure><img src="{b64(s["shot"])}"></figure></div>'
    else: ev = ""
    tests = "".join(f"<li>{esc(a)}</li>" for a in s.get("howToTest", []))
    facts = "".join(f"<li>{esc(f)}</li>" for f in s.get("facts", []))
    return f"""<section class="step"><div class="step-h"><div class="num">{esc(s['id'])}</div><div><h3>{esc(s['title'])}</h3><p class="claim">{esc(s['claim'])}</p></div></div>{ev}
<div class="grid2"><div><h4>How to test</h4><ol>{tests}</ol></div>{f'<div><h4>Interesting facts</h4><ul>{facts}</ul></div>' if facts else ''}</div>
<div class="prove"><span class="ck">✓</span><div><b>Prove.</b> {esc(s['prove'])}</div></div></section>"""
changes = "".join(f"<tr><td><b>{esc(c['area'])}</b></td><td><code>{esc(c['files'])}</code></td><td>{esc(c['what'])}</td></tr>" for c in M.get("changes", []))
loc = "".join(f"<tr><td>{esc(l['section'])}</td><td class=mono>+{l['add']} / -{l['del']}</td></tr>" for l in M.get("loc", []))
risks = "".join(f"<li>{esc(r)}</li>" for r in M.get("risks", [])); check = "".join(f"<li>☐ {esc(c)}</li>" for c in M.get("checklist", []))
open("report.html", "w", encoding="utf-8").write(f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{esc(M['title'])} · PR walkthrough</title><style>{CSS}{cb.EXTRA_REPORT_CSS}</style></head><body><div class="wrap">
<div class="kicker">PR walkthrough</div><h1>{esc(M['title'])}</h1>
<div class="badges"><span class="badge type">{esc(TYPE_LABEL)}</span><span class="badge">{esc(REPO)} #{esc(NUM)}</span><span class="badge mono">{esc(M.get('branch',''))} → {esc(M.get('base','main'))}</span>{f'<span class="badge">{esc(M["status"])}</span>' if M.get('status') else ''}</div>
<div class="meta"><div><b>Author</b>{esc(M.get('author',''))}</div><div><b>Date</b>{esc(M.get('date',''))}</div><div><b>Pull request</b><a href="{esc(M.get('pr',''))}">{esc(M.get('pr',''))}</a></div><div><b>Steps</b>{len(STEPS)} · ~{sum(int(s.get('seconds',8)) for s in STEPS)//60 + 1} min</div></div>
<h2>Summary</h2><div class="cards"><div class="card"><b>Goal</b>{esc(S.get('goal',''))}</div><div class="card"><b>Before</b>{esc(S.get('before',''))}</div><div class="card"><b>After</b>{esc(S.get('after',''))}</div></div>
{f'<h2>What changed</h2><div class="two"><table><tr><th>Area</th><th>Files</th><th>Change</th></tr>{changes}</table><table><tr><th>Section</th><th>LOC</th></tr>{loc}</table></div>' if changes else ''}
<h2>Demo steps</h2>{''.join(step_html(s) for s in STEPS)}
{cb.merge_danger_html(M.get("mergeDanger"), esc)}
<div class="app">{f'<div><h2>Risks and limits</h2><ul>{risks}</ul></div>' if risks else ''}{f'<div><h2>Presenter checklist</h2><ul style="list-style:none;padding:0">{check}</ul></div>' if check else ''}</div>
<div class="foot"><span>{esc(M['title'])} · {esc(REPO)} #{esc(NUM)}</span><span>Generated {esc(M.get('date',''))}</span></div></div></body></html>""")
print("report.md, report.html, SCRIPT.md written")

# ----------------------------------------------------------------------------- http server + playwright session helpers
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = ThreadingHTTPServer(("127.0.0.1", A.port), Quiet); threading.Thread(target=srv.serve_forever, daemon=True).start()
SESS = ["-s=walkthrough"]
def pw(*args): return subprocess.run([PW, *SESS, *args], capture_output=True, text=True) if PW else subprocess.CompletedProcess(args, 0, '', '')
def pw_open():
    pw("close"); r = pw("open", "--browser=chromium", "about:blank")
    if "Error" in r.stdout + r.stderr and "not found" in r.stdout + r.stderr: pw("install"); r = pw("open", "--browser=chromium", "about:blank")
def pw_code(js_path):
    r = pw("run-code", f"--filename={js_path}")
    if "### Error" in r.stdout or "Error:" in r.stderr: print(r.stdout[-1500:], r.stderr[-800:]); raise SystemExit(f"run-code failed: {js_path}")
    return r.stdout

# ----------------------------------------------------------------------------- PDF via Playwright (page.pdf with footer)
if not A.no_pdf and PW:
    pw_open()
    open(f"{B}/pdf.js", "w", encoding="utf-8").write(f"""async page => {{
  await page.goto('http://127.0.0.1:{A.port}/report.html', {{ waitUntil: 'networkidle' }});
  await page.pdf({{ path: '{ROOT_JS}/report.pdf', format: 'A4', printBackground: true, displayHeaderFooter: true, margin: {{ top: '16mm', bottom: '18mm', left: '14mm', right: '14mm' }},
    headerTemplate: '<div></div>',
    footerTemplate: '<div style="width:100%;font:9px Inter,Helvetica,Arial;color:#6b7280;padding:0 14mm;display:flex;justify-content:space-between"><span>{esc(M["title"])} · {esc(REPO)} #{esc(NUM)}</span><span><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>' }});
  return 'pdf ok';
}}"""); pw_code(f"{B}/pdf.js"); print("report.pdf written")
elif not A.no_pdf: print("playwright-cli not found: skipping PDF")
if A.no_video: srv.shutdown(); pw("close"); sys.exit(0)
if not PW: srv.shutdown(); sys.exit("playwright-cli is required to render the video. Install it with: npm install -g @playwright/cli@latest (then re-run, or pass --no-video for the report only)")

# ----------------------------------------------------------------------------- narration (TTS) with silence trim
STYLE = M.get("narration_style", "Read in a calm, steady, professional tone, as the author walking a colleague through the change.")
def trim(src, dst):
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af", "silenceremove=start_periods=1:start_threshold=-40dB:start_silence=0.15,areverse,silenceremove=start_periods=1:start_threshold=-40dB:start_silence=0.25,areverse" + (f",atempo={A.speed}" if A.speed != 1 and TTS in ("openai", "gemini", "say") else ""), "-ar", "48000", "-ac", "1", dst])
def tts_backend():
    if A.tts != "auto": return A.tts
    if os.environ.get("OPENAI_API_KEY"): return "openai"
    if os.environ.get("GEMINI_API_KEY"): return "gemini"
    if shutil.which("say"): return "say"
    try: import piper; return "piper"  # noqa
    except Exception: return "none"
TTS = tts_backend(); _piper = None
def synth(text, out_wav):
    tmp = out_wav + ".raw"
    if TTS == "piper":
        global _piper
        from piper import PiperVoice, SynthesisConfig
        import wave
        if _piper is None:
            v = A.voice or "en_US-hfc_male-medium"; d = os.path.expanduser("~/.local/share/piper-voices"); os.makedirs(d, exist_ok=True)
            model = v if v.endswith(".onnx") else os.path.join(d, v + ".onnx")
            if not os.path.exists(model): subprocess.run([sys.executable, "-m", "piper.download_voices", v, "--data-dir", d], check=True, capture_output=True)
            _piper = PiperVoice.load(model)
        with wave.open(tmp + ".wav", "wb") as w: _piper.synthesize_wav(text, w, SynthesisConfig(length_scale=1 / A.speed))
        tmp += ".wav"
    elif TTS == "say":
        subprocess.run(["say", "-v", A.voice or "Samantha", "-o", tmp + ".aiff", text], check=True); tmp += ".aiff"
    elif TTS == "openai":
        req = urllib.request.Request("https://api.openai.com/v1/audio/speech", data=json.dumps({"model": "gpt-4o-mini-tts", "voice": A.voice or "onyx", "input": text, "instructions": STYLE, "response_format": "wav"}).encode(),
                                     headers={"Authorization": "Bearer " + os.environ["OPENAI_API_KEY"], "Content-Type": "application/json"})
        open(tmp + ".wav", "wb").write(urllib.request.urlopen(req).read()); tmp += ".wav"
    elif TTS == "gemini":
        body = {"contents": [{"parts": [{"text": STYLE + "\n\n" + text}]}], "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": A.voice or "Iapetus"}}}}}
        req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{M.get('gemini_model','gemini-2.5-flash-preview-tts')}:generateContent?key=" + os.environ["GEMINI_API_KEY"], data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
        r = json.loads(urllib.request.urlopen(req).read()); open(tmp + ".pcm", "wb").write(base64.b64decode(r["candidates"][0]["content"]["parts"][0]["inlineData"]["data"]))
        run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", "24000", "-ac", "1", "-i", tmp + ".pcm", tmp + ".wav"]); tmp += ".wav"
    else: return False
    trim(tmp, out_wav); os.remove(tmp); return True

# ----------------------------------------------------------------------------- word timings (faster-whisper) and caption chunks
_wh = None
def word_times(wav, text):
    global _wh
    cache = wav[:-4] + ".words.json"
    if os.path.exists(cache) and os.path.getmtime(cache) > os.path.getmtime(wav): return json.load(open(cache))
    ws = None
    try:
        from faster_whisper import WhisperModel
        if _wh is None: _wh = WhisperModel(M.get("whisper_model", "base.en"), device="cpu", compute_type="int8")
        segs, _ = _wh.transcribe(wav, word_timestamps=True, language="en")
        ws = [{"w": w.word.strip(), "s": round(float(w.start), 3), "e": round(float(w.end), 3)} for sg in segs for w in sg.words]
        # keep the script's own words (names, numbers, hyphenation); borrow timing from whisper by character position
        sw = words_of(text); tl = []
        for w in ws: tl += [(w["s"] + (w["e"] - w["s"]) * k / max(1, len(w["w"])) ) for k in range(len(w["w"]) + 1)]
        n_chars = sum(len(w) + 1 for w in sw); pos = 0; out = []
        for w in sw:
            a = pos / n_chars * (len(tl) - 1); b = (pos + len(w)) / n_chars * (len(tl) - 1); pos += len(w) + 1
            out.append({"w": w, "s": round(tl[int(a)], 3), "e": round(tl[min(len(tl) - 1, int(math.ceil(b)))], 3)})
        ws = out
    except Exception as ex: print("  whisper unavailable, proportional captions:", str(ex)[:80])
    if not ws:  # proportional to characters, pauses at sentence ends
        sw = words_of(text); total = dur(wav); weights = [len(w) + 1 + (3 if w[-1] in ".!?" else 0) for w in sw]; t = 0; ws = []
        for w, k in zip(sw, weights): d = total * k / sum(weights); ws.append({"w": w, "s": round(t, 3), "e": round(t + d, 3)}); t += d
    json.dump(ws, open(cache, "w")); return ws
def chunks(ws, max_words=7, gap=0.45):
    out, cur = [], []
    for w in ws:
        last = cur[-1]["w"] if cur else ""
        if cur and (w["s"] - cur[-1]["e"] > gap or len(cur) >= max_words or last[-1] in ".!?" or (len(cur) >= 4 and last[-1] in ",;:")): out.append(cur); cur = []
        cur.append(w)
    if cur: out.append(cur)
    return [{"text": " ".join(c["w"] for c in g), "s": g[0]["s"], "e": max(g[-1]["e"], g[0]["s"] + 0.4)} for g in out]

# ----------------------------------------------------------------------------- slides
slides = []  # {type, body, audio, dur, focus, title, step_no}
def shot(p, sw, sh, badge=None, cls=""):
    from PIL import Image
    w, h = Image.open(p).size; k = min(sw / w, sh / h, 1.6); w, h = int(w * k), int(h * k)
    return (f"<figcaption class='{cls}'>{badge}</figcaption>" if badge else "") + f'<div class="shot" style="width:{w}px;height:{h}px"><img src="{b64(p)}"></div>'
def add(type_, body, narration=None, seconds=None, **kw):
    sl = {"type": type_, "body": body, "audio": None, "caps": [], "words": [], **kw}
    if narration:
        wav = f"audio/{kw.get('aid', type_)}.wav"
        if not os.path.exists(wav):
            print(f"  tts[{TTS}] {wav}: {len(words_of(narration))} words", flush=True)
            if not synth(narration, wav): wav = None
        if wav:
            wt = word_times(wav, narration)
            sl["audio"] = wav; sl["words"] = wt; sl["caps"] = chunks(wt); sl["dur"] = LEAD + dur(wav) + TAIL
    if not sl.get("dur"): sl["dur"] = seconds or 4
    slides.append(sl); return sl
title_words = M["title"].split(); hi = max(0, len(title_words) - 2)
title_html = " ".join(f'<span class="special">{esc(w)}</span>' if i == hi else esc(w) for i, w in enumerate(title_words))
add("intro", f'<div class="stage stage--intro"><div class="eyebrow"><span class="pill">Pull Request</span><span>{esc(REPO)} &middot; #{esc(NUM)}</span></div><h1 class="title-xl">{title_html}</h1><p class="subtitle-lg">{esc(S.get("goal",""))}</p><div class="meta-row"><span>{esc(M.get("date",""))}</span><span class="dot"></span><span>{esc(M.get("author",""))}</span><span class="dot"></span><span>Walkthrough</span></div></div>', S.get("intro"), 5, aid="intro")
for n, s in enumerate(STEPS, 1):
    if not A.no_segments: add("segment", f'<div class="stage stage--segment"><div class="seg-rule"></div><div class="seg-kicker">Step {n} of {len(STEPS)}</div><h2 class="title-segment">{esc(s["title"])}</h2><div class="seg-rule"></div></div>', None, 2.4, aid=f"seg{n}")
    k = s.get("kind", "screenshot"); label = f'{s["id"]} &middot; {esc(s["title"])}'
    if k in ("diff", "code"):
        inner = diff_html(s["diff"]) if k == "diff" else code_html(s["code"]); nlines = len((s.get("diff") or s.get("code")).split("\n"))
        chg = [j for j, l in enumerate((s.get("diff") or s.get("code")).split("\n")) if l[:1] in "+-" and l[:3] not in ("+++", "---")] or [0]
        focus = s.get("focus") or ([{"line": 0, "at": 0}, {"line": chg[0], "at": 0.3}] + ([{"line": chg[-1], "at": 0.65}] if chg[-1] - chg[0] > 12 else []) if nlines > 20 else [])
        new_cls = " code-viewport--new" if (k == "diff" and cb.is_mostly_added(s["diff"])) else ""
        vp = f'<div class="code-viewport{new_cls}"><div class="code-scroller">{inner}</div><div class="code-fade code-fade--top"></div><div class="code-fade code-fade--bottom"></div></div>'
        has_rail = cb.has_companion(s)
        stage_cls = "stage stage--code has-rail" if has_rail else "stage stage--code"
        content = f'<div class="code-split">{vp}{cb.companion_html(s, b64, esc, mode="slide")}</div>' if has_rail else vp
        body = f'<div class="{stage_cls}"><div class="file-bar"><span class="lang-badge">{esc(s.get("language","ts"))}</span><span class="file-name">{esc(s.get("filename",""))}</span><span class="slide-title">{label}</span></div>{content}</div>'
        add("code", body, s.get("narration"), s.get("seconds"), focus=focus, step_obj=s, nlines=nlines, aid=s["id"], step=f"{n} of {len(STEPS)}")
    elif k == "compare":
        body = f'<div class="stage stage--image"><div class="img-head"><span class="slide-title">{label}</span><span class="claim">{esc(s["claim"])}</span></div><div class="pair"><figure>{shot(s["before"], 820, 790, "Before")}</figure><div class="arrow">→</div><figure>{shot(s["after"], 820, 790, "After", "after")}</figure></div></div>'
        add("image", body, s.get("narration"), s.get("seconds"), aid=s["id"], step=f"{n} of {len(STEPS)}")
    else:
        body = f'<div class="stage stage--image"><div class="img-head"><span class="slide-title">{label}</span><span class="claim">{esc(s["claim"])}</span></div><figure class="single">{shot(s["shot"], 1728, 790)}</figure></div>'
        add("image", body, s.get("narration"), s.get("seconds"), aid=s["id"], step=f"{n} of {len(STEPS)}")
if S.get("closing"):
    items = "".join(f'<li class="list-item"><span class="list-num">{i}.</span><span>{esc(s["claim"])}</span></li>' for i, s in enumerate(STEPS, 1))
    add("list", f'<div class="stage stage--list"><h2 class="title-list">Summary</h2><ol class="list-items">{items}</ol></div>', S["closing"], 6, aid="closing")
add("outro", f'<div class="stage stage--outro"><div class="brand-big">{esc(BRAND)}</div><div class="outro-meta">PR walkthrough &middot; {esc(REPO)} #{esc(NUM)}</div></div>', None, 3, aid="outro")
TOTAL = sum(s["dur"] for s in slides) - FADE * (len(slides) - 1)

SLIDE_CSS = """
*{margin:0;padding:0;box-sizing:border-box}html,body{width:1920px;height:1080px;overflow:hidden;background:#fff;font-family:Inter,"Geist",-apple-system,"Segoe UI",Roboto,Lato,Helvetica,Arial,sans-serif;color:#18181b;-webkit-font-smoothing:antialiased}
.mono,.file-name,.lang-badge,.meta-row,.outro-meta,.footer-bar,.code-scroller,.seg-kicker{font-family:"Geist Mono",ui-monospace,"SF Mono",Menlo,Consolas,"DejaVu Sans Mono",monospace}
.slide{position:absolute;inset:0;display:none;background:#fff}.slide.on{display:block}.stage{position:absolute;inset:0}
.stage--intro{display:flex;flex-direction:column;justify-content:center;padding:0 160px}
.eyebrow{display:inline-flex;align-items:center;gap:16px;font-size:22px;font-weight:500;color:#71717a;margin-bottom:40px}
.eyebrow .pill{background:rgba(59,130,246,.10);border:1px solid rgba(59,130,246,.35);padding:6px 14px;border-radius:6px;color:#1d4ed8;letter-spacing:.04em;font-weight:600;font-size:18px}
.title-xl{font-size:124px;font-weight:700;line-height:1.02;letter-spacing:-.035em;max-width:1600px;color:#09090b}
.special{background:rgba(255,200,0,.28);padding:0 .08em;border-radius:6px;box-decoration-break:clone;-webkit-box-decoration-break:clone}
.subtitle-lg{margin-top:44px;font-size:34px;color:#52525b;max-width:1500px;line-height:1.4}
.meta-row{margin-top:64px;display:flex;align-items:center;gap:28px;font-size:22px;color:#71717a;letter-spacing:.02em}.meta-row .dot{width:4px;height:4px;background:#d4d4d8;border-radius:50%}
.stage--segment{display:flex;flex-direction:column;justify-content:center;align-items:center;padding:0 160px;gap:40px}
.seg-rule{width:96px;height:2px;background:#3b82f6}.seg-kicker{font-size:20px;letter-spacing:.16em;text-transform:uppercase;color:#71717a}
.title-segment{font-size:84px;font-weight:600;letter-spacing:-.03em;text-align:center;max-width:1600px;line-height:1.08;color:#09090b}
.stage--code{display:flex;flex-direction:column;padding:72px 96px 130px}
.file-bar{display:flex;align-items:center;gap:20px;font-size:22px;color:#71717a;margin-bottom:28px;padding-bottom:24px;border-bottom:1px solid #e4e4e7}
.lang-badge{background:#f4f4f5;border:1px solid #e4e4e7;color:#52525b;font-weight:600;padding:5px 10px;border-radius:4px;font-size:14px;text-transform:uppercase;letter-spacing:.10em}
.file-name{color:#18181b;font-size:22px;font-weight:500}.slide-title{margin-left:auto;color:#71717a;font-size:22px;font-weight:500}
.code-viewport{position:relative;flex:1;overflow:hidden;border-radius:12px;background:#f6f8fa;border:1px solid #d0d7de}
.code-scroller{will-change:transform;padding:28px 0;font-size:22px;line-height:36px;color:#24292f;font-weight:500}
.code-fade{position:absolute;left:0;right:0;height:64px}.code-fade--top{top:0;background:linear-gradient(180deg,#f6f8fa,rgba(246,248,250,0))}.code-fade--bottom{bottom:0;background:linear-gradient(0deg,#f6f8fa,rgba(246,248,250,0))}
.cl,.dl{display:flex;padding:0 32px;white-space:pre}.cl .ln{color:#afb8c1;width:56px;flex-shrink:0;text-align:right;padding-right:24px}.dl .dm{width:28px;flex-shrink:0;color:#afb8c1;text-align:center;font-weight:700}
.dl-add{background:#dafbe1}.dl-add .dm{color:#1a7f37}.dl-del{background:#ffebe9}.dl-del .dm{color:#cf222e}.dl-hunk{color:#57606a;background:#ddf4ff}.dl-meta{color:#6e7781;opacity:.7}
.t-c{color:#6e7781;font-style:italic}.t-s{color:#0a3069}.t-n{color:#0550ae}.t-k{color:#cf222e}.t-t{color:#1f883d}.t-d{color:#8250df}
.stage--image{display:flex;flex-direction:column;padding:64px 96px 130px}
.img-head{display:flex;align-items:baseline;gap:24px;margin-bottom:24px;padding-bottom:20px;border-bottom:1px solid #e4e4e7}.img-head .slide-title{margin:0;color:#18181b;font-weight:600}.img-head .claim{font-size:22px;color:#71717a}
.pair{flex:1;display:grid;grid-template-columns:1fr 56px 1fr;grid-template-rows:minmax(0,1fr);gap:16px;align-items:stretch;min-height:0}.arrow{font-size:48px;color:#a1a1aa;text-align:center;align-self:center}
figure{position:relative;min-height:0;height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:14px}figure.single{flex:1}
.shot{position:relative;border:1px solid #e4e4e7;border-radius:12px;box-shadow:0 12px 40px rgba(0,0,0,.08);overflow:hidden;background:#fff}.shot img{width:100%;height:100%;display:block}
figcaption{align-self:flex-start;background:#09090b;color:#fff;font-size:16px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;padding:6px 12px;border-radius:6px}figcaption.after{background:#15803d}
.stage--list{display:flex;flex-direction:column;justify-content:center;align-items:center;padding:0 160px;gap:56px}
.title-list{font-size:72px;font-weight:600;letter-spacing:-.025em;color:#09090b}.list-items{list-style:none;display:flex;flex-direction:column;gap:26px;font-size:40px;color:#18181b;max-width:1500px}
.list-item{display:flex;gap:24px;align-items:baseline}.list-num{color:#3b82f6;font-weight:700;min-width:64px;text-align:right}
.stage--outro{display:flex;flex-direction:column;justify-content:center;align-items:center;gap:40px}.brand-big{font-size:120px;font-weight:800;letter-spacing:-.04em;color:#09090b}
.outro-meta{font-size:18px;color:#71717a;letter-spacing:.16em;text-transform:uppercase}
.footer-bar{position:absolute;bottom:32px;left:96px;right:96px;display:flex;justify-content:space-between;align-items:center;font-size:14px;color:#a1a1aa;letter-spacing:.10em;text-transform:uppercase;z-index:10}
.footer-bar .brand{font-family:Inter,sans-serif;color:#09090b;font-weight:600;letter-spacing:-.01em;text-transform:none;font-size:18px;display:flex;align-items:center;gap:10px}.footer-bar .brand i{width:22px;height:22px;border-radius:5px;background:#09090b;display:inline-block}
.pie{position:absolute;top:40px;right:96px;width:22px;height:22px;z-index:11;opacity:.85}
#cap{position:absolute;bottom:88px;left:50%;transform:translateX(-50%);width:max-content;max-width:1700px;background:#09090b;color:#ffd800;padding:14px 24px;border-radius:10px;font-size:44px;font-weight:700;letter-spacing:-.02em;text-align:center;line-height:1.15;z-index:20;display:none}#cap.on{display:block}
"""
page = [f'<!doctype html><html><head><meta charset="utf-8"><style>{SLIDE_CSS}{cb.EXTRA_SLIDE_CSS}</style></head><body>']
for i, sl in enumerate(slides): page.append(f'<div class="slide" id="s{i}">{sl["body"]}</div>')
page.append(f'<div class="footer-bar"><div class="brand"><i></i><span>{esc(BRAND)}</span></div><div id="fr">PR #{esc(NUM)}</div></div><div class="pie"><svg viewBox="0 0 64 64"><circle cx="32" cy="32" r="24" fill="none" stroke="#e4e4e7" stroke-width="8"/><circle id="pf" cx="32" cy="32" r="24" fill="none" stroke="#3b82f6" stroke-width="8" stroke-dasharray="150.796" stroke-dashoffset="150.796" transform="rotate(-90 32 32)"/></svg></div><div id="cap"></div>')
page.append("""<script>window.show=async(s)=>{document.querySelectorAll('.slide').forEach((e,i)=>e.classList.toggle('on',i===s.i));
const root=document.getElementById('s'+s.i);
const sc=root?root.querySelector('.code-scroller'):null;if(sc){const maxY=Math.max(0,sc.scrollHeight-sc.parentElement.clientHeight);sc.style.transform='translateY('+(-Math.min(s.scroll||0,maxY))+'px)'}
if(root){const rg=s.lines;root.querySelectorAll('[data-line]').forEach(el=>{const ln=+el.dataset.line,on=rg&&ln>=rg[0]&&ln<=rg[1];el.classList.toggle('spot',!!on);el.classList.toggle('dim',!!rg&&!on)});
root.querySelectorAll('.beat-item').forEach((el,idx)=>{el.classList.toggle('active',s.beat===idx);el.classList.toggle('done',s.beat!==null&&s.beat!==undefined&&idx<s.beat)})}
const c=document.getElementById('cap');c.textContent=s.cap||'';c.classList.toggle('on',!!s.cap);document.getElementById('pf').setAttribute('stroke-dashoffset',(150.796*(1-s.p)).toFixed(2));
document.getElementById('fr').textContent=s.fr||'';await Promise.all([...document.images].map(im=>im.decode().catch(()=>0)));return 1}</script></body></html>""")
open(f"{B}/slides.html", "w", encoding="utf-8").write("".join(page))

# ----------------------------------------------------------------------------- states (caption changes + focus pans + beat spotlights) -> frames
def ease(t): return t * t * (3 - 2 * t)
def states_for(sl):
    d = sl["dur"]; ev = {0.0: None, d: None}
    for c in sl["caps"]: ev[min(d, LEAD + c["s"])] = ("cap", c["text"]); ev.setdefault(min(d, LEAD + c["e"]), ("cap", None))
    beats = []
    if sl["type"] == "code":
        step_for = dict(sl.get("step_obj") or {})
        if not step_for.get("beats") and not step_for.get("focus") and sl.get("focus"):
            step_for["focus"] = sl["focus"]
        beats = cb.resolve_beats(step_for, sl.get("words") or [], d, sl.get("nlines", 0), lead=LEAD)
    beat_ev = {b["t"]: b for b in beats}
    pans = []
    pts = [(b["t"], b["scroll_y"]) for b in beats]
    for j in range(1, len(pts)):
        t1, y1 = pts[j]; y0 = pts[j - 1][1]
        if y1 != y0:
            nxt_t = pts[j + 1][0] if j + 1 < len(pts) else d
            L = min(0.5, max(0.15, (nxt_t - t1) * 0.6))
            for k in range(1, 15): pans.append((t1 + L * k / 14, y0 + (y1 - y0) * ease(k / 14)))
    times = sorted(set(list(ev) + list(beat_ev) + [t for t, _ in pans]))
    out, cap = [], None
    y = beats[0]["scroll_y"] if beats else 0
    lines = beats[0]["lines"] if (beats and beats[0]["t"] <= 0.05) else None
    beat = beats[0]["beat"] if (beats and beats[0]["t"] <= 0.05) else None
    pan = dict(pans)
    for t, tn in zip(times, times[1:]):
        if t in ev and ev[t] and ev[t][0] == "cap": cap = ev[t][1]
        if t in beat_ev:
            lines = beat_ev[t]["lines"]; beat = beat_ev[t]["beat"]
            if t not in pan: y = beat_ev[t]["scroll_y"]
        if t in pan: y = pan[t]
        if tn - t >= 1 / FPS / 2: out.append({"dur": round(tn - t, 4), "cap": cap, "scroll": round(y), "lines": lines, "beat": beat})
    return out
frames_dir = f"{B}/frames"; shutil.rmtree(frames_dir, ignore_errors=True); os.makedirs(frames_dir)
pw_open(); start, clips = 0.0, []
for i, sl in enumerate(slides):
    st = states_for(sl); sl["states"] = st; fr = f"PR #{NUM}" + (f" · Step {sl['step']}" if sl.get("step") else "")
    t = 0.0; js = [f"async page => {{ await page.setViewportSize({{width:{W},height:{H}}}); await page.goto('http://127.0.0.1:{A.port}/{B}/slides.html'); await page.waitForTimeout(150);"]
    for k, s in enumerate(st):
        p = min(1, (start + t) / max(TOTAL, 1)); t += s["dur"]
        js.append(f"await page.evaluate((s) => window.show(s), {json.dumps({'i': i, 'cap': s['cap'], 'scroll': s['scroll'], 'lines': s['lines'], 'beat': s['beat'], 'p': round(p, 4), 'fr': fr})}); await page.screenshot({{path: '{ROOT_JS}/{frames_dir}/{i:02d}-{k:04d}.png'}});")
    js.append("return 'ok' }"); open(f"{B}/render-{i:02d}.js", "w", encoding="utf-8").write("\n".join(js)); pw_code(f"{B}/render-{i:02d}.js")
    got = len(glob.glob(f"{frames_dir}/{i:02d}-*.png")); assert got == len(st), f"slide {i}: {got}/{len(st)} frames"
    seq = f"{B}/seq-{i:02d}"; shutil.rmtree(seq, ignore_errors=True); os.makedirs(seq); nf, acc = 0, 0.0
    for k, s_ in enumerate(st):
        acc += s_["dur"]; want = max(nf + 1, round(acc * FPS))
        while nf < want: os.link(f"{frames_dir}/{i:02d}-{k:04d}.png", f"{seq}/{nf:05d}.png"); nf += 1
    sl["dur"] = nf / FPS
    au = ["-i", sl["audio"], "-af", f"adelay={int(LEAD*1000)}|{int(LEAD*1000)},apad"] if sl["audio"] else ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
    run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{seq}/%05d.png", *au, "-t", f"{sl['dur']:.3f}", "-r", str(FPS), "-vf", "scale=1920:1080:flags=lanczos" if A.hd else "scale=1280:720:flags=lanczos", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-c:a", "aac", "-ar", "48000", "-ac", "2", "-video_track_timescale", "15360", f"{B}/clip-{i:02d}.mp4"])
    clips.append(f"{B}/clip-{i:02d}.mp4"); sl["start"] = start; start += sl["dur"] - FADE
    print(f"  slide {i:02d} {sl['type']:8s} {sl['dur']:5.1f}s  {len(st)} frames", flush=True)
pw("close"); srv.shutdown()

# ----------------------------------------------------------------------------- crossfade chain (single pass; pairwise fold if memory-limited), SRT, contact sheet
ENC = ["-r", str(FPS), "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-movflags", "+faststart"]
def xfade_all(ins, out):
    fc, va, aa, off = [], "[0:v]", "[0:a]", 0.0
    for i in range(1, len(ins)):
        off += dur(ins[i - 1]) - FADE
        fc.append(f"{va}[{i}:v]xfade=transition=fade:duration={FADE}:offset={off:.3f}[v{i}];{aa}[{i}:a]acrossfade=d={FADE}[a{i}]"); va, aa = f"[v{i}]", f"[a{i}]"
    fc.append(f"{va}format=yuv420p[vout];{aa}loudnorm=I=-16:TP=-1.5:LRA=11[aout]")
    return subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *sum([["-i", c] for c in ins], []), "-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]", *ENC, out], capture_output=True, text=True)
r = xfade_all(clips, "walkthrough.mp4")
if r.returncode != 0:
    print("  single-pass crossfade failed (", (r.stderr or "killed").strip()[-120:], ") -> pairwise fold")
    acc = clips[0]
    for i, c in enumerate(clips[1:], 1):
        nxt = f"{B}/fold-{i:02d}.mp4"; r = xfade_all([acc, c], nxt)
        if r.returncode != 0: raise SystemExit(r.stderr[-800:])
        acc = nxt
    shutil.copy(acc, "walkthrough.mp4")
def ts(x): h, r = divmod(x, 3600); m, s = divmod(r, 60); return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int((s % 1) * 1000):03d}"
srt, n = [], 1
for sl in slides:
    for c in sl["caps"]: srt += [str(n), f"{ts(sl['start'] + LEAD + c['s'])} --> {ts(sl['start'] + LEAD + c['e'])}", c["text"], ""]; n += 1
open("walkthrough.srt", "w", encoding="utf-8").write("\n".join(srt))
run(["ffmpeg", "-y", "-loglevel", "error", "-i", "walkthrough.mp4", "-vf", f"fps=1/{max(2, round(TOTAL/16))},scale=480:-1,tile=4x4", "-frames:v", "1", f"{B}/contact-sheet.png"])
print(f"walkthrough.mp4 {dur('walkthrough.mp4'):.1f}s ({os.path.getsize('walkthrough.mp4')//1024} KB), {n-1} captions in walkthrough.srt, tts={TTS}; check {B}/contact-sheet.png")
