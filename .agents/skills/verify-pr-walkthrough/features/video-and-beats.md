# Video and beats

Verifies that `build.py` renders `walkthrough.mp4`, `walkthrough.srt`, and `build/contact-sheet.png` with phrase-anchored spotlight beats and clean layout.

## Sub-features

- `slide-states`: Generates `build/slides.html` and discrete keyframe PNGs per caption and beat transition.
- `spotlight-gutter`: Dims inactive code lines to `0.26` opacity, highlights active beat lines, and uses a green left gutter on all-added hunks.
- `mux-and-srt`: Encodes per-slide clips, crossfades with `ffmpeg`, writes `walkthrough.srt`, and renders `build/contact-sheet.png`.

## How to get to it (user POV)

- Run `py <skill>/scripts/build.py [--tts none|auto]` inside a walkthrough directory.

## Driving it with CLI

Preconditions: `$WORK` copy of `examples/validate-orders`, `ffmpeg`, `ffprobe`, and `playwright-cli` on `PATH`.

- **Build deterministic video:** Run `Push-Location $WORK; py "$REPO\skills\pr-demo-walkthrough\scripts\build.py" --tts none --port 8892; Pop-Location` -> exit 0, produces `walkthrough.mp4` and `build/contact-sheet.png`.
- **Extract and inspect frame:** Run `ffmpeg -y -loglevel error -ss 12 -i "$WORK\walkthrough.mp4" -frames:v 1 "$PROOF\step02.png"` -> inspect `$PROOF\step02.png` with `read_file` to verify 60/40 split alignment and spotlight contrast.

## Gotchas

- CSS `transition:` rules must remain absent on `.dl`, `.cl`, and `.beat-item` in video slides because `page.screenshot()` captures synchronously after `window.show(s)`.
- Delete cached `audio/<id>.wav` files when re-testing changed `narration` text; otherwise `build.py` reuses existing WAVs.
