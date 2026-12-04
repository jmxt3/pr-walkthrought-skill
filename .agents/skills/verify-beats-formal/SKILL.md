---
name: verify-beats-formal
description: "Formal invariant verifier for PR Demo Walkthrough's beat scheduler and diff classifier (code_beats.py). Use when editing beat timing, line spotlighting, phrase matching, or all-added diff classification."
---

# Verify Beats Formal

Exhaustively checks six invariants across bounded generated inputs directly against the real exported functions in [`skills/pr-demo-walkthrough/scripts/code_beats.py`](../../../skills/pr-demo-walkthrough/scripts/code_beats.py).

## Coverage and Sync Commit

- **Sync commit:** `7538d69` (plus working-tree verification on `code_beats.py`)
- **Covered file:** `skills/pr-demo-walkthrough/scripts/code_beats.py`
- **Covered functions:** `validate_step_visuals`, `is_mostly_added`, `match_phrase_time`, `resolve_beats`
- **Tool chosen:** Zero-dependency Python bounded state-space runner (`scripts/verify_beats_invariants.py`) importing the production module directly so hand-model drift is impossible.

## Verified Invariants and Bounds

| ID | Plain-English Property | Harm Prevented | Bounds and Assumptions |
|---|---|---|---|
| `I1` | Every beat timestamp stays within `[0, duration]` and never moves backward | Broken ffmpeg state durations or skipped beats | `1..4` beats, `duration in {1.5, 4.0, 12.0}`, `lead in {0.0, 0.6}` (assumes `duration >= lead` when `word_timings` is non-empty) |
| `I2` | Scroll offsets are never negative, and snippets with 16 or fewer lines never scroll | Off-screen code clipping or jitter on short snippets | `nlines in {6, 16, 24}`, legacy `focus` lines in `{0, 1, 4, 12, 30}` |
| `I3` | Every resolved spotlight line range satisfies `1 <= lo <= hi <= nlines` | Out-of-bounds `[data-line]` selectors leaving all lines dimmed | Validated `diff`/`code` steps passing `validate_step_visuals()` |
| `I4` | Every authored beat index `0..N-1` appears once in the resolved timeline | Missing or duplicated stepper highlights | `1..4` beats across all timing combinations |
| `I5` | Phrase matches only succeed on contiguous normalized token matches and return an actual word timestamp | Mis-timed spotlight transitions | 3-word permutations across 5 words and 8 query shapes |
| `I6` | All-added classification never triggers when `-` deletions exist or under 4 content lines | Hiding deleted red lines in mixed diffs | `0..3` context, `0..7` additions, `0..2` deletions, 4 header forms |

**Not covered:** HTML/CSS rendering in Playwright, `ffmpeg` video encoding, and calls where `duration < lead` with non-empty `word_timings` (excluded because `build.py` sets `dur >= LEAD + TAIL`).

## How to Run

```powershell
py .agents/skills/verify-beats-formal/scripts/verify_beats_invariants.py
```

- **Exit 0:** Prints `PASS I1=... I2=... I3=... I4=... I5=... I6=...`.
- **Exit 1:** Prints `FAIL [<ID>]` plus the exact minimal counterexample.

## Interpreting Failures and Updating

1. If a failure reports a real invariant violation in `code_beats.py`, keep the finding and report the counterexample rather than weakening the invariant.
2. If you intentionally change a scheduling rule (such as `is_mostly_added` threshold `0.85` or `nlines <= 16`), update `scripts/verify_beats_invariants.py` and this `SKILL.md` only after confirming the new contract.
3. Update the `Sync commit` line above only after confirming `code_beats.py` passes at the new commit.
4. Use `/maintain-formal-verification-skill` to keep this skill aligned after changes that bypassed it.
