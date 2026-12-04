# Package distribution

Verifies that `tools/package.sh` builds deterministic `.zip` and `.skill` archives alongside `dist/SHA256SUMS`.

## Sub-features

- `pre-package-validate`: Runs `python3 tools/validate.py` before archiving.
- `deterministic-zip`: Strips junk files, sets executable bits on scripts, normalizes timestamps, and writes `dist/pr-demo-walkthrough.zip` and `.skill`.
- `checksums`: Writes SHA-256 digests to `dist/SHA256SUMS`.

## How to get to it (user POV)

- Run `bash tools/package.sh` (or `wsl bash tools/package.sh` on Windows) from the repository root.

## Driving it with CLI

Preconditions: `zip` and `python3` available (WSL Ubuntu on Windows).

- **Build and verify archives:** Run `wsl bash tools/package.sh` -> exit 0, prints `SHA256SUMS`, `pr-demo-walkthrough.skill`, and `pr-demo-walkthrough.zip`.
- **Verify archive checksums:** Run `wsl bash -lc "cd dist && sha256sum -c SHA256SUMS"` -> both archives report `OK`.

## Gotchas

- Windows lacks native `zip` by default; run `tools/package.sh` through WSL (`wsl bash tools/package.sh`).
