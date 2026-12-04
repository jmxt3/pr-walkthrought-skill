#!/usr/bin/env bash
# doctor.sh - check what pr-demo-walkthrough needs and say how to install what is missing.
# Usage: bash scripts/doctor.sh        (exit code 0 = required tools present, 1 = something required is missing)
set -u
ok=0; os="$(uname -s)"
green() { printf '\033[32m%s\033[0m' "$1"; }; red() { printf '\033[31m%s\033[0m' "$1"; }; yellow() { printf '\033[33m%s\033[0m' "$1"; }
hint() { if [ "$os" = "Darwin" ]; then echo "$1"; else echo "$2"; fi; }
check() { # name, required(1/0), test command, install hint
  if eval "$3" >/dev/null 2>&1; then printf '  %s  %s\n' "$(green ok)" "$1"
  elif [ "$2" = 1 ]; then printf '  %s  %s  -> %s\n' "$(red MISSING)" "$1" "$4"; ok=1
  else printf '  %s  %s  -> %s\n' "$(yellow optional)" "$1" "$4"; fi
}
echo "pr-demo-walkthrough doctor ($os)"
echo "Required"
check "python3 (3.9+)" 1 "python3 -c 'import sys; assert sys.version_info >= (3, 9)'" "$(hint 'brew install python' 'sudo apt install python3')"
check "Pillow" 1 "python3 -c 'import PIL'" "python3 -m pip install pillow"
check "ffmpeg + ffprobe" 1 "command -v ffmpeg && command -v ffprobe" "$(hint 'brew install ffmpeg' 'sudo apt install ffmpeg')"
check "node 18+" 1 "node -e 'process.exit(+process.versions.node.split(\".\")[0] >= 18 ? 0 : 1)'" "$(hint 'brew install node' 'https://nodejs.org or nvm install --lts')"
check "playwright-cli" 1 "command -v playwright-cli" "npm install -g @playwright/cli@latest && playwright-cli install --skills"
echo "Optional (voice, captions, extras)"
check "piper-tts (offline voice)" 0 "python3 -c 'import piper'" "python3 -m pip install piper-tts"
check "faster-whisper (word-timed captions)" 0 "python3 -c 'import faster_whisper'" "python3 -m pip install faster-whisper"
check "macOS say (built-in voice)" 0 "command -v say" "macOS only"
check "OPENAI_API_KEY or GEMINI_API_KEY (cloud voice)" 0 "[ -n \"\${OPENAI_API_KEY:-}\${GEMINI_API_KEY:-}\" ]" "export the key in your shell if you want a cloud voice"
check "git" 0 "command -v git" "$(hint 'xcode-select --install' 'sudo apt install git')"
check "gh 2.99+ (PR attachments)" 0 "command -v gh" "https://cli.github.com"
check "pdftoppm (PDF spot checks)" 0 "command -v pdftoppm" "$(hint 'brew install poppler' 'sudo apt install poppler-utils')"
if [ "$ok" = 0 ]; then echo "$(green 'Ready.') Next: bash scripts/new-walkthrough.sh walkthrough/<branch>"; else echo "$(red 'Install the missing tools above, then run doctor again.')"; fi
exit $ok
