---
name: code-3d-cartoon-video
description: Generate 100% code-based 3D cartoon kids songs and Pip-and-Pop style 2-minute toothbrushing videos using headless Blender and FFmpeg.
---

# Code-Based 3D Cartoon Video Skill

## Overview
Generate 100 percent code-based 3D cartoon kids songs and Pip-and-Pop style 2-minute toothbrushing videos using headless Blender (`blender -b -P`) and FFmpeg.

## Pipeline & Requirements
1. **3D Scene & Character Rigs (Headless Blender)**:
   - Run Blender headlessly: `blender -b -P render_scene.py`.
   - Build procedural 3D sphere/capsule animal rigs with subsurface scattering (SSS) materials.
   - Animate characters with sine-wave hop, kick, and brush choreography.
2. **Voices & Audio**:
   - Use Edge-TTS multi-character voices: `en-US-AnaNeural` and `en-US-AriaNeural`.
   - Synthesize a 125 BPM procedural nursery-rhyme backing beat (e.g., via `numpy`/`scipy`/`pydub`).
3. **Overlays & Video Assembly (FFmpeg)**:
   - Add a top-right `02:00` countdown timer badge.
   - Add bottom bouncing yellow lyrics (`#FFE600`).
   - Composite rendered frames, overlays, voiceover, and 125 BPM backing beat using FFmpeg.
