# Animation Render Studio — Permanent Repository Rules

## Video Project Organization & Colab Handoff

1. **Separate Folder Per Video**:
   - Never overwrite previous video scripts, data files, or render pipelines.
   - Put every video project inside its own numbered subfolder under `videos/` (for example: `videos/01_az_rhyming/`, `videos/02_brush_teeth/`, `videos/03_hindi_story/`).
   - Each video folder MUST be self-contained with its own scripts, story/data JSON, assets (or relative references), and an executable `render_all.sh` entrypoint that produces the final `.mp4` inside that folder when run from that directory (`cd "$VIDEO_FOLDER" && bash render_all.sh`).

2. **Single Selector in Colab (`render_in_colab.ipynb`)**:
   - Cell 1 of `render_in_colab.ipynb` defines a single clear selector variable:
     ```python
     VIDEO_FOLDER = "videos/01_az_rhyming"
     ```
   - Colab executes the render solely via:
     ```bash
     cd "$VIDEO_FOLDER" && bash render_all.sh
     ```

3. **Automatic Handoff**:
   - Whenever the user asks to create a new 3D cartoon video or 2D Hindi story video:
     1. Inspect `videos/` and create the next numbered subfolder (e.g. `videos/02_brush_teeth/`, `videos/03_hindi_story/`).
     2. Generate all scripts, story config, and `render_all.sh` inside that new subfolder without modifying or overwriting earlier `videos/*` folders.
     3. Update `VIDEO_FOLDER` in Cell 1 of `render_in_colab.ipynb` to point to the newly created folder.
     4. Commit and push the changes to GitHub `main`.
