#!/usr/bin/env python3
"""Generate 1280x720 high-CTR YouTube thumbnails for Hindi 3D cartoon stories."""

import argparse
import os
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

FONT_BOLD = "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"


def load_font(size: int) -> ImageFont.FreeTypeFont:
    if os.path.exists(FONT_BOLD):
        return ImageFont.truetype(FONT_BOLD, size)
    return ImageFont.load_default()


def enhance_base_image(path: str) -> Image.Image:
    img = Image.open(path).convert("RGB").resize((1280, 720), Image.Resampling.LANCZOS)
    img = ImageEnhance.Color(img).enhance(1.32)
    img = ImageEnhance.Contrast(img).enhance(1.14)
    img = ImageEnhance.Sharpness(img).enhance(1.18)
    return img


def draw_yellow_outline_title(img: Image.Image, title: str, subtitle: str | None) -> Image.Image:
    base = img.convert("RGBA")
    shadow_layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(shadow_layer)

    # Top-right/top-center placement matching reference thumbnails
    font_size = 112 if len(title) <= 18 else 88
    font = load_font(font_size)
    bbox = s_draw.textbbox((0, 0), title, font=font)
    tw = bbox[2] - bbox[0]
    tx = max(40, min(1240 - tw, 1220 - tw))
    ty = 26

    s_draw.text((tx + 6, ty + 8), title, font=font, fill=(0, 0, 0, 210), stroke_width=10, stroke_fill=(0, 0, 0, 210))
    shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(radius=4))
    base = Image.alpha_composite(base, shadow_layer)

    draw = ImageDraw.Draw(base)
    draw.text((tx, ty), title, font=font, fill="#FFE600", stroke_width=8, stroke_fill="#111111")

    if subtitle:
        s_font = load_font(48)
        sb = draw.textbbox((0, 0), subtitle, font=s_font)
        sx = max(40, 1220 - (sb[2] - sb[0]))
        draw.text((sx, ty + font_size + 22), subtitle, font=s_font, fill="#FFFFFF", stroke_width=5, stroke_fill="#B80000")

    return base.convert("RGB")


def draw_white_banner_title(img: Image.Image, title: str, accent_words: int = 2) -> Image.Image:
    base = img.convert("RGBA")
    draw = ImageDraw.Draw(base)

    font_size = 86 if len(title) <= 22 else 70
    font = load_font(font_size)
    words = title.split()
    split_idx = max(1, len(words) - accent_words) if len(words) > 1 else 1
    first_part = " ".join(words[:split_idx])
    second_part = " ".join(words[split_idx:])

    b1 = draw.textbbox((0, 0), first_part + (" " if second_part else ""), font=font)
    b2 = draw.textbbox((0, 0), second_part, font=font) if second_part else (0, 0, 0, 0)
    total_w = (b1[2] - b1[0]) + (b2[2] - b2[0])
    total_h = max(b1[3] - b1[1], b2[3] - b2[1])

    pad_x, pad_y = 34, 14
    cx = 640
    bx0 = max(20, cx - total_w // 2 - pad_x)
    bx1 = min(1260, cx + total_w // 2 + pad_x)
    by0, by1 = 16, 16 + total_h + pad_y * 2

    draw.rounded_rectangle([bx0, by0, bx1, by1], radius=16, fill=(255, 255, 255, 245), outline=(20, 20, 20, 255), width=4)
    tx = (bx0 + bx1 - total_w) // 2
    ty = by0 + pad_y - 6
    draw.text((tx, ty), first_part, font=font, fill="#111111")
    if second_part:
        draw.text((tx + (b1[2] - b1[0]), ty), second_part, font=font, fill="#E10600")

    return base.convert("RGB")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate 1280x720 YouTube thumbnail.")
    parser.add_argument("--image", required=True, help="Source hero render PNG/JPG")
    parser.add_argument("--title", required=True, help="Bold Hindi headline text")
    parser.add_argument("--subtitle", default="", help="Optional secondary badge text")
    parser.add_argument("--style", choices=["yellow_outline", "white_banner"], default="yellow_outline")
    parser.add_argument("--out", required=True, help="Output thumbnail path (.jpg or .png)")
    args = parser.parse_args()

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    img = enhance_base_image(args.image)
    if args.style == "white_banner":
        result = draw_white_banner_title(img, args.title)
    else:
        result = draw_yellow_outline_title(img, args.title, args.subtitle or None)

    result.save(args.out, quality=95)
    print(f"Saved thumbnail: {args.out} ({result.size[0]}x{result.size[1]})")


if __name__ == "__main__":
    main()
