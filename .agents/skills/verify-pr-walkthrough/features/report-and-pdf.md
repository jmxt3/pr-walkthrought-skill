# Report and PDF

Verifies that `build.py --no-video` transforms a manifest into `report.md`, `report.html`, `report.pdf`, and `SCRIPT.md` with visual code split cards and `mergeDanger` badges.

## Sub-features

- `markdown-script`: Writes `report.md` and `SCRIPT.md` with companion analogies, beats, and merge-danger summary.
- `html-split`: Writes self-contained `report.html` with `.code-split`, `.codebox--new`, and base64-inlined images.
- `pdf-export`: Serves `report.html` over local HTTP and prints A4 `report.pdf` via `playwright-cli`.

## How to get to it (user POV)

- Run `py <skill>/scripts/build.py --no-video --port <port>` inside a walkthrough directory.

## Driving it with CLI

Preconditions: `$WORK` contains a copy of `examples/validate-orders` and `$PROOF` exists.

- **Build report and PDF:** Run `Push-Location $WORK; py "$REPO\skills\pr-demo-walkthrough\scripts\build.py" --no-video --port 8891; Pop-Location` -> exit 0, logs `report.md, report.html, SCRIPT.md written` and `report.pdf written`.
- **Verify outputs:** Copy `report.md`, `report.html`, and `report.pdf` to `$PROOF` -> assert non-empty PDF (`> 100 KB`), `.code-split` and `codebox--new` in `report.html`, and `## Merge danger` in `report.md`.

## Gotchas

- `playwright-cli` blocks `file://` URLs, so `build.py` binds `127.0.0.1:<port>`. Always pass a distinct `--port` if another build server is active.
- On Windows, `build.py` normalizes `ROOT` slashes (`ROOT_JS`) before interpolating into Playwright JS files.
