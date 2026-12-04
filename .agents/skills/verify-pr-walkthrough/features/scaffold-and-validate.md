# Scaffold and validate

Verifies that a fresh walkthrough folder scaffolds with every required script and passes repository spec checks and unit tests.

## Sub-features

- `scaffold-folder`: `new-walkthrough.sh` creates `shots/`, `audio/`, scripts (`build.py`, `code_beats.py`, `annotate.js`, `snap.py`, `tl-slide.js`), and `walkthrough.json`.
- `beat-cli`: `code_beats.py` validates beat line bounds and prints resolved schedules.
- `repo-validator`: `tools/validate.py` checks frontmatter, byte/line budgets, links, and version parity.
- `unit-suite`: `tests/test_code_beats.py` verifies beat math, phrase matching, and HTML/Markdown output.

## How to get to it (user POV)

- Run `bash skills/pr-demo-walkthrough/scripts/new-walkthrough.sh <dest>` from any repo.
- Run `py skills/pr-demo-walkthrough/scripts/code_beats.py <manifest>`.
- Run `py tools/validate.py` and `py -m unittest discover -s tests -v`.

## Driving it with CLI

Preconditions: Bash (`wsl bash` or Git Bash) and `py` on `PATH`.

- **Scaffold new folder:** Run `wsl bash skills/pr-demo-walkthrough/scripts/new-walkthrough.sh "/tmp/wt-$RUN_ID"` -> verify `code_beats.py`, `build.py`, and `walkthrough.json` exist in `/tmp/wt-$RUN_ID`.
- **Inspect beat schedule:** Run `py skills/pr-demo-walkthrough/scripts/code_beats.py examples/validate-orders/walkthrough.json` -> exit 0, prints `beats=4` for `step 02` and `mostly_added=True` for `step 03`.
- **Run unit suite and validator:** Run `py -m unittest discover -s tests -v && py tools/validate.py` -> all tests pass and validator reports `0 error(s), 0 warning(s)`.

## Gotchas

- `tests/` imports `code_beats.py`; both `test_code_beats.py` and `build.py` set `sys.dont_write_bytecode = True` so `__pycache__/` is not written inside `skills/`. If another command creates `__pycache__/`, `tools/validate.py` fails until it is removed.
