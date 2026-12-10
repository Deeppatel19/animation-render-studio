---
name: code-3d-cartoon-video
description: >-
  Generate 100% code-based 3D cartoon kids songs and Pip-and-Pop style 2-minute
  toothbrushing videos using saved channel character assets (Mia, Leo/Boy, Pop,
  and Pip), headless Blender, Edge-TTS, and FFmpeg with two-tier preschool
  karaoke captions. Always activate and pull the saved channel cast assets from
  this skill whenever the user asks to make a 3D cartoon video.
---

# Code-Based 3D Cartoon Video Skill (Channel Cast: Mia, Leo, Pop & Pip)

## Saved Channel Character Assets
Whenever the user asks to make a **3D cartoon video**, **pull the cast from these saved channel assets** rather than inventing generic characters:

- **Cast Manifest**: [characters.json](./assets/characters.json)
- **Full 4x4 Turnaround Sheets** (`2048x2048`):
  - **Mia** (`4 years old`, twin pigtails, pink-and-white polka-dot dress, pink Mary Janes): [mia_sheet.png](./assets/character_sheets/mia_sheet.png)
  - **Leo / Boy** (wavy brown hair, green eyes, blue-white striped shirt, mustard-yellow overalls): [boy_sheet.png](./assets/character_sheets/boy_sheet.png)
  - **Pop** (caramel teddy bear cub, cream shirt, blue denim overalls): [pop_sheet.png](./assets/character_sheets/pop_sheet.png)
  - **Pip** (fluffy yellow chick, blue eyes, red-and-blue baseball cap): [pip_sheet.png](./assets/character_sheets/pip_sheet.png)
- **Pre-Sliced Transparent Pose Cutouts** (`64` PNGs across `16` poses each): `assets/poses/{mia,boy,pop,pip}/*.png` (re-generated anytime via [extract_poses.py](./scripts/extract_poses.py)).
- **Bundled Caption Fonts**: [Fredoka.ttf](./assets/fonts/Fredoka.ttf) (variable Weight `300..700`) and [Poppins-Bold.ttf](./assets/fonts/Poppins-Bold.ttf).

## Preferred Two-Tier Preschool Karaoke Caption Style (`1920x1080`)
Implemented in [assemble_kids_video.py](./scripts/assemble_kids_video.py) using Pillow + FFmpeg at the bottom center of the `1920x1080` frame:
- **Top Line (Hero Highlight Words)**:
  - Font: `Fredoka-Bold` (`Weight=700`) at `92px`, centered at `y = 870px`.
  - Multi-Color Word Cycling: Rotates each word across `#FFE135` (Sunshine Yellow), `#4ADE80` (Lime Green), `#38BDF8` (Sky Blue), `#FB7185` (Coral Pink), and `#FB923C` (Tangerine).
  - Outline & Shadow: Thick `10px` dark outline (`#1E1B18`) + soft `4px` Gaussian drop shadow.
  - Animation: Elastic pop-in scale (`0.85 -> 1.03 -> 1.12 -> 1.00` over `4` frames) on each new phrase downbeat.
- **Bottom Line (Full Lyric Line)**:
  - Font: `Fredoka-SemiBold` (`Weight=600`, fallback `Poppins-Bold`) at `44px`, centered directly underneath at `y = 975px`.
  - Color & Outline: Pure white fill (`#FFFFFF`) with thick `6px` solid black outline (`#000000`) and subtle dark shadow.

## Production Pipeline (`blender -b -P` + Edge-TTS + FFmpeg)

### 1. Build Kids Song Vocals & 125 BPM Backing Beat
```bash
python3 scripts/build_kids_audio.py \
  --story examples/sample_toothbrushing.json \
  --out-dir output/kids_01/audio
```
- Uses Edge-TTS (`en-US-AnaNeural`, `en-US-AriaNeural`) with per-character pitch/rate profiles from [characters.json](./assets/characters.json) (`--offline-synth` available for offline tests).
- Generates a **125 BPM** procedural nursery-rhyme xylophone/kick/clap backing track and `timeline.json`.

### 2. Render 3D Scene Pulling Channel Cast (`render_scene.py`)
```bash
blender -b -P scripts/render_scene.py -- \
  --timeline output/kids_01/audio/timeline.json \
  --out-dir output/kids_01/frames \
  --mode 3d_rigs \
  --width 1920 --height 1080 --samples 16
```
- **`--mode 3d_rigs`** (default): Builds procedural 3D SSS rigs matching **Mia**, **Leo**, **Pop**, and **Pip** with sine-wave hop, kick, and brush choreography.
- **`--mode sheet_planes`**: Pulls the exact transparent pose PNGs from `assets/poses/` onto lit 3D planes in the Blender bathroom stage.
- Auto-selects `BLENDER_EEVEE` when `libEGL` is present, or `CYCLES` CPU (safely disabling `use_denoising` if OpenImageDenoiser is unavailable).

### 3. Assemble `1920x1080` Video with `02:00` Timer & Two-Tier Karaoke Captions
```bash
python3 scripts/assemble_kids_video.py \
  --frames-dir output/kids_01/frames \
  --audio output/kids_01/audio/master_audio.wav \
  --timeline output/kids_01/audio/timeline.json \
  --out output/kids_01/final_3d_video.mp4
```
