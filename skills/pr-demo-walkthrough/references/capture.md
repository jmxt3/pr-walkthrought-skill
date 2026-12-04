# Capturing evidence

Run captures from inside the walkthrough folder so `.playwright/`, `shots/` and `audio/` stay together.

## Playwright CLI setup

```bash
npm install -g @playwright/cli@latest       # if global installs are denied: npm install -g --prefix ~/.npm-global @playwright/cli@latest
playwright-cli install --skills             # optional: adds Playwright's own skill for your agent (--skills=agents for .agents/skills, -g for home)
playwright-cli install                      # writes .playwright/cli.config.json (bundled Chromium) in the current folder
```

- "Chromium distribution 'chrome' is not found": run `playwright-cli install` in this folder, or pass `--browser=chromium` to `open`.
- `file:` URLs are blocked: serve local HTML with `python3 -m http.server <port>`.
- Fix the viewport (`playwright-cli resize 1280 720`) so every shot matches. Use `--device="iPhone 15"` or `--mobile` for mobile layouts.

## Core commands

```bash
playwright-cli open --browser=chromium http://localhost:3000/orders
playwright-cli resize 1280 720
playwright-cli snapshot --boxes                              # element refs (e5...) + bounding boxes
playwright-cli find "Save order"                             # grep the snapshot instead of dumping it
playwright-cli screenshot --filename=shots/01-before.png     # screenshot e5 = one element; --hires = 2x
playwright-cli click "getByTestId('save-btn')"               # also: fill, type, press, select, check, hover
playwright-cli --raw eval "el => el.textContent" "getByTestId('status')"   # exact value for the prove line
playwright-cli console                                       # console errors and warnings
playwright-cli requests                                      # network log with status codes; request <n> for one
playwright-cli state-save auth.json                          # reuse a login later with state-load (never commit or show it)
playwright-cli tracing-start / tracing-stop                  # full trace when a step is flaky
playwright-cli close
```

Targets can be snapshot refs (`e15`), CSS selectors, or Playwright locators such as `"getByRole('button', { name: 'Save' })"`.

Logged-in or SSO pages (GitHub, internal tools): `playwright-cli attach --extension=chrome --session=demo` or `playwright-cli attach --cdp=chrome` drives the user's own browser. Ask first; detach and close the tabs afterwards.

If the PR adds Playwright tests, run them as proof: `PLAYWRIGHT_HTML_OPEN=never npx playwright test`.

## Red markers (annotate.js)

`annotate.js` draws a red box, an arrow and a numbered label on each element you list, using the element's real bounding box, then you take the screenshot. Overlays ignore the mouse, so they never block clicks.

1. Edit the `MARKS` array at the top of `annotate.js`:
   ```js
   const MARKS = [
     { selector: '[data-testid=save-btn]', label: 'Click here', dir: 'right' },
     { selector: '[data-testid=status]',   label: 'Status now says Saved (HTTP 200)', dir: 'down' },
   ];
   ```
   `dir` is the side the arrow comes from (`down`, `up`, `left`, `right`). Pick the side with empty space.
2. `playwright-cli run-code --filename=annotate.js`
3. `playwright-cli screenshot --filename=shots/01-after.png`
4. Look at the image. If an arrow or label covers something important, change `dir` and repeat.

Numbers on the labels follow the order of `MARKS`; refer to them in the narration ("marker one is the Save button"). For a quick check rather than a presentation shot, `playwright-cli highlight "<locator>" --style="outline: 4px solid red"` also works, but it adds a small locator tooltip.

## Terminal, CLI and API output (snap.py)

Run the real command and keep the command line with its output:

```bash
printf '$ curl -s -X POST localhost:3000/orders -d "{}"\n' > shots/term.txt
curl -s -X POST localhost:3000/orders -d '{}' -w '\nHTTP %{http_code}\n' >> shots/term.txt
python3 snap.py shots/term.txt shots/term.html "HTTP 4|error"      # regex lines get a red outline
python3 -m http.server 8801 &
playwright-cli open --browser=chromium http://localhost:8801/shots/term.html
playwright-cli resize 960 420 && playwright-cli screenshot --filename=shots/03-api-400.png && playwright-cli close
```

Never paste output you did not capture. Redact tokens before saving `term.txt`.

## Before and after

Same scenario, same viewport, same data; the pair should differ only in the code under test.

1. Capture **After** first on the PR branch and confirm the scenario shows the behaviour.
2. Ask the user before touching their working tree, and only proceed if `git status --porcelain` is empty.
3. Check out only the modified files from the base branch, let hot reload pick them up, and capture **Before**:
   ```bash
   git diff --name-only --diff-filter=M origin/main...HEAD | xargs git checkout origin/main --
   sleep 10    # or wait for the dev server to reload
   # ...capture shots/NN-before.png...
   git diff --name-only --diff-filter=M origin/main...HEAD | xargs git checkout HEAD --
   git status --porcelain   # must be empty again
   ```
   Restrict the checkout to modified files: files added on the branch have no base version.
4. If Before cannot be reproduced, say so in the step and use a test that fails on base and passes on the branch as the evidence.

Make the symptom obvious: pick inputs that exaggerate the bug. A Before image identical to After usually means the checkout or reload did not take effect.

## Choosing what to capture

- One screenshot per claim. Crop to the relevant region with `screenshot e<ref>` when the page is large.
- Prefer real product screens; use a `diagram` only for structure that is not visible.
- Always end with proof that tests or CI pass: a terminal capture of the test run, or the PR checks page.
