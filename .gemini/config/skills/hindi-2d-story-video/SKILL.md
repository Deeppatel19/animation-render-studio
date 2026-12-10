---
name: hindi-2d-story-video
description: >-
  End-to-end workflow and 100% code-based Python (PyCairo + Pillow + Edge-TTS +
  FFmpeg) pipeline to create, render, and package 2D Hindi village street-food &
  moral story (Kahani) YouTube channels and videos (inspired by Gomu Toons and
  Hindi Kahaniya). Use when creating 2D Hindi cartoon stories, village food-cart
  episodes, multi-character Hindi voiceovers with lip-sync, YouTube thumbnails,
  or channel packaging.
---

# Hindi 2D Cartoon Story (Kahani) & YouTube Channel Skill

## Overview
Produce full 2D cartoon Hindi village & street-food moral stories (*Gaon Ki Kahaniyan* / *Gareeb Street-Food Kahani*) and everything required to launch and grow the YouTube channel: 6-beat story structure, bilingual SEO packaging, high-CTR Devanagari thumbnails, multi-character Hindi voiceovers with 5-viseme lip-sync, 3-layer parallax PyCairo 2D rendering, and FFmpeg assembly.

Reference styles learned from:
- **Gomu Toons** (`@Gomutoons`): *Gaon Mein Chowmein Roll Wala* (`4hFAuBcfUvY`)
- **Hindi Kahaniya** (`@HindiKahaniyan`): *Gaon me Momos* (`5it14JWYqH4`)

## Directory Layout
- [channel-blueprint.md](./references/channel-blueprint.md) — Niche positioning, 6-beat 8–15 min retention script formula, character voice casting, title/description/tag SEO, Shorts funnel, and watermark branding.
- [2d-art-and-animation.md](./references/2d-art-and-animation.md) — 2D vector art direction, 3-layer parallax sets (`food_cart_thela`, `village_chowk`, `police_station`, `home_interior`), 5-viseme lip-sync, sine-wave walk cycles, camera pan/zoom grammar, and Thumbnail Styles A & B.
- [build_audio.py](./scripts/build_audio.py) — Multi-character Hindi Edge-TTS dialogue generator, 24 FPS RMS lip-sync viseme extractor, SRT subtitles, and auto-ducking SFX/BGM mixer.
- [render_2d_story.py](./scripts/render_2d_story.py) — High-speed `pycairo` + Pillow 2D cartoon renderer with 3-layer parallax backgrounds, outlined vector characters, blinking eyes, 5-viseme mouths, gestures, steam/flames, and 2D camera zoom/pan cuts.
- [generate_thumbnail.py](./scripts/generate_thumbnail.py) — Pillow `1280x720` high-CTR Hindi thumbnail generator (`yellow_outline` and `white_banner` styles).
- [assemble_video.py](./scripts/assemble_video.py) — FFmpeg H.264/AAC assembler with burned-in Devanagari subtitles (`NotoSansDevanagari`) and corner channel logo/watermark.
- [sample_chowmein_story.json](./examples/sample_chowmein_story.json) — Ready-to-run 2D Hindi street-food story JSON configuration.

## End-to-End Production Workflow

### 1. Plan Story & Channel Packaging
1. Read [channel-blueprint.md](./references/channel-blueprint.md) and draft a `story.json` following [sample_chowmein_story.json](./examples/sample_chowmein_story.json) using the 6-beat moral story structure.
2. Prepare the bilingual Devanagari + Hinglish YouTube Title, Description, Hashtags, and Tags.

### 2. Generate Hindi Dialogue, Lip-Sync Timeline & Mixed Audio
```bash
python3 scripts/build_audio.py \
  --story examples/sample_chowmein_story.json \
  --out-dir output/episode_01/audio
```
Outputs `timeline.json` (shot frame ranges + 24 FPS per-line visemes `0..4`), `subtitles.srt`, and `master_audio.wav`. Use `--offline-synth` for offline pipeline testing.

### 3. Render 2D Cartoon Frames (PyCairo + Pillow)
```bash
python3 scripts/render_2d_story.py \
  --story examples/sample_chowmein_story.json \
  --timeline output/episode_01/audio/timeline.json \
  --out-dir output/episode_01/frames \
  --width 1280 --height 720
```
Also renders `hero_frame.png` for thumbnail generation.

### 4. Generate High-CTR Devanagari Thumbnail (`1280x720`)
```bash
python3 scripts/generate_thumbnail.py \
  --image output/episode_01/frames/hero_frame.png \
  --title "गरीब चाऊमीन रोल वाला" \
  --style white_banner \
  --out output/episode_01/thumbnail.jpg
```
Supports `--style white_banner` (Gomu Toons white top banner with black + `#E10600` red contrast text) and `--style yellow_outline` (Hindi Kahaniya bold `#FFE600` Devanagari with thick black stroke).

### 5. Assemble Final YouTube Video (`MP4`)
```bash
python3 scripts/assemble_video.py \
  --frames-dir output/episode_01/frames \
  --audio output/episode_01/audio/master_audio.wav \
  --timeline output/episode_01/audio/timeline.json \
  --brand-name "Gomu Toons" \
  --burn-subtitles \
  --out output/episode_01/final_video.mp4
```

## Verification Checklist
- Verify `timeline.json` and `subtitles.srt` align with `master_audio.wav` duration.
- Inspect `hero_frame.png` and sample rendered `frame_*.png` files to confirm crisp 2D character outlines, 3-layer parallax sets, Devanagari signboards, and animated mouths/blinks.
- Verify `thumbnail.jpg` is `1280x720` with legible Devanagari matras and high contrast.
- Verify `final_video.mp4` via `ffprobe` and frame extraction for synced audio, corner watermark, and Devanagari subtitles.
