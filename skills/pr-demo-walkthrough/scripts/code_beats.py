#!/usr/bin/env python3
"""Visual code slide helpers for PR Demo Walkthrough.

  python3 code_beats.py [walkthrough.json] [--help]

Pure-stdlib module used by build.py for companion rail cards, phrase-anchored
spotlight beats, all-added diff styling, and merge-danger badges.
"""
import argparse, json, os, re, sys

COMPANION_KEYS = ("beats", "analogy", "example", "gotcha", "sketch", "visual")

EXTRA_REPORT_CSS = """
.code-split{display:grid;grid-template-columns:1.45fr 1fr;gap:18px;align-items:start;margin:12px 0 16px}
.code-split .codebox{margin:0}
.codebox--new .dl-add{background:transparent;box-shadow:inset 3px 0 0 #1a7f37}
.rail{display:flex;flex-direction:column;gap:10px}
.rail-card{border:1px solid var(--line);border-radius:8px;padding:10px 12px;background:var(--soft);font-size:13px;line-height:1.45;break-inside:avoid}
.rail-kicker{font-size:10px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:var(--mute);margin-bottom:4px}
.rail-card p{margin:0}
.rail-analogy{background:#eff6ff;border-color:#bfdbfe}
.rail-analogy .rail-kicker{color:#1d4ed8}
.rail-gotcha{background:#fffbeb;border-color:#fde68a}
.rail-gotcha .rail-kicker{color:#b45309}
.rail-sketch pre{margin:0;font:12px/1.45 ui-monospace,"SF Mono",Menlo,Consolas,monospace;white-space:pre-wrap;color:#1f2937}
.rail-visual img{width:100%;display:block;border-radius:6px;border:1px solid var(--line)}
.beat-list{display:flex;flex-direction:column;gap:6px}
.beat-item{display:flex;gap:8px;align-items:flex-start;padding:6px 8px;border-radius:6px;border:1px solid var(--line);background:#fff}
.beat-num{flex:none;width:19px;height:19px;border-radius:50%;background:#111827;color:#fff;display:grid;place-items:center;font-size:11px;font-weight:700;margin-top:1px}
.beat-title{font-weight:600;font-size:12.5px;color:var(--ink)}
.beat-note{font-size:12px;color:var(--mute);margin-top:1px}
.ex-grid{display:grid;grid-template-columns:34px 1fr;gap:4px 8px;font-size:12px;align-items:baseline}
.ex-tag{font-size:10px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--mute)}
.ex-val{font-family:ui-monospace,"SF Mono",Menlo,Consolas,monospace;background:#fff;border:1px solid var(--line);border-radius:4px;padding:2px 6px;word-break:break-word}
.danger-box{display:flex;flex-wrap:wrap;gap:10px 14px;align-items:center;background:#fff7ed;border:1px solid #fed7aa;border-radius:10px;padding:12px 16px;margin:14px 0;font-size:13.5px}
.danger-pill{font-size:11px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;padding:3px 9px;border-radius:999px;background:#ffedd5;color:#9a3412;border:1px solid #fdba74}
.danger-pill.one-way{background:#fee2e2;color:#991b1b;border-color:#fca5a5}
"""

EXTRA_SLIDE_CSS = """
.stage--code.has-rail{padding:72px 80px 150px}
.stage--code.has-rail .file-bar{margin-bottom:20px;padding-bottom:16px}
.code-split{flex:1;min-height:0;display:grid;grid-template-columns:1.48fr 1fr;gap:24px;align-items:stretch}
.code-viewport--new .dl-add{background:transparent;box-shadow:inset 4px 0 0 #1a7f37}
.code-viewport--new .dl-add .dm{color:#1a7f37}
.dl.dim,.cl.dim{opacity:.26}
.dl.spot,.cl.spot{opacity:1;background:rgba(37,99,235,.11);box-shadow:inset 4px 0 0 #2563eb}
.dl.dl-del.spot{background:#ffebe9;box-shadow:inset 4px 0 0 #cf222e}
.rail--slide{display:flex;flex-direction:column;gap:11px;min-height:0;overflow:hidden}
.rail--slide .rail-card{border:1px solid #e4e4e7;border-radius:10px;padding:12px 15px;background:#fafafa;font-size:17px;line-height:1.38;color:#27272a}
.rail--slide .rail-kicker{font-size:11px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:#71717a;margin-bottom:5px}
.rail--slide .rail-analogy{background:#eff6ff;border-color:#bfdbfe}
.rail--slide .rail-analogy .rail-kicker{color:#1d4ed8}
.rail--slide .rail-gotcha{background:#fffbeb;border-color:#fde68a}
.rail--slide .rail-gotcha .rail-kicker{color:#b45309}
.rail--slide .rail-sketch pre{margin:0;font-family:"Geist Mono",ui-monospace,Menlo,Consolas,monospace;font-size:15px;line-height:1.4;white-space:pre-wrap;color:#18181b}
.rail--slide .rail-visual img{width:100%;max-height:220px;object-fit:contain;display:block;border-radius:6px}
.rail--slide .beat-list{display:flex;flex-direction:column;gap:7px}
.rail--slide .beat-item{display:flex;gap:10px;align-items:flex-start;padding:8px 11px;border-radius:8px;border:1px solid #e4e4e7;background:#fff}
.rail--slide .beat-num{flex:none;width:23px;height:23px;border-radius:50%;background:#e4e4e7;color:#52525b;display:grid;place-items:center;font-size:12px;font-weight:700;margin-top:1px}
.rail--slide .beat-title{font-weight:600;font-size:16px;color:#18181b;line-height:1.25}
.rail--slide .beat-note{font-size:14px;color:#71717a;margin-top:2px;line-height:1.3}
.rail--slide .beat-item.active{background:#eff6ff;border-color:#2563eb;box-shadow:0 2px 10px rgba(37,99,235,.10)}
.rail--slide .beat-item.active .beat-num{background:#2563eb;color:#fff}
.rail--slide .beat-item.done{opacity:.72}
.rail--slide .beat-item.done .beat-num{background:#15803d;color:#fff}
.rail--slide .ex-grid{display:grid;grid-template-columns:40px 1fr;gap:6px 10px;align-items:baseline}
.rail--slide .ex-tag{font-size:11px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:#71717a}
.rail--slide .ex-val{font-family:"Geist Mono",ui-monospace,Menlo,Consolas,monospace;font-size:14px;background:#fff;border:1px solid #e4e4e7;border-radius:5px;padding:4px 8px;color:#18181b;word-break:break-word}
"""


def has_companion(step):
    return any(step.get(k) for k in COMPANION_KEYS)


def is_mostly_added(diff_text):
    if not diff_text:
        return False
    lines = [l for l in diff_text.split("\n") if l.strip() and not l.startswith(("@@", "+++", "---"))]
    if len(lines) < 4:
        return False
    deleted = sum(1 for l in lines if l.startswith("-"))
    added = sum(1 for l in lines if l.startswith("+"))
    return deleted == 0 and (added / len(lines)) >= 0.85


def parse_line_range(beat):
    if "lines" in beat and beat["lines"] is not None:
        vals = beat["lines"]
        if not isinstance(vals, (list, tuple)) or len(vals) != 2:
            raise ValueError("lines must be [start, end]")
        return int(vals[0]), int(vals[1])
    if "line" in beat and beat["line"] is not None:
        n = int(beat["line"])
        return n, n
    return None


def validate_step_visuals(step, tag):
    probs = []
    kind = step.get("kind", "screenshot")
    text = step.get("diff") if kind == "diff" else step.get("code")
    nlines = len(text.split("\n")) if isinstance(text, str) and text else None
    vis = step.get("visual")
    if vis and not os.path.exists(vis):
        probs.append(f"{tag}: visual image not found: {vis}")
    ex = step.get("example")
    if ex is not None and (not isinstance(ex, dict) or not (ex.get("in") or ex.get("out"))):
        probs.append(f"{tag}: example must be an object with 'in' or 'out'")
    beats = step.get("beats")
    if beats is not None:
        if not isinstance(beats, list):
            probs.append(f"{tag}: beats must be a list")
        else:
            for idx, b in enumerate(beats, 1):
                if not isinstance(b, dict):
                    probs.append(f"{tag}: beat {idx} must be an object")
                    continue
                try:
                    rng = parse_line_range(b)
                except (TypeError, ValueError) as exc:
                    probs.append(f"{tag}: beat {idx} {exc}")
                    rng = None
                if rng is not None:
                    lo, hi = rng
                    if lo < 1 or hi < lo or (nlines is not None and hi > nlines):
                        probs.append(f"{tag}: beat {idx} lines [{lo}, {hi}] out of range 1..{nlines}")
                if "at" in b and b["at"] is not None:
                    try:
                        at = float(b["at"])
                        if not 0.0 <= at <= 1.0:
                            probs.append(f"{tag}: beat {idx} 'at' must be between 0 and 1")
                    except (TypeError, ValueError):
                        probs.append(f"{tag}: beat {idx} 'at' must be a number")
    return probs


def match_phrase_time(phrase, word_timings):
    query = re.findall(r"[a-z0-9]+", str(phrase).lower())
    if not query or not word_timings:
        return None
    tokens, starts = [], []
    for entry in word_timings:
        s = float(entry["s"])
        for tok in re.findall(r"[a-z0-9]+", str(entry.get("w", "")).lower()):
            tokens.append(tok)
            starts.append(s)
    qlen = len(query)
    for i in range(len(tokens) - qlen + 1):
        if tokens[i : i + qlen] == query:
            return starts[i]
    return None


def resolve_beats(step, word_timings, duration, nlines, lead=0.6):
    beats = step.get("beats") or []
    if beats:
        out, count = [], len(beats)
        for idx, b in enumerate(beats):
            t = None
            if b.get("when") and word_timings:
                matched = match_phrase_time(b["when"], word_timings)
                if matched is not None:
                    t = min(duration, max(0.0, lead + matched))
            if t is None and b.get("at") is not None:
                t = min(duration, max(0.0, float(b["at"]) * duration))
            if t is None:
                if word_timings:
                    t = lead + max(0.0, duration - lead) * idx / max(1, count)
                else:
                    t = duration * idx / max(1, count)
            if out:
                t = min(duration, max(out[-1]["t"] + 0.25, t))
            rng = parse_line_range(b)
            scroll_y = max(0, (rng[0] - 5) * 36) if (rng and nlines > 16) else 0
            out.append({
                "t": round(t, 4),
                "lines": [rng[0], rng[1]] if rng else None,
                "scroll_y": scroll_y,
                "beat": idx,
            })
        return sorted(out, key=lambda item: item["t"])
    focus = step.get("focus") or []
    if focus:
        out = [
            {
                "t": round(float(f["at"]) * duration, 4),
                "lines": None,
                "scroll_y": max(0, int(f["line"]) - 4) * 36,
                "beat": None,
            }
            for f in focus
        ]
        return sorted(out, key=lambda item: item["t"])
    return []


def companion_html(step, b64_fn, esc_fn, mode="slide"):
    if not has_companion(step):
        return ""
    cards = []
    if step.get("analogy"):
        cards.append(f'<div class="rail-card rail-analogy"><div class="rail-kicker">Analogy</div><p>{esc_fn(step["analogy"])}</p></div>')
    beats = step.get("beats") or []
    if beats:
        rows = []
        for idx, b in enumerate(beats):
            title = b.get("title") or (f'Lines {b["lines"][0]}-{b["lines"][1]}' if b.get("lines") else f"Step {idx + 1}")
            note = f'<div class="beat-note">{esc_fn(b["note"])}</div>' if b.get("note") else ""
            rows.append(
                f'<div class="beat-item" data-beat="{idx}">'
                f'<span class="beat-num">{idx + 1}</span>'
                f'<div><div class="beat-title">{esc_fn(title)}</div>{note}</div></div>'
            )
        cards.append(f'<div class="rail-card"><div class="rail-kicker">Walkthrough</div><div class="beat-list">{"".join(rows)}</div></div>')
    ex = step.get("example")
    if isinstance(ex, dict) and (ex.get("in") or ex.get("out")):
        label = ex.get("label") or "Example"
        rows = []
        if ex.get("in"):
            rows.append(f'<span class="ex-tag">In</span><span class="ex-val">{esc_fn(ex["in"])}</span>')
        if ex.get("out"):
            rows.append(f'<span class="ex-tag">Out</span><span class="ex-val">{esc_fn(ex["out"])}</span>')
        cards.append(f'<div class="rail-card rail-example"><div class="rail-kicker">{esc_fn(label)}</div><div class="ex-grid">{"".join(rows)}</div></div>')
    if step.get("sketch"):
        cards.append(f'<div class="rail-card rail-sketch"><div class="rail-kicker">Flow</div><pre>{esc_fn(step["sketch"])}</pre></div>')
    if step.get("visual"):
        cards.append(f'<div class="rail-card rail-visual"><img src="{b64_fn(step["visual"])}"></div>')
    if step.get("gotcha"):
        cards.append(f'<div class="rail-card rail-gotcha"><div class="rail-kicker">Why this matters</div><p>{esc_fn(step["gotcha"])}</p></div>')
    return f'<aside class="rail rail--{esc_fn(mode)}">{"".join(cards)}</aside>'


def companion_md(step):
    if not has_companion(step):
        return []
    out = []
    if step.get("analogy"):
        out += [f"> **Analogy.** {step['analogy']}", ""]
    beats = step.get("beats") or []
    if beats:
        out += ["**Walkthrough beats**", ""]
        for idx, b in enumerate(beats, 1):
            rng = parse_line_range(b)
            span = f" (lines {rng[0]}-{rng[1]})" if rng else ""
            title = b.get("title") or f"Beat {idx}"
            note = f" - {b['note']}" if b.get("note") else ""
            out.append(f"{idx}. **{title}**{span}{note}")
        out.append("")
    ex = step.get("example")
    if isinstance(ex, dict) and (ex.get("in") or ex.get("out")):
        label = ex.get("label") or "Example"
        parts = ([f"In: `{ex['in']}`"] if ex.get("in") else []) + ([f"Out: `{ex['out']}`"] if ex.get("out") else [])
        out += [f"**{label}.** " + " -> ".join(parts), ""]
    if step.get("sketch"):
        out += ["```text", step["sketch"], "```", ""]
    if step.get("gotcha"):
        out += [f"> **Why this matters.** {step['gotcha']}", ""]
    return out


def merge_danger_html(danger, esc_fn):
    if not isinstance(danger, dict) or not (danger.get("door") or danger.get("blastRadius")):
        return ""
    door = str(danger.get("door", "two-way"))
    cls = "danger-pill one-way" if door == "one-way" else "danger-pill"
    bits = [f'<span class="{cls}">Door: {esc_fn(door)}</span>']
    if danger.get("blastRadius"):
        bits.append(f'<span><b>Blast radius:</b> <code>{esc_fn(danger["blastRadius"])}</code></span>')
    if danger.get("note"):
        bits.append(f'<span>{esc_fn(danger["note"])}</span>')
    return f'<div class="danger-box">{"".join(bits)}</div>'


def merge_danger_md(danger):
    if not isinstance(danger, dict) or not (danger.get("door") or danger.get("blastRadius")):
        return []
    out = ["## Merge danger", ""]
    if danger.get("door"):
        out.append(f"- **Door:** {danger['door']}")
    if danger.get("blastRadius"):
        out.append(f"- **Blast radius:** `{danger['blastRadius']}`")
    if danger.get("note"):
        out.append(f"- **Note:** {danger['note']}")
    return out + [""]


def main():
    ap = argparse.ArgumentParser(description="Inspect resolved beat schedules for walkthrough.json code/diff steps.")
    ap.add_argument("manifest", nargs="?", default="walkthrough.json", help="Path to walkthrough.json")
    args = ap.parse_args()
    if not os.path.exists(args.manifest):
        sys.exit(f"manifest not found: {args.manifest}")
    data = json.load(open(args.manifest, encoding="utf-8"))
    os.chdir(os.path.abspath(os.path.dirname(args.manifest) or "."))
    for idx, step in enumerate(data.get("steps", []), 1):
        tag = f"step {step.get('id', idx)}"
        probs = validate_step_visuals(step, tag)
        if probs:
            sys.exit("\n".join(probs))
        if step.get("kind") in ("diff", "code"):
            text = step.get("diff") or step.get("code") or ""
            nlines = len(text.split("\n"))
            dur = float(step.get("seconds") or 8)
            resolved = resolve_beats(step, [], dur, nlines)
            mostly = is_mostly_added(text) if step.get("kind") == "diff" else False
            print(f"{tag} ({step.get('kind')}): {nlines} lines, mostly_added={mostly}, beats={len(resolved)}")
            for rb in resolved:
                print(f"  t={rb['t']:5.2f}s  lines={rb['lines']}  scroll={rb['scroll_y']}  beat={rb['beat']}")


if __name__ == "__main__":
    main()
