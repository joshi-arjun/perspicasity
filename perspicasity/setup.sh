#!/usr/bin/env bash
# Everything a fresh Ubuntu machine (cloud session or GitHub runner) needs. Safe to re-run.
set -euo pipefail
cd "$(dirname "$0")"
SUDO=$([ "$(id -u)" = 0 ] && echo "" || echo sudo)
if ! command -v fluidsynth >/dev/null || [ ! -e /usr/share/sounds/sf2/FluidR3_GM.sf2 ] || ! ldconfig -p | grep -q libEGL.so.1; then
  $SUDO apt-get update -qq && $SUDO apt-get install -y -qq ffmpeg fluidsynth fluid-soundfont-gm libegl1 libgl1 libgles2 >/dev/null
fi
[ -d .venv ] || python3 -m venv .venv
.venv/bin/pip install -q -r requirements.txt
.venv/bin/python -c "from engine import audio; audio.kokoro(); print('ready')" 2>&1 | tail -1
