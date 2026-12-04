---
name: verify-pr-walkthrough
description: "Runtime verification skill for PR Demo Walkthrough: drives the CLI pipeline (scaffold, validator, report/PDF builder, video/beat renderer, and dist packager) against isolated temp workspaces and captures real output artifacts."
---

# Verify PR Walkthrough

Drives the real `pr-demo-walkthrough` scripts from an isolated disposable directory and captures rendered outputs, exit codes, and frame proofs. Use `py` on Windows (`python3` on macOS, Linux, or WSL).

## Launch

Each verification run creates a fresh temporary workspace so `examples/validate-orders/` and `dist/` stay clean unless explicitly regenerating repo outputs.

- **Disposable report/video workspace (PowerShell):**
  ```powershell
  $REPO = (Get-Location).Path
  $RUN_ID = [guid]::NewGuid().ToString("N").Substring(0, 8)
  $WORK = Join-Path $env:TEMP "verify-pr-walkthrough-$RUN_ID"
  $PROOF = Join-Path $env:TEMP "verify-pr-walkthrough-proof-$RUN_ID"
  New-Item -ItemType Directory -Force $PROOF | Out-Null
  Copy-Item -Recurse "$REPO\examples\validate-orders" $WORK
  ```
- **Isolated HTTP port:** `build.py` starts a local `ThreadingHTTPServer` on `--port <port>` (default `8830`). Always pass a free port such as `--port 8891` when driving concurrent or repeated runs.

## Doctor

Read-only environment check answering whether this machine can run report, PDF, video, and packaging flows:

```powershell
py --version
py -c "import PIL; print('PIL', PIL.__version__)"
ffmpeg -version | Select-Object -First 1
ffprobe -version | Select-Object -First 1
playwright-cli --version
py skills/pr-demo-walkthrough/scripts/code_beats.py --help
py .agents/skills/verify-pr-walkthrough/scripts/verify-pr-walkthrough.py
```

On Windows, verify WSL `zip` if running `tools/package.sh`:

```powershell
wsl bash -lc "which python3 zip"
```

## Drive

Read [`features/README.md`](./features/README.md) first, then follow the recipe for the feature you are proving:

- [Scaffold and validate](./features/scaffold-and-validate.md)
- [Report and PDF](./features/report-and-pdf.md)
- [Video and beats](./features/video-and-beats.md)
- [Package distribution](./features/package-dist.md)

## Evidence

Save all proof artifacts outside `$WORK` in `$PROOF` so cleanup never deletes evidence:

- Record exact commands, exit codes, stdout/stderr, and file sizes.
- For report/PDF runs, copy `report.md` and `report.html` (or `report.pdf`) to `$PROOF` and verify `.code-split`, `.codebox--new`, and `Door:` markers directly from the generated files.
- For video runs, extract real PNG frames from `walkthrough.mp4` with `ffmpeg` into `$PROOF` and inspect them visually.

## Cleanup

Delete the disposable temp directory and close any lingering Playwright walkthrough browser session without removing `$PROOF`:

```powershell
playwright-cli -s=walkthrough close 2>$null
Remove-Item -Recurse -Force $WORK -ErrorAction SilentlyContinue
Get-ChildItem $PROOF
```

## Helpers

- `.agents/skills/verify-pr-walkthrough/scripts/verify-pr-walkthrough.py`: Runs unit tests, formal beat invariants, and `tools/validate.py` (`py .agents/skills/verify-pr-walkthrough/scripts/verify-pr-walkthrough.py --help`).
- `skills/pr-demo-walkthrough/scripts/code_beats.py`: Validates `beats`, `example`, and `visual` fields and prints resolved beat timelines (`py skills/pr-demo-walkthrough/scripts/code_beats.py --help`).
- `skills/pr-demo-walkthrough/scripts/build.py`: Renders `report.md`, `report.html`, `report.pdf`, `SCRIPT.md`, `walkthrough.mp4`, and `walkthrough.srt` (`py skills/pr-demo-walkthrough/scripts/build.py --help`).
- `tools/validate.py`: Enforces Agent Skills spec, byte/line budgets, and manifest version parity (`py tools/validate.py`).
- `tools/package.sh`: Builds `dist/pr-demo-walkthrough.zip`, `.skill`, and `SHA256SUMS` (`wsl bash tools/package.sh`).
