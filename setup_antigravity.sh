#!/usr/bin/env bash
set -euo pipefail

if [ -d ".gemini/config/skills" ]; then
  mkdir -p "$HOME/.gemini/config/skills"
  cp -r .gemini/config/skills/* "$HOME/.gemini/config/skills/"
fi

sudo apt-get update
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y \
  blender \
  ffmpeg \
  libcairo2-dev \
  pkg-config \
  python3-dev \
  fonts-noto-core \
  fonts-noto-unhinted \
  fonts-dejavu-core

python3 -m pip install --no-cache-dir \
  edge-tts \
  moviepy \
  pillow \
  pycairo \
  numpy \
  scipy \
  pydub \
  opencv-python-headless \
  google-genai

curl -fsSL https://raw.githubusercontent.com/AFSlayer/antigravity-server/main/scripts/install.sh | bash -s -- \
  --yes \
  --no-service \
  --port 8765 \
  --password "AnimStudio2026!" \
  --workspace-root "$PWD"

printf '%s\n' "AnimStudio2026!" | agy-server passwd --stdin >/dev/null

pkill -f 'agy-server serve' >/dev/null 2>&1 || true
nohup agy-server serve \
  --port 8765 \
  --workspace-root "$PWD" \
  --trusted-proxies "0.0.0.0/0" \
  --disable-patch websocket-transport-default \
  >/tmp/agy-server.log 2>&1 &
