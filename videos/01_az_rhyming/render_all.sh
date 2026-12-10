#!/usr/bin/env bash
set -euo pipefail

export PYTHONUNBUFFERED=1

# Ensure crisp 1024x1024 2D cartoon A-Z Magic Board cards are generated
if [ ! -f "assets/cards/card_A.png" ]; then
  python3 -u generate_cards.py
fi

# Generate multi-character Edge-TTS audio + 125 BPM BGM + timeline if not present
if [ ! -f "output/audio/timeline.json" ]; then
  python3 -u generate_audio.py
fi

# Render all 28 scenes as 2-3s loops (48 frames A-Z, 72 frames intro/finale) via CYCLES CUDA GPU
for s in intro A B C D E F G H I J K L M N O P Q R S T U V W X Y Z finale; do
  echo "=== Rendering scene: $s ==="
  stdbuf -oL -eL blender -b -P render_blender.py -- \
    --scene "$s" \
    --engine cycles \
    --samples 16 \
    --width 1920 \
    --height 1080 \
    --fps 24 \
    --chunk-frames 0 \
    --skip-existing
done

# Loop each 2-3s chunk to exact scene audio length, burn captions + letter badge, concat, verify output_az_1080p.mp4
python3 -u assemble_video.py --out output_az_1080p.mp4
