#!/usr/bin/env python3
"""Assemble rendered PNG frames, mixed audio, Pillow-shaped Devanagari subtitles, and watermark into MP4."""

import argparse
import json
import os
import subprocess
import textwrap
from PIL import Image, ImageDraw, ImageFont

FONT_BOLD = "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"


def make_watermark_badge(brand_name: str, out_path: str) -> str:
    """Create a clean top-right channel circular badge and lower-left brand watermark."""
    img = Image.new("RGBA", (1280, 720), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    cx, cy, r = 1210, 62, 42
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(225, 20, 20, 225), outline=(255, 230, 0, 245), width=4)
    initials = "".join(w[0].upper() for w in brand_name.split()[:2]) or "GT"
    lat_font = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    b_font = ImageFont.truetype(lat_font, 30) if os.path.exists(lat_font) else ImageFont.load_default()
    bb = draw.textbbox((0, 0), initials, font=b_font)
    draw.text((cx - (bb[2] - bb[0]) // 2, cy - (bb[3] - bb[1]) // 2 - 4), initials, font=b_font, fill=(255, 255, 255, 255))

    has_devanagari = any("\u0900" <= ch <= "\u097f" for ch in brand_name)
    wm_font_path = FONT_BOLD if has_devanagari else lat_font
    s_font = ImageFont.truetype(wm_font_path, 22) if os.path.exists(wm_font_path) else ImageFont.load_default()
    draw.text((28, 676), brand_name, font=s_font, fill=(255, 255, 255, 145), stroke_width=2, stroke_fill=(0, 0, 0, 145))

    img.save(out_path)
    return out_path


def render_subtitle_overlays(timeline: dict, sub_dir: str) -> list[tuple[float, float, str]]:
    """Pre-render crisp HarfBuzz-shaped Devanagari subtitle PNGs via Pillow."""
    os.makedirs(sub_dir, exist_ok=True)
    font = ImageFont.truetype(FONT_BOLD, 32) if os.path.exists(FONT_BOLD) else ImageFont.load_default()
    overlays = []
    idx = 0

    for shot in timeline.get("shots", []):
        for line in shot.get("lines", []):
            idx += 1
            text = line["text"].strip()
            wrapped = "\n".join(textwrap.wrap(text, width=48))
            img = Image.new("RGBA", (1280, 150), (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)
            bb = draw.multiline_textbbox((0, 0), wrapped, font=font, align="center", spacing=6)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            tx = (1280 - tw) // 2
            ty = max(8, 128 - th)
            draw.multiline_text(
                (tx, ty),
                wrapped,
                font=font,
                fill=(255, 255, 255, 255),
                stroke_width=4,
                stroke_fill=(0, 0, 0, 240),
                align="center",
                spacing=6,
            )
            png_path = os.path.join(sub_dir, f"sub_{idx:04d}.png")
            img.save(png_path)
            overlays.append((float(line["start_sec"]), float(line["end_sec"]), png_path))
    return overlays


def main() -> None:
    parser = argparse.ArgumentParser(description="Assemble 2D story frames + audio + subtitles into MP4.")
    parser.add_argument("--frames-dir", required=True)
    parser.add_argument("--audio", required=True)
    parser.add_argument("--timeline", required=True)
    parser.add_argument("--brand-name", default="Gomu Toons")
    parser.add_argument("--burn-subtitles", action="store_true", help="Burn HarfBuzz-shaped Devanagari subtitles")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.timeline, "r", encoding="utf-8") as f:
        timeline = json.load(f)

    fps = int(timeline.get("fps", 24))
    badge_path = os.path.join(args.frames_dir, "_watermark_overlay.png")
    make_watermark_badge(args.brand_name, badge_path)

    frames_pattern = os.path.join(args.frames_dir, "frame_%05d.png")
    cmd = ["ffmpeg", "-y", "-framerate", str(fps), "-i", frames_pattern, "-i", badge_path, "-i", args.audio]

    vf_steps = ["[0:v]scale=1280:720:flags=lanczos[base]", "[1:v]scale=1280:720[wm]", "[base][wm]overlay=0:0[v0]"]
    last_label = "v0"

    if args.burn_subtitles:
        subs = render_subtitle_overlays(timeline, os.path.join(args.frames_dir, "_subs"))
        for idx, (s0, s1, png_path) in enumerate(subs, start=1):
            inp_idx = 2 + idx
            cmd.extend(["-i", png_path])
            next_label = f"v{idx}"
            vf_steps.append(f"[{last_label}][{inp_idx}:v]overlay=0:565:enable='between(t,{s0:.3f},{s1:.3f})'[{next_label}]")
            last_label = next_label

    cmd.extend(
        [
            "-filter_complex",
            ";".join(vf_steps),
            "-map",
            f"[{last_label}]",
            "-map",
            "2:a",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "19",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-shortest",
            args.out,
        ]
    )
    subprocess.run(cmd, check=True)
    print(f"Assembled final video: {args.out}")


if __name__ == "__main__":
    main()
