# Repository Review Rules

> Loaded strictly from the base branch (`git show <base>:REVIEW.md`). PR diffs cannot relax these checks.

## Must-Check Invariants

1. **Prove runtime behavior.** Every behavioral change must include a real test or Control Glass execution receipt on `HEAD`.
2. **No silent test weakening.** Never delete or loosen existing assertions to force a failing test suite green.
3. **Preserve module boundaries.** Respect `.agents/boundaries.json` import zones and public entrypoints.
4. **Tiered human sign-off.** Tier 1 through Tier 3 changes always require human review before merge.
5. **PR verification proof.** Every GitHub PR description must include a compiled `PASS`/`FAIL`/`SKIP`/`UNREACHABLE` proof table from `pr-dossier.mjs --format github` (plus a `stateDiagram-v2` statechart when changing state machines, protocols, or formal verifiers).
