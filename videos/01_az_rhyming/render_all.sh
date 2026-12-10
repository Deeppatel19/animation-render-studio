#!/usr/bin/env bash
set -euo pipefail

# Ensure crisp 1024x1024 2D cartoon A-Z Magic Board cards are generated
if [ ! -f "assets/cards/card_A.png" ]; then
  python3 generate_cards.py
fi

# Generate multi-character Edge-TTS audio + 125 BPM BGM + timeline if not present
if [ ! -f "output/audio/timeline.json" ]; then
  python3 generate_audio.py
fi

# Render all 28 scenes natively at 1920x1080 @ 24fps, BLENDER_EEVEE (taa_render_samples=16)
for s in intro A B C D E F G H I J K L M N O P Q R S T U V W X Y Z finale; do
  echo "=== Rendering scene: $s ==="
  blender -b -P render_blender.py -- \
    --scene "$s" \
    --engine eevee \
    --samples 16 \
    --width 1920 \
    --height 1080 \
    --fps 24 \
    --chunk-frames 0 \
    --skip-existing
done

# Burn two-tier rainbow karaoke captions + letter badge, concat, and verify output_az_1080p.mp4
python3 assemble_video.py --out output_az_1080p.mp4
