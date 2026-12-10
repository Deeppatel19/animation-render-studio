#!/usr/bin/env python3
"""Assemble 3D kids song frames (1920x1080) with 02:00 timer and two-tier preschool karaoke captions."""

import argparse
import json
import math
import os
import subprocess
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1920, 1080
HERO_COLORS = ["#FFE135", "#4ADE80", "#38BDF8", "#FB7185", "#FB923C"]
POP_SCALES = [0.85, 1.03, 1.12, 1.00]


def load_fredoka(skill_dir: str, size: int, weight: int) -> ImageFont.FreeTypeFont:
    f_path = os.path.join(skill_dir, "assets", "fonts", "Fredoka.ttf")
    if os.path.exists(f_path):
        font = ImageFont.truetype(f_path, size)
        try:
            font.set_variation_by_axes([weight, 100])
        except Exception:
            pass
        return font
    pop_path = os.path.join(skill_dir, "assets", "fonts", "Poppins-Bold.ttf")
    if os.path.exists(pop_path):
        return ImageFont.truetype(pop_path, size)
    return ImageFont.load_default()


def load_bottom_font(skill_dir: str, size: int) -> ImageFont.FreeTypeFont:
    f_path = os.path.join(skill_dir, "assets", "fonts", "Fredoka.ttf")
    if os.path.exists(f_path):
        return load_fredoka(skill_dir, size, 600)
    pop_path = os.path.join(skill_dir, "assets", "fonts", "Poppins-Bold.ttf")
    if os.path.exists(pop_path):
        return ImageFont.truetype(pop_path, size)
    return ImageFont.load_default()


def make_timer_badge(remaining_sec: int, skill_dir: str) -> Image.Image:
    mm, ss = divmod(max(0, remaining_sec), 60)
    label = f"{mm:02d}:{ss:02d}"
    img = Image.new("RGBA", (280, 106), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([8, 8, 272, 98], radius=28, fill=(225, 25, 45, 238), outline=(255, 225, 53, 255), width=6)
    font = load_fredoka(skill_dir, 56, 700)
    bb = draw.textbbox((0, 0), label, font=font)
    draw.text(((280 - (bb[2] - bb[0])) // 2, (106 - (bb[3] - bb[1])) // 2 - 8), label, font=font, fill="#FFFFFF")
    return img


def render_hero_phrase_layer(words: list[str], font: ImageFont.FreeTypeFont, color_offset: int) -> Image.Image:
    """Render top-line 92px multi-color hero phrase with 10px #1E1B18 outline and soft 4px drop shadow."""
    tmp = Image.new("RGBA", (W, 240), (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp)
    space_w = td.textbbox((0, 0), " ", font=font)[2]
    word_boxes = [td.textbbox((0, 0), w, font=font) for w in words]
    word_widths = [bb[2] - bb[0] for bb in word_boxes]
    total_w = sum(word_widths) + space_w * max(0, len(words) - 1)
    max_h = max((bb[3] - bb[1] for bb in word_boxes), default=92)

    cw = max(200, total_w + 80)
    ch = max(140, max_h + 70)
    shadow = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(shadow)
    fg = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    f_draw = ImageDraw.Draw(fg)

    x_cursor = (cw - total_w) // 2
    y_text = (ch - max_h) // 2 - 8
    for idx, (word, w_px) in enumerate(zip(words, word_widths)):
        fill_hex = HERO_COLORS[(color_offset + idx) % len(HERO_COLORS)]
        s_draw.text((x_cursor + 4, y_text + 4), word, font=font, fill=(0, 0, 0, 195), stroke_width=10, stroke_fill=(0, 0, 0, 195))
        f_draw.text((x_cursor, y_text), word, font=font, fill=fill_hex, stroke_width=10, stroke_fill="#1E1B18")
        x_cursor += w_px + space_w

    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=4))
    return Image.alpha_composite(shadow, fg)


def render_bottom_line_layer(text: str, font: ImageFont.FreeTypeFont) -> Image.Image:
    """Render bottom-line 44px white lyric with 6px #000000 outline and subtle shadow."""
    shadow = Image.new("RGBA", (W, 120), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(shadow)
    fg = Image.new("RGBA", (W, 120), (0, 0, 0, 0))
    f_draw = ImageDraw.Draw(fg)

    bb = f_draw.textbbox((0, 0), text, font=font)
    tw = bb[2] - bb[0]
    th = bb[3] - bb[1]
    tx = (W - tw) // 2
    ty = (120 - th) // 2 - 4

    s_draw.text((tx + 3, ty + 3), text, font=font, fill=(0, 0, 0, 175), stroke_width=6, stroke_fill=(0, 0, 0, 175))
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=3))
    f_draw.text((tx, ty), text, font=font, fill="#FFFFFF", stroke_width=6, stroke_fill="#000000")
    return Image.alpha_composite(shadow, fg)


def extract_hero_words(line_entry: dict) -> list[str]:
    hero = line_entry.get("hero_text", "").strip()
    if hero:
        return hero.split()
    words = [w.strip(",.!?;:") for w in line_entry["text"].split() if w.strip(",.!?;:")]
    return words[:3] if len(words) >= 3 else words


def main() -> None:
    parser = argparse.ArgumentParser(description="Assemble 1920x1080 3D kids video with two-tier karaoke captions.")
    parser.add_argument("--frames-dir", required=True)
    parser.add_argument("--audio", required=True)
    parser.add_argument("--timeline", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    skill_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.timeline, "r", encoding="utf-8") as f:
        timeline = json.load(f)

    fps = int(timeline.get("fps", 24))
    countdown_start = int(timeline.get("countdown_seconds", 120))
    hero_font = load_fredoka(skill_dir, 92, 700)
    bottom_font = load_bottom_font(skill_dir, 44)

    # Pre-render timer badges per second
    timer_cache: dict[int, Image.Image] = {}

    # Pre-render 4-frame pop-in layers + bottom lyric layer per phrase
    phrase_assets = []
    color_cursor = 0
    for ln in timeline.get("lines", []):
        words = extract_hero_words(ln)
        hero_base = render_hero_phrase_layer(words, hero_font, color_cursor)
        color_cursor += len(words)
        scaled_pops = []
        for sc in POP_SCALES:
            nw = max(1, int(round(hero_base.width * sc)))
            nh = max(1, int(round(hero_base.height * sc)))
            scaled_pops.append(hero_base.resize((nw, nh), Image.Resampling.LANCZOS))
        bottom_layer = render_bottom_line_layer(ln["text"].strip(), bottom_font)
        phrase_assets.append(
            {
                "start_frame": int(ln["start_frame"]),
                "end_frame": int(ln["end_frame"]),
                "pops": scaled_pops,
                "bottom": bottom_layer,
            }
        )

    comp_dir = os.path.join(args.frames_dir, "_composited")
    os.makedirs(comp_dir, exist_ok=True)

    # Composite rendered frames cleanly at 1920x1080
    frame_idx = 1
    while True:
        src_png = os.path.join(args.frames_dir, f"frame_{frame_idx:05d}.png")
        if not os.path.exists(src_png):
            break
        canvas = Image.open(src_png).convert("RGBA")
        if canvas.size != (W, H):
            canvas = canvas.resize((W, H), Image.Resampling.LANCZOS)

        elapsed_sec = int((frame_idx - 1) // fps)
        if elapsed_sec not in timer_cache:
            timer_cache[elapsed_sec] = make_timer_badge(countdown_start - elapsed_sec, skill_dir)
        canvas.alpha_composite(timer_cache[elapsed_sec], dest=(W - 310, 28))

        for ph in phrase_assets:
            if ph["start_frame"] <= frame_idx <= ph["end_frame"]:
                age = frame_idx - ph["start_frame"]
                pop_img = ph["pops"][min(age, len(POP_SCALES) - 1)]
                hx = (W - pop_img.width) // 2
                hy = 870 - pop_img.height // 2
                canvas.alpha_composite(pop_img, dest=(hx, hy))
                canvas.alpha_composite(ph["bottom"], dest=(0, 975 - ph["bottom"].height // 2))
                break

        canvas.convert("RGB").save(os.path.join(comp_dir, f"frame_{frame_idx:05d}.png"))
        frame_idx += 1

    if frame_idx == 1:
        raise RuntimeError(f"No frames found in {args.frames_dir}")

    comp_pattern = os.path.join(comp_dir, "frame_%05d.png")
    cmd = [
        "ffmpeg",
        "-y",
        "-framerate",
        str(fps),
        "-i",
        comp_pattern,
        "-i",
        args.audio,
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-shortest",
        args.out,
    ]
    subprocess.run(cmd, check=True)
    print(f"Assembled 1920x1080 kids 3D video with two-tier karaoke captions: {args.out}")


if __name__ == "__main__":
    main()
