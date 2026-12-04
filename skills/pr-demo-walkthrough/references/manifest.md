# walkthrough.json reference

Everything the builder renders comes from this one file. `scripts/new-walkthrough.sh` copies a commented starting point from `assets/walkthrough.template.json`. Paths are relative to the walkthrough folder.

## Top level

| Field | Required | Used for |
|---|---|---|
| `title` | yes | Report title, video intro card |
| `pr` | yes | Link in the report; `repo` and `number` are derived from it if omitted |
| `repo`, `number` | no | Badges, footer ("acme/shop #123") |
| `type` | yes | `bugfix`, `feature`, `improvement`, `refactor`, `infra`, `docs` (shown as a badge) |
| `author`, `date`, `branch`, `base`, `status` | no | Report header and video intro |
| `brand` | no | Footer and outro of the video (defaults to `repo`) |
| `narration_style` | no | Style instructions passed to cloud voices |
| `summary.goal` / `.before` / `.after` | yes | Summary cards in the report |
| `summary.intro` / `.closing` | no | Spoken intro and recap in the video (the closing slide lists every step's `claim`) |
| `changes[]` | no | "What changed" table: `{area, files, what}` |
| `loc[]` | no | LOC table: `{section, add, del}`; rows should add up to the PR total |
| `steps[]` | yes | The demo, in presentation order |
| `risks[]`, `checklist[]` | no | Closing sections of the report |
| `mergeDanger` | no | `{door, blastRadius, note}` (`door`: `"one-way"` or `"two-way"`) rendered before Risks |
| `whisper_model`, `gemini_model` | no | Override `base.en` / the Gemini TTS model |

## Steps

Common fields:

| Field | Notes |
|---|---|
| `id` | `"01"`, `"02"`... also the narration file name (`audio/<id>.wav`) |
| `kind` | `compare`, `screenshot`, `diff`, `code` or `diagram` (`diagram` renders like `screenshot`) |
| `title` | Short, plain; becomes the step card and the video title card |
| `claim` | The one thing this step proves |
| `narration` | 2-4 spoken sentences. Only in SCRIPT.md and the video, never in the report |
| `howToTest[]` | Exact, copy-pasteable actions, in order |
| `prove` | The evidence line: exact value, status code, test name or count |
| `facts[]` | Interesting facts: design decisions, trade-offs, a likely question answered in one line |
| `seconds` | Slide length when there is no narration (default 4) |

Evidence by kind:

| Kind | Fields |
|---|---|
| `compare` | `before`, `after` (image paths) |
| `screenshot`, `diagram` | `shot` (image path) |
| `diff` | `filename`, `language`, `diff` (unified diff text starting at `@@`, relevant hunks only, no `diff --git` / `---` / `+++` headers) |
| `code` | `filename`, `language`, `code` (plain source) |

Optional `focus` on `diff`/`code` steps scrolls the video viewport: `[{"line": 0, "at": 0}, {"line": 18, "at": 0.4}]` (0-indexed line, `at` = fraction of the slide). Without it, diffs longer than 20 lines auto-focus on the first and last changed lines.

### Visual companion & spotlight beats (`diff` and `code`)

Adding any of these optional fields switches the slide and report card into a 60/40 split layout with the code on the left and companion cards on the right:

| Field | Type | Purpose |
|---|---|---|
| `analogy` | string | Everyday comparison (1-2 sentences) shown in a blue card |
| `example` | object | `{label, in, out}` concrete input/output example |
| `sketch` | string | Compact pseudocode or call tree shown alongside raw code |
| `visual` | string | Path to a companion diagram or screenshot |
| `gotcha` | string | Amber callout explaining why a naive version fails |
| `beats[]` | array | Ordered spotlight steps: `{when, lines, title, note, at}` |

- **`lines`**: 1-indexed inclusive `[start, end]` line numbers in the `diff` or `code` string (`"line": n` is shorthand for `[n, n]`). Inactive lines dim automatically.
- **`when`**: Spoken phrase matched against `faster-whisper` (or proportional) word timings so the highlight advances on that exact word. Falls back to `at` (`0.0`-`1.0` fraction) or even spacing across the slide.
- When a `diff` hunk has 4+ lines and at least 85% are `+` additions with no `-` deletions, `build.py` swaps the solid pale-green background for a clean green left gutter so spotlighted lines stand out. Inspect resolved beat timings with `python3 code_beats.py walkthrough.json`.

## Writing good narration

- Spell out what a voice would mangle: "four hundred" not "400", "create dot t s" not "create.ts", "validate Order" for camelCase if the voice runs words together.
- Captions keep the script's own words; only the timing comes from speech recognition.
- Do not put markup such as `[pause]` in the text; some voices read it aloud.
- 25-60 words per step reads naturally (about 10-25 seconds).

## Diff text

```bash
git diff origin/main...HEAD -U3 -- src/orders/create.ts | sed -n '/^@@/,$p'
```

Paste the hunk into `diff` as one JSON string (`\n` line breaks). Keep each step to about 30 lines; split larger changes into several steps.

## Example

```json
{
  "title": "Validate orders server-side",
  "pr": "https://github.com/acme/shop/pull/123",
  "type": "bugfix", "author": "Jane Doe", "date": "2026-12-01", "branch": "fix/validate-orders", "base": "main",
  "status": "CI green · 2 approvals", "brand": "Acme Shop",
  "summary": {
    "goal": "Bad input used to crash POST /orders with a 500. The API now validates first and returns a clear 400.",
    "before": "createOrder() inserted req.body straight into the database; a missing quantity threw inside the insert.",
    "after": "validateOrder() runs before the insert. Invalid payloads return 400 with a specific error.",
    "intro": "This pull request adds server-side validation to the orders endpoint, so bad input returns a clear four hundred instead of a five hundred.",
    "closing": "To recap: orders are validated before they touch the database, and the happy path is unchanged."
  },
  "changes": [{"area": "API", "files": "src/orders/create.ts", "what": "Call validateOrder() before insert"}],
  "loc": [{"section": "Core code", "add": 42, "del": 6}, {"section": "Tests", "add": 58, "del": 0}],
  "steps": [
    {"id": "01", "kind": "compare", "title": "Saving a valid order still works", "claim": "The happy path is unchanged.",
     "before": "shots/01-before.png", "after": "shots/01-after.png",
     "narration": "Let's start with the happy path. When I click Save, the status reads Saved with HTTP two hundred, exactly as before.",
     "howToTest": ["npm run dev, open http://localhost:3000/orders", "Click Save order"],
     "prove": "Status changes from Idle to Saved (HTTP 200); request log shows POST /orders → 201.",
     "facts": ["Client-side checks stay; the server is now the source of truth."]},
    {"id": "02", "kind": "diff", "title": "The change in createOrder()", "claim": "Invalid payloads return 400 before the insert.",
     "filename": "src/orders/create.ts", "language": "ts",
     "diff": "@@ -12,6 +12,12 @@\n   const body = req.body;\n-  const order = await db.orders.insert(body);\n+  const parsed = validateOrder(body);\n+  if (!parsed.ok) return res.status(400).json({ error: parsed.error });\n+  const order = await db.orders.insert(parsed.value);",
     "narration": "Instead of inserting the body directly, we call validate Order first and return a four hundred on failure.",
     "howToTest": ["Open src/orders/create.ts in Files changed", "npm test -- create.test.ts"],
     "prove": "3 new tests pass here; the error cases fail on main.", "facts": []}
  ],
  "risks": ["Legacy lowercase SKUs are rejected; migration in a separate PR."],
  "checklist": ["npm run dev on port 3000 with seed data", "PR open on Files changed, create.ts expanded"]
}
```

A complete, rendered example lives in the repository under `examples/validate-orders/`.
