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

PIP_BREAK_SYSTEM_PACKAGES=1 python3 -m pip install --no-cache-dir \
  edge-tts \
  moviepy \
  pillow \
  pycairo \
  numpy \
  scipy \
  pydub \
  opencv-python-headless \
  google-genai

WORK_DIR="$(mktemp -d)"
trap 'rm -rf "$WORK_DIR"' EXIT

REPO="AFSlayer/antigravity-server"
curl -fsSL "https://github.com/${REPO}/releases/latest/download/agy-server_linux_amd64.tar.gz" -o "$WORK_DIR/agy-server.tar.gz"
tar -xzf "$WORK_DIR/agy-server.tar.gz" -C "$WORK_DIR"
sudo install -d /usr/local/bin
sudo install -m 0755 "$WORK_DIR/agy-server" /usr/local/bin/agy-server

sudo install -d -o "$(id -un)" -g "$(id -gn)" /opt/agy-server
/usr/local/bin/agy-server config \
  --port 8765 \
  --language-server /opt/agy-server/language_server \
  --workspace-root "$PWD"
/usr/local/bin/agy-server update --yes

printf '%s\n' "AnimStudio2026!" | /usr/local/bin/agy-server passwd --stdin >/dev/null

pkill -f 'agy-server serve' >/dev/null 2>&1 || true
nohup /usr/local/bin/agy-server serve \
  --port 8765 \
  --workspace-root "$PWD" \
  --trusted-proxies "0.0.0.0/0" \
  --public-url "https://${CODESPACE_NAME}-8765.app.github.dev" \
  </dev/null >/tmp/agy-server.log 2>&1 &
disown || true
