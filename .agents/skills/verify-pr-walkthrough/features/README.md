# PR Walkthrough verification map

This directory is the maintained source for verifying the user-facing CLI and rendering flows of `pr-demo-walkthrough`. Read this index before running checks, then follow the matching feature recipe.

## Baseline preconditions

- Run Doctor from the repository root (`$REPO = (Get-Location).Path`).
- Create a fresh `$WORK` copy (`%TEMP%\verify-pr-walkthrough-$RUN_ID`) and `$PROOF` directory (`%TEMP%\verify-pr-walkthrough-proof-$RUN_ID`).
- Pass a non-default `--port` (such as `8891`) to `build.py` so isolated runs never collide on port `8830`.
- Use `--tts none` in automated video verification unless specifically testing TTS narration backends.

## Driving conventions

- Keep commands literal and avoid mutating `examples/validate-orders/` or `dist/` during isolated verification runs.
- Run Python scripts with `py` on Windows and `python3` inside WSL, macOS, or Linux.
- Close `playwright-cli -s=walkthrough` during cleanup.

## Proof and skip reporting

- Capture command output, exit code, and generated file paths inside `$PROOF`.
- Verify generated files directly (`report.md`, `report.html`, `report.pdf`, extracted `walkthrough.mp4` frames) instead of assuming exit code `0` means visual layout is clean.
- If `playwright-cli` or `zip` is absent on a host, report the exact skipped step and unmet precondition rather than claiming full pass.

## Feature entry contract

Each feature file starts with an H1 title and one paragraph describing the user-visible behavior, followed by four H2 sections: `Sub-features`, `How to get to it (user POV)`, `Driving it with CLI`, and `Gotchas`.

## Features

- [Scaffold and validate](./scaffold-and-validate.md) covers `new-walkthrough.sh`, unit tests, `code_beats.py`, and `tools/validate.py`.
- [Report and PDF](./report-and-pdf.md) covers `build.py --no-video` rendering of Markdown, HTML, A4 PDF, and `SCRIPT.md`.
- [Video and beats](./video-and-beats.md) covers `build.py` slide generation, spotlight beats, captions, and frame extraction.
- [Package distribution](./package-dist.md) covers `tools/package.sh` deterministic archive creation and checksum verification.
