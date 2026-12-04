# Extras: PR attachments, PR description, live recordings

All optional. Ask before posting anything to GitHub.

## Attach evidence to the PR

`gh` 2.99+ uploads images and videos with `--attach` on `gh pr create`, `gh pr edit`, `gh pr comment`:

```bash
gh pr comment 123 --body "Before/after of the fix." --attach ./shots/01-before.png --attach ./shots/01-after.png
gh pr comment 123 --body "Walkthrough video." --attach ./walkthrough.mp4
```

- Images up to 10 MB; videos up to 10 MB on free plans and 100 MB on paid plans.
- To place an attachment inline, reference it in the body as `![Before](/abs/path/before.png)` as the only content of its paragraph, directly under its heading; `gh` rewrites the path to the uploaded URL.
- For PR attachments, prefer short clips (under 10 seconds) and no burned-in labels; the headings say which is which.

## PR description draft

Write for a reviewer who knows the codebase but has not read the diff. Short, most important first, never restating the diff.

For bug fixes and improvements:

```md
This PR fixes a bug where <symptom a user or developer would hit>.

### Before
<what the code did and why that produced the symptom; name the function at fault>

### After
<what the code does now>

### Implementation notes
<optional: decisions, trade-offs, follow-ups deliberately left out>

### Test plan
- [x] Unit tests (the new test fails on main and passes here)

### Code changes
| Section   | LOC change |
| --------- | ---------- |
| Core code | +42 / -6   |
| Tests     | +58 / -0   |
```

For features: open with "In order to X, this PR does Y", where X is the real situation that made the work necessary, then the shape of the solution, then API decisions and a short before/after snippet if an API changed.

Rules: never invent the motivation (ask), preserve any human-written note at the top of an existing description byte for byte, sentence case, no AI attribution.

## Live screen recordings

For an interaction that a still image cannot show (drag, animation, multi-step flow):

```bash
playwright-cli open --browser=chromium http://localhost:3000/orders && playwright-cli resize 1280 800
playwright-cli video-start shots/flow.webm --cursor
playwright-cli video-chapter "Saving an order" --description="Click Save and watch the status" --duration=1500
playwright-cli video-show-actions --duration=800 --position=top-right --highlight-style="outline: 3px solid red"
# ...perform the actions with click / fill / press...
playwright-cli video-stop
ffmpeg -i shots/flow.webm -c:v libx264 -pix_fmt yuv420p shots/flow.mp4
```

Share the clip next to the walkthrough or attach it to the PR. For a polished scripted recording with pauses, chapter cards and sticky callouts, write a `run-code` script using `page.screencast.start / showActions / showChapter / showOverlay / stop` (see Playwright's playwright-cli skill, `references/video-recording.md`).
