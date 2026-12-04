# Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `Chromium distribution 'chrome' is not found` | playwright-cli defaults to the Chrome channel. Run `playwright-cli install` in the walkthrough folder (bundled Chromium) or add `--browser=chromium` to `open`. |
| `Access to "file:" protocol is blocked` | Serve the folder: `python3 -m http.server 8801`, then open `http://localhost:8801/...`. |
| `net::ERR_CONNECTION_REFUSED` on localhost | The server is not running, or it was started in a shell that already exited. Start it in the same command as the capture: `(python3 -m http.server 8801 &) ; sleep 1; playwright-cli open ...`. |
| The user's app on localhost is unreachable from the agent | The agent runs in a sandbox or on another machine. Build what does not need the app, give the user the exact capture commands, and finish from their screenshots. |
| `error while loading shared libraries: libXdamage.so.1` (Linux) | Chromium system libraries are missing. `sudo npx playwright install-deps chromium`, or without root: `apt-get download libxdamage1 && dpkg -x libxdamage1_*.deb ~/libs && export LD_LIBRARY_PATH=~/libs/usr/lib/$(uname -m)-linux-gnu`. Check with `ldd <chrome> | grep "not found"`. |
| `npm install -g` fails with EACCES | `npm install -g --prefix ~/.npm-global @playwright/cli@latest` and add `~/.npm-global/bin` to PATH. |
| `run-code failed` from build.py | Another session holds the browser. `playwright-cli close-all`, then re-run. build.py uses its own session named `walkthrough`. |
| Port 8830 already in use | `python3 build.py --port 8840`. |
| Video assembly killed (out of memory) | build.py retries automatically by joining two clips at a time. If it still fails, use `--no-segments` or fewer steps. |
| Video has no sound | No voice backend was available (`tts=none` in the last line of output). Run `scripts/doctor.sh` and install Piper, use macOS `say`, or set an API key. |
| Captions drift from the voice | Install `faster-whisper` for word timings, delete `audio/*.words.json`, re-run. |
| A step re-uses old narration | Narration is cached in `audio/<id>.wav`. Delete that file after editing the step's `narration`. |
| Piper voice download fails | Pass a local model: `--voice /path/to/voice.onnx` (the `.onnx.json` must sit next to it). |
| PDF has an almost empty last page | Usually a long final table; shorten `risks` / `checklist` or check the page in the HTML first. |
| Before and after screenshots look identical | The base checkout or hot reload did not take effect. Check `git status`, wait for the reload, capture again. |
| Diagram slide is blank | The TLDraw page was not ready. Re-run `tl-slide.js` (it waits up to 20 s for `window.__ready`) and check `playwright-cli console`. |
