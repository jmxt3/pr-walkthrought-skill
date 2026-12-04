#!/usr/bin/env python3
"""Bounded exhaustive formal invariant checker for skills/pr-demo-walkthrough/scripts/code_beats.py.

  python3 .agents/skills/verify-beats-formal/scripts/verify_beats_invariants.py [--help]

Imports validate_step_visuals, is_mostly_added, match_phrase_time, and resolve_beats
directly from code_beats.py and checks 6 invariants (I1-I6) across generated state spaces.
"""
import argparse
import itertools
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
SCRIPTS_DIR = os.path.join(ROOT, "skills", "pr-demo-walkthrough", "scripts")
sys.dont_write_bytecode = True
sys.path.insert(0, SCRIPTS_DIR)

import code_beats as cb


def fail(inv_id, harm, detail):
    print(f"FAIL [{inv_id}] {harm}", file=sys.stderr)
    print(f"  counterexample: {detail}", file=sys.stderr)
    sys.exit(1)


def check_i1_to_i4():
    counts = {"I1": 0, "I2": 0, "I3": 0, "I4": 0}
    words = [
        {"w": "We", "s": 0.1, "e": 0.3},
        {"w": "validateOrder()", "s": 0.4, "e": 1.0},
        {"w": "first,", "s": 1.0, "e": 1.3},
        {"w": "then", "s": 2.0, "e": 2.2},
        {"w": "return", "s": 2.3, "e": 2.7},
        {"w": "400.", "s": 2.7, "e": 3.2},
    ]
    timing_specs = [
        {},
        {"when": "validateOrder first"},
        {"when": "return 400"},
        {"when": "unmatched phrase"},
        {"at": 0.0},
        {"at": 0.5},
        {"at": 1.0},
    ]
    nlines_opts = [6, 16, 24]
    durations = [1.5, 4.0, 12.0]
    leads = [0.0, 0.6]

    for n_beats in (1, 2, 3, 4):
        for combo in itertools.product(timing_specs, repeat=n_beats):
            for nlines in nlines_opts:
                step_beats = []
                for idx, spec in enumerate(combo):
                    lo = min(nlines, 1 + idx * 2)
                    hi = min(nlines, lo + 1)
                    b = dict(spec)
                    b["lines"] = [lo, hi]
                    step_beats.append(b)
                code_text = "\n".join(f"line_{i}" for i in range(1, nlines + 1))
                step = {"kind": "code", "code": code_text, "beats": step_beats}
                probs = cb.validate_step_visuals(step, "formal")
                if probs:
                    fail("I3", "Validator rejected a bounded valid step.", {"step": step, "probs": probs})

                for dur in durations:
                    for lead in leads:
                        for wlist in ([], words):
                            res = cb.resolve_beats(step, wlist, dur, nlines, lead=lead)
                            counts["I1"] += 1
                            counts["I2"] += 1
                            counts["I3"] += 1
                            counts["I4"] += 1

                            if [b["beat"] for b in sorted(res, key=lambda x: x["beat"])] != list(range(n_beats)):
                                fail("I4", "Resolved beats lost or duplicated a beat index.", {"n_beats": n_beats, "res": res})

                            prev_t = -1.0
                            for item in res:
                                t = item["t"]
                                if not (0.0 <= t <= dur):
                                    fail("I1", "Resolved timestamp fell outside [0, duration].", {"dur": dur, "lead": lead, "item": item, "combo": combo})
                                if prev_t >= 0.0:
                                    if t < prev_t:
                                        fail("I1", "Resolved timestamps decreased.", {"dur": dur, "res": res})
                                    if prev_t + 0.25 <= dur and t <= prev_t:
                                        fail("I1", "Distinct beats collapsed onto the same timestamp despite headroom.", {"dur": dur, "res": res})
                                prev_t = t

                                if item["scroll_y"] < 0 or (nlines <= 16 and item["scroll_y"] != 0):
                                    fail("I2", "Scroll offset was negative or scrolled a short <=16-line snippet.", {"nlines": nlines, "item": item})

                                rng = item["lines"]
                                if rng is not None and not (1 <= rng[0] <= rng[1] <= nlines):
                                    fail("I3", "Resolved line range escaped 1..nlines.", {"nlines": nlines, "item": item})

    for line in (0, 1, 4, 12, 30):
        for at in (0.0, 0.4, 1.0):
            legacy = {"focus": [{"line": 0, "at": 0.0}, {"line": line, "at": at}]}
            res = cb.resolve_beats(legacy, [], 10.0, 40)
            counts["I2"] += 1
            if any(r["scroll_y"] < 0 for r in res):
                fail("I2", "Legacy focus produced negative scroll offset.", {"legacy": legacy, "res": res})
    return counts


def check_i5():
    checked = 0
    base_words = [
        {"w": "Call", "s": 0.2},
        {"w": "validateOrder(),", "s": 0.6},
        {"w": "then", "s": 1.1},
        {"w": "validate-input", "s": 1.5},
        {"w": "400!", "s": 2.0},
    ]
    queries = [
        "call",
        "validateOrder",
        "validateOrder then",
        "validate input 400",
        "400",
        "not present",
        "call 400",
        "---",
    ]
    for q in queries:
        for perm in itertools.permutations(base_words, 3):
            wlist = list(perm)
            checked += 1
            got = cb.match_phrase_time(q, wlist)
            q_toks = re.findall(r"[a-z0-9]+", q.lower())
            if got is None:
                continue
            tokens, starts = [], []
            for entry in wlist:
                for tok in re.findall(r"[a-z0-9]+", entry["w"].lower()):
                    tokens.append(tok)
                    starts.append(float(entry["s"]))
            valid_starts = [
                starts[i]
                for i in range(len(tokens) - len(q_toks) + 1)
                if tokens[i : i + len(q_toks)] == q_toks
            ]
            if not valid_starts or got != valid_starts[0]:
                fail("I5", "Phrase matcher returned a timestamp without a contiguous normalized token match.", {"q": q, "words": wlist, "got": got, "valid": valid_starts})
    return checked


def check_i6():
    checked = 0
    headers = ("@@ -1,3 +1,4 @@", "+++ b/file.ts", "--- a/file.ts", "")
    for n_ctx in range(0, 4):
        for n_add in range(0, 8):
            for n_del in range(0, 3):
                for hdr in headers:
                    lines = ([hdr] if hdr else []) + [" ctx"] * n_ctx + ["+add"] * n_add + ["-del"] * n_del
                    diff_text = "\n".join(lines)
                    checked += 1
                    got = cb.is_mostly_added(diff_text)
                    content_n = n_ctx + n_add + n_del
                    expected = content_n >= 4 and n_del == 0 and (n_add / content_n) >= 0.85
                    if got != expected:
                        fail("I6", "De-greening classifier disagreed with safety predicate.", {"n_ctx": n_ctx, "n_add": n_add, "n_del": n_del, "got": got, "expected": expected})
    return checked


def main():
    ap = argparse.ArgumentParser(description="Bounded formal invariant checker for code_beats.py")
    ap.parse_args()
    c14 = check_i1_to_i4()
    c5 = check_i5()
    c6 = check_i6()
    print(f"PASS I1={c14['I1']} I2={c14['I2']} I3={c14['I3']} I4={c14['I4']} I5={c5} I6={c6}")


if __name__ == "__main__":
    main()
