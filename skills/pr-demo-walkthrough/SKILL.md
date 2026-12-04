---
name: pr-demo-walkthrough
description: Builds a demo of a pull request or finished coding task. Captures real evidence (Playwright browser screenshots, terminal and API output, code diffs, TLDraw diagrams), marks where to look with red boxes and arrows, writes what to say, and renders a professional report (Markdown, HTML, PDF) plus a narrated, captioned MP4 walkthrough video. Use when the user finishes a feature or fix, opens or updates a PR, or asks for a demo, walkthrough, PR video, presentation prep or visual report of what they built. Don't use for reviewing someone else's code for bugs (use a code-review skill) or for writing only a PR description.
license: MIT
compatibility: Needs a shell with Python 3.9+ and Pillow, ffmpeg, Node 18+ and the Playwright CLI (npm i -g @playwright/cli). Optional piper-tts and faster-whisper for an offline voice and word-timed captions; macOS say or an OpenAI or Gemini API key for other voices.
metadata:
  author: João Machete
  version: "1.1.0"
---

# PR Demo Walkthrough

Turn a PR (or uncommitted work) into a demo the author can present without surprises: what changed, how to test it, what proves it, where to look, and what to say. One manifest (`walkthrough.json`) plus captured evidence renders into:

- `report.md`, `report.html`, `report.pdf`: each step has **How to test**, **Prove** and **Interesting facts**
- `SCRIPT.md`: what to say and do, step by step
- `walkthrough.mp4` + `walkthrough.srt`: narrated slides with word-timed captions

## Paths used below

`SKILL_DIR` means the folder that contains this SKILL.md. Resolve it to an absolute path before running anything (for example, the directory of the SKILL.md file you just read). All scripts take `--help` and are meant to be run, not read.

```bash
bash "$SKILL_DIR/scripts/doctor.sh"                                 # what is installed / missing, with install commands
bash "$SKILL_DIR/scripts/new-walkthrough.sh" walkthrough/<branch>   # scaffold: build.py, code_beats.py, annotate.js, snap.py, tl-slide.js, walkthrough.json
```

## Principles

1. **Evidence over claims.** Every statement is backed by something captured in this run. Never fabricate screenshots, output or results.
2. **Script first, visuals second.** Write the narration as the author walking a colleague through the PR, then choose what is on screen for each beat.
3. **Show the code when the change is code.** Backend, library, config and refactor work gets `diff` steps, not text slides. Name files and functions.
4. **Never invent the why.** Motivation and trade-offs come from commits, the linked issue, the PR description or the author. If unknown, ask.
5. **Order by understanding, not by file.** Definitions before consumers; group small related changes; mention skipped boilerplate in one sentence.
6. **Skip generated noise.** Lockfiles, snapshots, generated API reports, changelogs, bundled assets, anything marked "DO NOT EDIT".
7. **Small and honest.** 3-7 steps; one idea per step. Say plainly what could not be demonstrated and give the fallback.
8. **Protect secrets.** Never capture tokens, cookies, customer data or `.env` values.
9. **Ground terms before code.** Introduce unfamiliar domain concepts before referencing them in code or narration, and keep narration in plain, active spoken English.
10. **One move per beat.** For any `diff` or `code` step longer than 8 lines, include 2-4 phrase-anchored `beats` (`when`, `lines`, `title`) plus at least one right-rail aid (`analogy`, `example`, `sketch`, or `gotcha`) so every spoken sentence highlights or updates something on screen.

## Workflow

### 1. Check the environment and gather context (no questions yet)

- Run `doctor.sh`. If the user's app runs on their machine and you are in a sandbox, test reachability first (`curl -sI http://localhost:<port>`). If it is unreachable, build everything that does not need the live app and hand the user the exact capture commands to run (a capture kit), then finish from their screenshots.
- Read `git status`, `git log <base>..HEAD --oneline`, `git diff <base>...HEAD --stat`, the meaningful diffs, the PR body and linked issue (`gh pr view <n> --json title,body,commits`), README / package.json / Makefile for run and test commands, and the tests that changed.
- Count lines by area for the LOC table: `git diff --numstat <base>...HEAD`.

### 2. Ask (one batch, at most 3 questions, only what you cannot infer)

1. Outputs: report (MD/HTML/PDF), video (narrated or captions only), PR attachments. Default: all of the report plus the video.
2. Audience and length: reviewers, stakeholders or demo day; about 3 or 5-7 minutes.
3. How to run it: URL or port, start command, seed data, test account (names only).

### 3. Write the brief, then the manifest

Brief, grouped so any developer understands it: type, goal ("In order to X, this PR does Y"), before, after, what changed by area, the provable claims, risks and follow-ups, prerequisites. Show it and continue unless redirected.

Then fill `walkthrough.json` from the template the scaffold created. Each step has a `kind` (`compare`, `screenshot`, `diff`, `code`, `diagram`), a `claim`, its evidence, `narration` (spoken: numbers and symbols as words), `howToTest`, `prove` and `facts`. Full schema and an example: [references/manifest.md](references/manifest.md).

### 4. Capture evidence

| Change | Step kind and capture |
|---|---|
| Web UI or user flow | `compare`: before/after Playwright screenshots with red markers |
| API or backend endpoint | `screenshot` of the real request/response (terminal) plus a `diff` step |
| CLI tool | `screenshot` of the terminal capture |
| Library, logic, config, refactor | `diff` or `code` step plus test output as proof |
| Architecture or data flow | `diagram`: a TLDraw slide |
| GitHub-side proof | `screenshot` of the PR page or checks (logged-in browser) |

Always include one proof that tests or CI pass.

- Browser screenshots, markers and before/after procedure: [references/capture.md](references/capture.md). In short: `playwright-cli open --browser=chromium <url>`, `resize 1280 720`, `screenshot --filename=shots/01-before.png`, act, edit `MARKS` in `annotate.js`, `run-code --filename=annotate.js`, `screenshot --filename=shots/01-after.png`.
- Terminal and API output: `python3 snap.py shots/term.txt shots/term.html "HTTP 4|error"`, then screenshot the page (same reference).
- Diagrams: `bash "$SKILL_DIR/scripts/tldraw-setup.sh"` once, edit `SLIDE` in `tl-slide.js`, run it with `playwright-cli`: [references/diagrams.md](references/diagrams.md).
- Diffs and code need no screenshot: `diff`/`code` steps are rendered with syntax highlighting in the report and the video.

Before/after must use the same scenario, viewport and data. Get "before" from the base branch by checking out only the modified files, and only on a clean working tree after asking the user (exact commands in capture.md).

### 5. Build

```bash
cd walkthrough/<branch>
python3 build.py --no-video          # fast: report.md, report.html, report.pdf, SCRIPT.md
python3 build.py                     # everything, including walkthrough.mp4 + walkthrough.srt
```

Voice selection is automatic (OpenAI key, then Gemini key, then macOS `say`, then offline Piper, else a silent captioned video). Force one with `--tts piper|say|openai|gemini|none` and `--voice <name>`. Ask before using a paid API and never invent keys. Options, caption timing, internals and tuning: [references/video.md](references/video.md).

### 6. Verify (do not skip)

- Every claim has evidence from this run; "How to test" commands were run, or are marked as not run.
- Look at every final image and `build/contact-sheet.png`: markers on the right element, nothing important covered, no secrets, no error pages.
- Before/after differ only in the code under test. Identical pairs usually mean the base checkout did not take effect.
- Video: spot-check 2-3 frames (`ffmpeg -ss <t> -i walkthrough.mp4 -frames:v 1 f.png`); captions readable and in sync; audio present.
- PDF: rasterize the first pages (`pdftoppm -r 60 -png report.pdf p`) and check the layout.
- Restore what you changed: base-branch checkouts, temporary servers, `playwright-cli close-all`.

### 7. Report back

Short: the files produced and where, any step that could not be proven live, the voice used, and the one thing to rehearse most. Offer to re-run when the PR changes. Optional extras (PR attachments with `gh`, a PR description draft, live screen recordings): [references/pr-extras.md](references/pr-extras.md).

## Gotchas

- `playwright-cli` defaults to the Chrome channel: pass `--browser=chromium` or run `playwright-cli install` in the walkthrough folder.
- `file:` URLs are blocked: serve local HTML with `python3 -m http.server <port>` (in the same shell command as the capture if background processes do not survive).
- Missing Linux libraries for Chromium, OOM during video assembly and other environment problems: [references/troubleshooting.md](references/troubleshooting.md).

## Files in this skill

| Path | Purpose |
|---|---|
| `scripts/doctor.sh` | Dependency check with install hints |
| `scripts/new-walkthrough.sh` | Scaffold a walkthrough folder |
| `scripts/build.py` | Manifest to report, PDF, script, video and captions |
| `scripts/code_beats.py` | Beat schedule resolver, spotlight styles and companion cards |
| `scripts/annotate.js` | Red boxes, arrows and numbered labels on a live page |
| `scripts/snap.py` | Terminal output as a styled, markable page |
| `scripts/tldraw-setup.sh`, `scripts/tl-slide.js` | Headless TLDraw diagram slides |
| `assets/walkthrough.template.json` | Manifest template |
| `references/*.md` | Manifest schema, capture, diagrams, video, extras, troubleshooting |
