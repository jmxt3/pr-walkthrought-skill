# Domain Glossary

> Keep shared domain nouns and entity boundaries canonical across specs, types, and UI copy.

| Term | Canonical Meaning | Avoid / Do Not Confuse With |
|---|---|---|
| Workspace | Active repository root directory under verification | Plugin install directory |
| Walkthrough Manifest | `walkthrough.json` file driving report, script, and video rendering | Generated HTML/MP4 artifacts |
| Beat | Timed spotlight step inside a `diff` or `code` slide highlighting 1-indexed `lines` | Legacy viewport-only `focus` pan |
| Companion Rail | Right-hand 40% panel rendering `analogy`, `beats`, `example`, `sketch`, `visual`, and `gotcha` | Full-width raw diff viewport |
| All-Added Diff | Diff hunk with 4+ content lines, zero `-` lines, and >=85% `+` lines using a green left gutter | Mixed `+`/`-` diff with full row fills |
| Distribution Bundle | Reproducible `dist/pr-demo-walkthrough.zip` and `.skill` archive built by `tools/package.sh` | Unpackaged `skills/` working folder |
| Evidence Bundle | Deterministic `evidence.json` bound to `HEAD` SHA | Unverified prose test claims |
