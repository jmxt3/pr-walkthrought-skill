# Changelog

## 1.1.0 - 2026-12-03

Visual code walkthrough upgrade.

- 60/40 split code and diff layout with optional right-rail companion cards (`analogy`, `example`, `sketch`, `visual`, `gotcha`, and numbered walkthrough `beats`).
- Phrase-anchored spotlight beats (`when` matched against `faster-whisper` or proportional word timings) that dim inactive lines and highlight the active lines and stepper item in sync with narration.
- Clean green left-gutter styling for all-added diff hunks instead of flat green row fills.
- Optional `mergeDanger` (`door` and `blastRadius`) section in Markdown, HTML, and PDF reports.
- Extracted `scripts/code_beats.py` helper module with `--help` schedule diagnostics, updated `new-walkthrough.sh`, skill instructions, manifest docs, template, and `examples/validate-orders/`.

## 1.0.0 - 2026-12-01

First shareable release.

- Skill in the open Agent Skills format: lean `SKILL.md` plus `scripts/`, `references/`, `assets/`.
- Report in Markdown, HTML and PDF with How to test, Prove and Interesting facts per step.
- Narrated video with word-timed captions, step title cards, diff focus pans and crossfades; voices from OpenAI, Gemini, macOS `say` or offline Piper.
- Capture helpers: red-marker overlay (`annotate.js`), terminal capture (`snap.py`), TLDraw diagram slides.
- `doctor.sh` dependency check and `new-walkthrough.sh` scaffold.
- `install.sh` for Claude Code, Codex, Antigravity, Gemini CLI, Cursor and Copilot (user or project scope); `--agy` installs into Antigravity as a plugin through `agy plugin install`.
- `docs/antigravity.md`: Antigravity install guide (plugin with `agy`, plain skill folder, App and IDE, management, troubleshooting).
- Claude Code plugin marketplace and Antigravity plugin manifests; `dist/` archive for Claude desktop and claude.ai.
