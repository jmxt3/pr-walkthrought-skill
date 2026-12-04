# The walkthrough video

`python3 build.py` renders `walkthrough.mp4` (1280x720, 30 fps, H.264 + AAC) and `walkthrough.srt` from the manifest. The look follows tldraw's own PR walkthrough videos: white slides, an intro card with one highlighted word, a title card per step, GitHub-light diff slides with optional 60/40 companion rails and phrase-synced spotlight beats, before/after screenshots side by side, a summary list, an outro card, a footer with the brand and "PR #123 · Step 2 of 4", a small progress ring, and yellow-on-black captions.

## Options

```text
python3 build.py [walkthrough.json] [--tts auto|piper|say|openai|gemini|none] [--voice NAME] [--speed 1.0]
                 [--no-video] [--no-pdf] [--hd] [--no-segments] [--port 8830]
```

| Option | Effect |
|---|---|
| `--no-video` | Report, PDF and SCRIPT.md only (seconds instead of a minute or two) |
| `--no-pdf` | Skip the PDF |
| `--hd` | Keep 1920x1080 instead of downscaling to 1280x720 |
| `--no-segments` | Drop the step title cards between steps |
| `--speed` | Narration speed (1.05 is a good default for Piper) |
| `--port` | Local port used to serve slides to the browser |

## Voices

`--tts auto` picks the first available: `OPENAI_API_KEY` → `GEMINI_API_KEY` → macOS `say` → Piper (if installed) → none.

| Backend | Setup | Voice examples |
|---|---|---|
| `piper` | `python3 -m pip install piper-tts`; the voice downloads on first use (~60 MB) into `~/.local/share/piper-voices` | `en_US-hfc_male-medium` (default), `en_US-ryan-high`, `en_US-lessac-medium`, or a path to an `.onnx` file |
| `say` | macOS built-in. Premium voices: System Settings > Accessibility > Spoken Content > System voice > Manage voices | `Samantha` (default), `Ava (Premium)`, `Zoe (Premium)`; list with `say -v '?'` |
| `openai` | `OPENAI_API_KEY`; uses `gpt-4o-mini-tts` with `narration_style` as instructions | `onyx` (default), `alloy`, `echo`, `nova`, `shimmer` |
| `gemini` | `GEMINI_API_KEY`; model overridable with `gemini_model` in the manifest | `Iapetus` (default), others from Google's TTS voice list |
| `none` | Nothing to install | Silent video; slides use each step's `seconds` |

Ask the user before using a paid API, and never invent or print keys. Narration is cached per step in `audio/<id>.wav`; delete a file to re-record that step after editing its narration.

## Captions

- Word timings come from `faster-whisper` (`python3 -m pip install faster-whisper`; the `base.en` model downloads once, ~145 MB). Without it, captions are timed proportionally to word length.
- The caption text is always the script's own words, so names and numbers are spelled as you wrote them; only the timing comes from recognition.
- Chunks hold at most 7 words and break on pauses over 0.45 s and at punctuation.
- `walkthrough.srt` holds the same captions for players and upload sites.

## How it is built

1. Report, `SCRIPT.md` and the PDF (Playwright `page.pdf`, A4, page numbers).
2. Per step: TTS → silence trim → word timings → caption chunks.
3. All slides go into one HTML page (`build/slides.html`) with a `window.show(state)` function.
4. Each slide becomes a list of states (caption changes, phrase-anchored beat spotlights and 14-frame focus pans), rendered to 1920x1080 PNGs through `playwright-cli run-code`. For `diff`/`code` steps with `beats`, unfocused lines dim to 26% opacity, active lines get a blue left bar, all-added hunks switch to a clean green gutter bar, and the right-rail stepper highlights the active beat.
5. States are expanded into exact 30 fps frame sequences (hard links, no duplicate files) and encoded per slide with its audio (0.6 s lead-in, 0.8 s tail).
6. Slides are joined with 0.4 s video and audio crossfades, loudness-normalized (-16 LUFS) and scaled to 720p.
7. `build/contact-sheet.png` shows 16 evenly spaced frames for a quick visual check.

`build/` holds intermediates and is safe to delete. A typical 90-second video takes about a minute to render.

## Tuning

| Want | Change |
|---|---|
| Shorter video | Fewer steps, shorter narration, `--no-segments` |
| Smaller file | Lower bitrate: edit `-crf 23` in `ENC` in build.py (higher = smaller) |
| Different brand colour | Edit `SLIDE_CSS` in build.py (`#3b82f6` accents, `#ffd800` captions) |
| Longer diff on one slide | Add `focus` points instead of shrinking the font |

## Verify

```bash
ffprobe -v error -show_entries format=duration -of csv=p=0 walkthrough.mp4
ffmpeg -y -ss 15 -i walkthrough.mp4 -frames:v 1 check.png                 # look at it
ffmpeg -i walkthrough.mp4 -af volumedetect -vn -f null - 2>&1 | grep mean_volume
```

The duration should be close to the sum of the slides minus 0.4 s per transition, captions should match what you hear, and the first and last frames should be the intro and outro.
