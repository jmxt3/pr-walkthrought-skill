# PR Demo Walkthrough

An agent skill that turns a pull request into a demo you can present without surprises. It captures real evidence of what the PR does, marks where to look with red boxes and arrows, and produces:

- **A report** (`report.md`, `report.html`, `report.pdf`): one card per step with **How to test**, **Prove** and **Interesting facts**, plus a summary, a what-changed table, visual code callouts, merge danger, risks and a presenter checklist.
- **A narrated video** (`walkthrough.mp4` + `walkthrough.srt`): intro card, a title card per step, syntax-highlighted diffs with 60/40 companion rails (analogies, concrete examples, spotlight beats synced to spoken words), before/after screenshots, word-timed yellow-on-black captions, crossfades and an outro.
- **A script** (`SCRIPT.md`): what to say and do at each step.

It works with any assistant that supports the open [Agent Skills](https://agentskills.io) format: Claude (Code, desktop, claude.ai), OpenAI Codex, Google Antigravity, Gemini CLI, Cursor, GitHub Copilot and others.

![Frames from the example walkthrough video](docs/video-preview.png)

![The first two pages of the example PDF report](docs/report-preview.png)

See the full example in [`examples/validate-orders/`](examples/validate-orders): [video](examples/validate-orders/walkthrough.mp4), [PDF report](examples/validate-orders/report.pdf), [HTML report](examples/validate-orders/report.html), [script](examples/validate-orders/SCRIPT.md).

## Install

### Quick install (every assistant on this machine)

```bash
git clone https://github.com/OWNER/PR-walkthrough-skill.git
cd PR-walkthrough-skill
./install.sh                 # detects your assistants and installs for each
./install.sh --list          # shows where each assistant looks
```

Or without cloning:

```bash
curl -fsSL https://raw.githubusercontent.com/OWNER/PR-walkthrough-skill/main/install.sh | bash
```

Options: `--tool claude,codex,antigravity,gemini,cursor,copilot` (or `all`), `--project <repo>` to install into a repository for your team, `--link` to symlink a clone (handy while editing), `--agy` to install into Antigravity as a plugin through the `agy` CLI, `--uninstall`, `--dry-run`.

### Per assistant

| Assistant | Install | Where it lands | Run it |
|---|---|---|---|
| **Claude Code** | `./install.sh --tool claude`, or as a plugin: `/plugin marketplace add OWNER/PR-walkthrough-skill` then `/plugin install pr-demo-walkthrough@pr-walkthrough-skill` | `~/.claude/skills/` (project: `.claude/skills/`) | `/pr-demo-walkthrough`, or just ask |
| **Claude desktop, claude.ai, Cowork** | Settings > Capabilities > Skills > Upload, and pick `dist/pr-demo-walkthrough.zip`. In Claude desktop you can also open `dist/pr-demo-walkthrough.skill` and click **Save skill** | Your claude.ai account (synced to Claude Code sessions signed in with it) | Ask for a demo walkthrough |
| **OpenAI Codex** (CLI, IDE, ChatGPT desktop) | `./install.sh --tool codex` | `~/.agents/skills/` (project: `.agents/skills/`) | `$pr-demo-walkthrough`, `/skills`, or just ask |
| **Google Antigravity** (App, IDE, CLI) | As a plugin: `agy plugin install https://github.com/OWNER/PR-walkthrough-skill` (or `./install.sh --agy`). As a plain folder: `./install.sh --tool antigravity`. Full guide: [docs/antigravity.md](docs/antigravity.md) | Plugin: `~/.gemini/config/plugins/`. Folder: `~/.gemini/config/skills/` (project: `.agents/skills/`) | `/pr-demo-walkthrough`, or just ask |
| **Gemini CLI** | `./install.sh --tool gemini`, or `gemini skills install https://github.com/OWNER/PR-walkthrough-skill.git --path skills/pr-demo-walkthrough` | `~/.agents/skills/` (project: `.agents/skills/`) | Ask; approve the activation prompt |
| **Cursor** | `./install.sh --tool cursor` | `~/.agents/skills/` (project: `.agents/skills/`) | `/pr-demo-walkthrough`, or just ask |
| **GitHub Copilot** (VS Code, CLI) | `./install.sh --tool copilot` | `~/.copilot/skills/` (project: `.github/skills/`) | `/pr-demo-walkthrough`, or just ask |
| **Anything else that reads Agent Skills** | Copy `skills/pr-demo-walkthrough/` into that tool's skills folder | | |

Pick one install method per assistant. If you install both the plugin and a copied folder, the skill shows up twice.

Restart the assistant (or reload its skills) after installing.

### Dependencies

The skill runs a few local tools. Check them with:

```bash
bash ~/.agents/skills/pr-demo-walkthrough/scripts/doctor.sh      # or wherever it was installed
```

| Needed | Install |
|---|---|
| Python 3.9+ and Pillow | `python3 -m pip install pillow` |
| ffmpeg | `brew install ffmpeg` / `sudo apt install ffmpeg` |
| Node 18+ | `brew install node` / nodejs.org |
| Playwright CLI | `npm install -g @playwright/cli@latest` |
| Optional: offline voice | `python3 -m pip install piper-tts` |
| Optional: word-timed captions | `python3 -m pip install faster-whisper` |
| Optional: other voices | macOS `say` (built in), or `OPENAI_API_KEY` / `GEMINI_API_KEY` |

## Use

Finish your work, then ask your assistant something like:

> Make a demo walkthrough of my current branch.
> Prepare me to present PR #123: what to test, what proves it, what to say.
> Make a narrated video walkthrough of this PR.

The assistant reads the diff, the PR and the tests, asks up to three questions (outputs, audience and length, how to run the app), writes a brief, captures screenshots and terminal output, and builds everything into `walkthrough/<branch>/`:

```
walkthrough/<branch>/
  walkthrough.json   the manifest everything is rendered from
  shots/             screenshots, terminal captures, diagrams
  report.md  report.html  report.pdf  SCRIPT.md  walkthrough.mp4  walkthrough.srt
```

You can also drive the scripts yourself:

```bash
SKILL=~/.agents/skills/pr-demo-walkthrough
bash $SKILL/scripts/new-walkthrough.sh walkthrough/my-branch   # scaffold
# capture into shots/, fill in walkthrough.json (see references/manifest.md)
cd walkthrough/my-branch && python3 build.py                   # --no-video for the report only
```

## How it works

- **Capture**: [Playwright CLI](https://github.com/microsoft/playwright-cli) drives a real browser for screenshots; `annotate.js` draws red boxes, arrows and numbered labels from each element's real bounding box; `snap.py` turns terminal output into a markable image; a headless [TLDraw](https://tldraw.dev) page renders architecture diagrams.
- **Report**: a self-contained HTML file (images embedded) printed to an A4 PDF with Playwright, plus Markdown.
- **Video**: slides are HTML pages rendered at 1080p by Playwright, narrated by the first voice available (OpenAI, Gemini, macOS `say` or offline Piper), captioned with word timings from faster-whisper, joined with crossfades by ffmpeg and downscaled to 720p.

Details for agents and humans live next to the skill: [`SKILL.md`](skills/pr-demo-walkthrough/SKILL.md) and [`references/`](skills/pr-demo-walkthrough/references).

## Repository layout

```
skills/pr-demo-walkthrough/      the skill (this is the folder every assistant loads)
  SKILL.md                       instructions (Agent Skills format)
  scripts/                       build.py, annotate.js, snap.py, tl-slide.js, doctor.sh, new-walkthrough.sh, tldraw-setup.sh
  references/                    manifest, capture, diagrams, video, extras, troubleshooting
  assets/                        manifest template, icon
  agents/openai.yaml             display name and icon for Codex / ChatGPT
.claude-plugin/                  Claude Code plugin + marketplace manifests
.antigravity-plugin/             Antigravity plugin manifest
install.sh                       installer for every assistant
tools/                           validate.py, package.sh, set-owner.sh
dist/                            pr-demo-walkthrough.zip / .skill (built by tools/package.sh)
examples/validate-orders/        a complete rendered example
```

## Sharing and maintaining

1. Create the GitHub repository, then replace the `OWNER` placeholder once: `bash tools/set-owner.sh <your-github-user>`.
2. After any change: `python3 tools/validate.py` and `bash tools/package.sh` (rebuilds `dist/`).
3. Bump `version` in `SKILL.md`, `.claude-plugin/plugin.json` and `.antigravity-plugin/plugin.json` together (the validator checks they agree), and add a line to `CHANGELOG.md`.

## Credits

- The video style and several techniques (narration-first scripts, segment cards, GitHub-light diff slides with focus pans, yellow-on-black word-timed captions, silence trimming) are inspired by the `pr-walkthrough` skill in the [tldraw repository](https://github.com/tldraw/tldraw/tree/main/skills/pr-walkthrough). This project is an independent implementation; tldraw's code is under its own licence.
- Browser automation by [Playwright](https://playwright.dev). Diagrams by the [tldraw SDK](https://tldraw.dev), which shows a "Get a license for production" watermark when used without a licence key; check tldraw's licence before publishing diagrams outside your team.
- Offline voices by [Piper](https://github.com/OHF-Voice/piper1-gpl); captions timed with [faster-whisper](https://github.com/SYSTRAN/faster-whisper).
- Visual code slide patterns (smallest visual shape, clean code blocks for all-added hunks, split companion cards, and phrase-anchored beats) are inspired by [show-me](https://github.com/humanlayer/skills/tree/main/plugins/show-me), [mattpocock/skills](https://github.com/mattpocock/skills), and [obra/superpowers](https://github.com/obra/superpowers).

## License

[MIT](LICENSE)
