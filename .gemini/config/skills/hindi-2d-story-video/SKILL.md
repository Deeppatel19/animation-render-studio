---
name: hindi-2d-story-video
description: Generate 100% code-based 2D Hindi moral story (Kahani) videos using Python, Pillow/pycairo, Edge-TTS, and FFmpeg.
---

# Hindi 2D Moral Story (Kahani) Video Skill

## Overview
Generate 100 percent code-based 2D Hindi moral story (Kahani) videos using Python, Pillow/pycairo, Edge-TTS, and FFmpeg.

## Pipeline & Requirements
1. **Backgrounds & 2D Character Rigs (Pillow / pycairo)**:
   - Render 3-layer parallax village and forest backgrounds.
   - Build modular 2D character rigs with blinking eyes.
   - Implement 5 viseme lip-sync mouth shapes driven by 24 FPS audio amplitude envelopes.
   - Animate character movement with sine-wave walk cycles.
2. **Hindi Neural Voices (Edge-TTS)**:
   - Use Edge-TTS Hindi neural voices: `hi-IN-MadhurNeural` and `hi-IN-SwaraNeural`.
3. **Subtitles & Video Assembly (FFmpeg)**:
   - Render Hindi subtitles using `NotoSansDevanagari-Bold.ttf`.
   - Assemble frames, audio tracks, and subtitles into the final video using FFmpeg.
