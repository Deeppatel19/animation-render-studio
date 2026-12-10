#!/usr/bin/env python3
"""Slice 4x4 character turnaround sheets into transparent-background PNG pose assets."""

import json
import os
import cv2
import numpy as np
from PIL import Image


def extract_cell_sprite(cell_bgr: np.ndarray, top_skip_ratio: float = 0.0) -> Image.Image:
    """Isolate the main character silhouette in a grid cell and make outer background transparent."""
    h, w = cell_bgr.shape[:2]
    if top_skip_ratio > 0:
        cell_bgr = cell_bgr[int(h * top_skip_ratio) :, :]
        h, w = cell_bgr.shape[:2]

    # Detect non-white foreground mask (ignoring soft ground drop shadow & text labels)
    gray = cv2.cvtColor(cell_bgr, cv2.COLOR_BGR2GRAY)
    sat = cv2.cvtColor(cell_bgr, cv2.COLOR_BGR2HSV)[:, :, 1]
    fg = ((gray < 236) | (sat > 18)).astype(np.uint8) * 255

    # Close tiny internal gaps and find largest connected component (the character, not text labels)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    closed = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, kernel)
    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(closed)
    if num_labels <= 1:
        rgba = cv2.cvtColor(cell_bgr, cv2.COLOR_BGR2RGBA)
        return Image.fromarray(rgba)

    # Pick largest non-background component
    areas = stats[1:, cv2.CC_STAT_AREA]
    best_id = int(np.argmax(areas)) + 1
    x, y, bw, bh, _ = stats[best_id]

    # Floodfill outer background from cell borders on original RGB to preserve white socks/eyes inside character
    pad = 12
    x0 = max(0, x - pad)
    y0 = max(0, y - pad)
    x1 = min(w, x + bw + pad)
    y1 = min(h, y + bh + pad)
    crop = cell_bgr[y0:y1, x0:x1]
    ch, cw = crop.shape[:2]

    # Floodfill outer pure-white background using FIXED_RANGE so smooth 3D shading never leaks inside
    flood = crop.copy()
    mask = np.zeros((ch + 2, cw + 2), np.uint8)
    ff_flags = 8 | (255 << 8) | cv2.FLOODFILL_FIXED_RANGE | cv2.FLOODFILL_MASK_ONLY
    for sx, sy in [(0, 0), (cw - 1, 0), (0, ch - 1), (cw - 1, ch - 1)]:
        if int(crop[sy, sx].min()) >= 235:
            cv2.floodFill(flood, mask, (sx, sy), (0, 255, 0), (14, 14, 14), (14, 14, 14), flags=ff_flags)

    alpha = np.where(mask[1:-1, 1:-1] == 255, 0, 255).astype(np.uint8)
    # Feather edge slightly for clean anti-aliased cutout
    alpha = cv2.GaussianBlur(alpha, (3, 3), 0.7)
    rgba = cv2.cvtColor(crop, cv2.COLOR_BGR2RGBA)
    rgba[:, :, 3] = alpha
    return Image.fromarray(rgba)


def main() -> None:
    skill_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    manifest_path = os.path.join(skill_dir, "assets", "characters.json")
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    for cid, cfg in manifest["cast"].items():
        sheet_path = os.path.join(skill_dir, cfg["sheet"])
        out_dir = os.path.join(skill_dir, cfg["poses_dir"])
        os.makedirs(out_dir, exist_ok=True)

        bgr = cv2.imread(sheet_path)
        sh, sw = bgr.shape[:2]
        # Mia and Pop sheets have a small title banner (~5.5% height) at top
        y_offset = int(sh * 0.055) if cid in ("mia", "pop") else 0
        grid_h = sh - y_offset
        cell_h = grid_h // 4
        cell_w = sw // 4

        for r, row_names in enumerate(cfg["grid_poses"]):
            for c, pose_name in enumerate(row_names):
                y0 = y_offset + r * cell_h
                y1 = y_offset + (r + 1) * cell_h
                x0 = c * cell_w
                x1 = (c + 1) * cell_w
                # Trim bottom 14% of cell where pose label text sits
                cell = bgr[y0 : int(y0 + cell_h * 0.87), x0:x1]
                sprite = extract_cell_sprite(cell)
                sprite.save(os.path.join(out_dir, f"{pose_name}.png"))
        print(f"Extracted 16 poses for {cid} -> {out_dir}")


if __name__ == "__main__":
    main()
