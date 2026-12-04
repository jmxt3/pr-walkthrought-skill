# PR Demo Walkthrough

Turn any pull request or finished branch into a polished, presentation-ready demo in minutes. No manual slide decks, no screen-recording retakes, and no surprises when you present.

Your AI coding assistant captures real proof of what changed, highlights what matters on screen, and builds three outputs from one manifest:

- **A narrated walkthrough video** (`walkthrough.mp4` + `walkthrough.srt`) with title cards, visual code explanations, before-and-after UI comparisons, and synced captions.
- **A shareable report** (`report.md`, `report.html`, `report.pdf`) ready to attach to a PR or share with stakeholders.
- **A presenter script** (`SCRIPT.md`) telling you exactly what to show and say at each step.

![Frames from the example walkthrough video](docs/video-preview.png)

![The first two pages of the example PDF report](docs/report-preview.png)

See a full rendered example in [`examples/validate-orders/`](examples/validate-orders): [video](examples/validate-orders/walkthrough.mp4), [PDF report](examples/validate-orders/report.pdf), [HTML report](examples/validate-orders/report.html), and [presenter script](examples/validate-orders/SCRIPT.md).

## Install in one command

Install the skill on any machine with Node.js using `npx`:

```bash
# Install into the current project
npx skills add jmxt3/pr-walkthrought-skill --skill pr-demo-walkthrough

# Or install globally so it works in every project
npx skills add jmxt3/pr-walkthrought-skill --skill pr-demo-walkthrough --global
```

Want to preview what is inside the repository first?

```bash
npx skills add jmxt3/pr-walkthrought-skill --list
```

It works across Claude Code, Google Antigravity, OpenAI Codex, Cursor, Gemini CLI, GitHub Copilot, and any assistant supporting the open [Agent Skills](https://agentskills.io) format. Restart your assistant or reload skills after installing.

<details>
<summary>Other install options (Claude Desktop, Antigravity plugin, or install script)</summary>

- **Claude desktop, claude.ai, and Cowork:** Open **Settings > Capabilities > Skills > Upload** and select `dist/pr-demo-walkthrough.zip` (or open `dist/pr-demo-walkthrough.skill` in Claude desktop and click **Save skill**).
- **Google Antigravity plugin:** Run `agy plugin install https://github.com/jmxt3/pr-walkthrought-skill` (see [docs/antigravity.md](docs/antigravity.md) for details).
- **Installer script (without `npx`):**
  ```bash
  curl -fsSL https://raw.githubusercontent.com/jmxt3/pr-walkthrought-skill/main/install.sh | bash
  ```
  Pass `--tool claude,codex,antigravity,gemini,cursor,copilot` to target specific tools, or `--project <repo>` to install into a shared repository.

</details>

## What it builds for you

### Narrated walkthrough videos (`walkthrough.mp4` + `walkthrough.srt`)

- **Studio-style slide flow:** Intro card, step title cards, smooth crossfades, progress ring, and a recap outro.
- **Automatic voiceover:** Picks the best voice available on your machine (`OPENAI_API_KEY`, `GEMINI_API_KEY`, macOS `say`, or offline Piper), or builds a silent captioned video with `--tts none`.
- **Word-timed captions:** Yellow-on-black subtitles timed with `faster-whisper` (with proportional fallback when offline), plus a matching `.srt` file.

### Visual code and diff explanations

Raw code walls are hard to follow in a demo. Code and diff steps automatically upgrade into an easy-to-scan **60/40 split layout**:

- **Spotlight beats synced to speech:** As each sentence plays, the active code lines light up while surrounding lines fade into the background.
- **Clean views for new files:** Newly added code uses a crisp green left-gutter bar instead of painting the whole screen bright green.
- **Right-rail comprehension cards:** Pair any snippet with an everyday **Analogy**, a numbered **Walkthrough** stepper, a concrete **In / Out Example**, a short **Flow Sketch**, a **Visual Diagram**, and a **Why this matters** callout.

### Real evidence capture (no fake mockups)

- **Before-and-after UI screenshots:** Playwright opens your real app and draws numbered red boxes and arrows directly on buttons, forms, and status banners.
- **Terminal and API proof:** Turns raw CLI runs and `curl` responses into clean terminal cards with key output lines outlined in red.
- **Architecture diagrams:** Generates clean flow diagrams with headless TLDraw to show how requests move before and after your change.

### Stakeholder reports and presenter prep (`report.md`, `report.html`, `report.pdf`, `SCRIPT.md`)

- **Step-by-step proof cards:** Each step includes **How to test**, **Prove**, and **Interesting facts**, plus matching visual code callouts.
- **Executive summary:** Goal, before/after cards, area-by-area change table, line counts, **Merge danger** (one-way vs. two-way door and blast radius), risks, and a pre-demo checklist.
- **Built-in quality checks:** Validates every manifest path before building, renders self-contained HTML and A4 PDFs, and saves a 4x4 contact sheet (`build/contact-sheet.png`) so you can spot-check the entire video at a glance. Self-contained with zero external skill dependencies.

## Use it in three steps

1. **Finish your feature or fix** on a branch.
2. **Ask your assistant** in plain English:
   > Make a demo walkthrough of my current branch.  
   > Prepare me to present PR #123: what to test, what proves it, what to say.  
   > Make a narrated video walkthrough of this PR.
3. **Share or present** the files generated inside `walkthrough/<branch>/`:
   - `report.pdf`, `report.html`, `report.md`
   - `walkthrough.mp4`, `walkthrough.srt`
   - `SCRIPT.md`

## Local prerequisites

Most teams already have Node and Python installed. Check everything on your machine anytime with `bash <skill-folder>/scripts/doctor.sh`.

| Tool | Needed for | Install |
|---|---|---|
| **Node 18+** | `npx` install and Playwright | [nodejs.org](https://nodejs.org) / `brew install node` |
| **Python 3.9+ & Pillow** | Report and video builder | `python3 -m pip install pillow` |
| **ffmpeg** | Audio trimming and MP4 assembly | `brew install ffmpeg` / `sudo apt install ffmpeg` |
| **Playwright CLI** | Screenshots, diagrams, and PDF export | `npm install -g @playwright/cli@latest` |
| **Optional voice & captions** | Offline speech and word timings | `python3 -m pip install piper-tts faster-whisper`, macOS `say`, or `OPENAI_API_KEY` / `GEMINI_API_KEY` |

<details>
<summary>Advanced CLI usage and maintainers</summary>

### Drive the scripts directly

```bash
SKILL=~/.agents/skills/pr-demo-walkthrough
bash "$SKILL/scripts/new-walkthrough.sh" walkthrough/my-branch
# capture evidence into shots/ and fill in walkthrough.json (see references/manifest.md)
cd walkthrough/my-branch
python3 build.py                # add --no-video for report, HTML, PDF, and SCRIPT.md only
python3 code_beats.py           # inspect resolved spotlight beat timings
```

Details live inside [`skills/pr-demo-walkthrough/SKILL.md`](skills/pr-demo-walkthrough/SKILL.md) and [`skills/pr-demo-walkthrough/references/`](skills/pr-demo-walkthrough/references).

### Repository layout

```text
skills/pr-demo-walkthrough/      Self-contained skill loaded by every assistant
  SKILL.md                       Agent instructions (Agent Skills spec)
  scripts/                       build.py, code_beats.py, annotate.js, snap.py, tl-slide.js, doctor.sh, new-walkthrough.sh, tldraw-setup.sh
  references/                    manifest, capture, diagrams, video, extras, troubleshooting
  assets/                        walkthrough.template.json, icon
.claude-plugin/                  Claude Code plugin and marketplace manifests
.antigravity-plugin/             Antigravity plugin manifest
install.sh                       Cross-tool installer script
tools/                           validate.py, package.sh, set-owner.sh
dist/                            pr-demo-walkthrough.zip / .skill archives
examples/validate-orders/        Complete rendered example
```

### Sharing and maintaining

1. After any edit, validate and rebuild `dist/`: `python3 tools/validate.py` and `bash tools/package.sh`.
2. Keep `version` identical across `SKILL.md`, `.claude-plugin/plugin.json`, and `.antigravity-plugin/plugin.json`, and add a `CHANGELOG.md` entry.

</details>

## Credits

- The video style and several techniques (narration-first scripts, segment cards, GitHub-light diff slides with focus pans, yellow-on-black word-timed captions, silence trimming) are inspired by the `pr-walkthrough` skill in the [tldraw repository](https://github.com/tldraw/tldraw/tree/main/skills/pr-walkthrough). This project is an independent implementation; tldraw's code is under its own licence.
- Browser automation by [Playwright](https://playwright.dev). Diagrams by the [tldraw SDK](https://tldraw.dev), which shows a "Get a license for production" watermark when used without a licence key; check tldraw's licence before publishing diagrams outside your team.
- Offline voices by [Piper](https://github.com/OHF-Voice/piper1-gpl); captions timed with [faster-whisper](https://github.com/SYSTRAN/faster-whisper).
- Visual code slide patterns (smallest visual shape, clean code blocks for all-added hunks, split companion cards, and phrase-anchored beats) are inspired by [show-me](https://github.com/humanlayer/skills/tree/main/plugins/show-me), [mattpocock/skills](https://github.com/mattpocock/skills), and [obra/superpowers](https://github.com/obra/superpowers).

## License

[MIT](LICENSE)
