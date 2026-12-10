#!/usr/bin/env bash
set -euo pipefail

# Generate multi-character Edge-TTS audio + 120 BPM BGM + timeline if not present
if [ ! -f "output/audio/timeline.json" ]; then
  python3 generate_audio.py
fi

# Render all 28 scenes as fast 854x480 @ 12fps MP4 chunks (24 frames looped to match scene audio)
for s in intro A B C D E F G H I J K L M N O P Q R S T U V W X Y Z finale; do
  echo "=== Rendering scene: $s ==="
  blender -b -P render_blender.py -- --scene "$s" --engine eevee --samples 1 --width 854 --height 480 --fps 12 --chunk-frames 24 --skip-existing
done

# Upscale 1920x1080 @ 24fps, burn two-tier rainbow bubble captions + letter badge, concat, and verify output_az.mp4
python3 assemble_video.py --out output_az.mp4
