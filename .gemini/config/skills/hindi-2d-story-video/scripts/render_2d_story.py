#!/usr/bin/env python3
"""100% code-based PyCairo + Pillow 2D renderer for Hindi village & street-food moral stories."""

import argparse
import json
import math
import os
import cairo
from PIL import Image, ImageDraw, ImageFont

FONT_BOLD = "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"
BASE_W, BASE_H = 1280, 720


def hex_rgb(hex_str: str) -> tuple[float, float, float]:
    h = hex_str.lstrip("#")
    return tuple(int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))


def fill_stroke(ctx: cairo.Context, rgb: tuple[float, float, float], outline: float = 2.6) -> None:
    ctx.set_source_rgb(*rgb)
    ctx.fill_preserve()
    ctx.set_source_rgb(0.10, 0.08, 0.07)
    ctx.set_line_width(outline)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.stroke()


def rounded_rect(ctx: cairo.Context, x: float, y: float, w: float, h: float, r: float) -> None:
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def make_sign_surface(text: str, bg_hex: str, fg_hex: str, border_hex: str, w: int = 520, h: int = 92) -> cairo.ImageSurface:
    img = Image.new("RGBA", (w, h), bg_hex)
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(FONT_BOLD, 42) if os.path.exists(FONT_BOLD) else ImageFont.load_default()
    bb = draw.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    draw.rectangle([4, 4, w - 5, h - 5], outline=border_hex, width=5)
    draw.text(((w - tw) / 2, (h - th) / 2 - 5), text, font=font, fill=fg_hex)
    # Convert RGBA -> BGRA for Cairo ARGB32 little-endian
    r, g, b, a = img.split()
    bgra = Image.merge("RGBA", (b, g, r, a)).tobytes()
    return cairo.ImageSurface.create_for_data(bytearray(bgra), cairo.FORMAT_ARGB32, w, h)


def draw_hut(ctx: cairo.Context, x: float, y: float, w: float, h: float, roof_rgb: tuple[float, float, float]) -> None:
    # Mud/plaster wall
    ctx.rectangle(x, y, w, h)
    fill_stroke(ctx, (0.91, 0.80, 0.62), 2.4)
    # Door
    rounded_rect(ctx, x + w * 0.36, y + h * 0.38, w * 0.28, h * 0.62, 6)
    fill_stroke(ctx, (0.42, 0.24, 0.12), 2.2)
    # Terracotta / sloped roof
    ctx.move_to(x - 18, y + 6)
    ctx.line_to(x + w * 0.5, y - h * 0.52)
    ctx.line_to(x + w + 18, y + 6)
    ctx.close_path()
    fill_stroke(ctx, roof_rgb, 2.8)


def draw_tree(ctx: cairo.Context, x: float, y: float, scale: float = 1.0, banyan: bool = False) -> None:
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(scale, scale)
    # Trunk
    ctx.move_to(-22, 0)
    ctx.curve_to(-16, -90, -18, -160, -28, -210)
    ctx.line_to(28, -210)
    ctx.curve_to(18, -160, 16, -90, 22, 0)
    ctx.close_path()
    fill_stroke(ctx, (0.46, 0.28, 0.14), 2.6)
    if banyan:
        # Aerial hanging roots
        ctx.set_source_rgb(0.38, 0.22, 0.11)
        ctx.set_line_width(4.5)
        for rx in (-68, -42, 46, 74):
            ctx.move_to(rx, -185)
            ctx.curve_to(rx - 6, -110, rx + 5, -50, rx, 0)
            ctx.stroke()
    # Layered leafy canopy
    for cx, cy, rad, col in [
        (-65, -215, 62, (0.14, 0.52, 0.16)),
        (65, -215, 62, (0.14, 0.52, 0.16)),
        (0, -255, 78, (0.18, 0.62, 0.20)),
        (-35, -235, 56, (0.24, 0.70, 0.24)),
        (38, -235, 54, (0.24, 0.70, 0.24)),
    ]:
        ctx.arc(cx, cy, rad, 0, 2 * math.pi)
        fill_stroke(ctx, col, 2.4)
    ctx.restore()


def draw_set_far(ctx: cairo.Context, set_name: str, weather: str) -> None:
    # Sky gradient
    pat = cairo.LinearGradient(0, 0, 0, 480)
    if weather == "snow":
        pat.add_color_stop_rgb(0, 0.45, 0.66, 0.88)
        pat.add_color_stop_rgb(1, 0.84, 0.92, 0.98)
    else:
        pat.add_color_stop_rgb(0, 0.32, 0.72, 0.98)
        pat.add_color_stop_rgb(1, 0.78, 0.93, 1.00)
    ctx.set_source(pat)
    ctx.rectangle(-160, -80, BASE_W + 320, 560)
    ctx.fill()

    if set_name in ("food_cart_thela", "village_chowk"):
        # Soft clouds
        ctx.set_source_rgba(1, 1, 1, 0.85)
        for cx, cy, r in [(180, 105, 36), (218, 98, 44), (255, 108, 34), (920, 88, 38), (962, 82, 46), (1002, 94, 32)]:
            ctx.arc(cx, cy, r, 0, 2 * math.pi)
            ctx.fill()
        # Distant fields / snowy hills
        ctx.move_to(-160, 420)
        ctx.curve_to(280, 355, 780, 365, BASE_W + 160, 415)
        ctx.line_to(BASE_W + 160, 520)
        ctx.line_to(-160, 520)
        ctx.close_path()
        ctx.set_source_rgb(*(0.80, 0.89, 0.96) if weather == "snow" else (0.50, 0.78, 0.30))
        ctx.fill()
    elif set_name == "police_station":
        ctx.set_source_rgb(0.96, 0.89, 0.70)
        ctx.rectangle(-160, -80, BASE_W + 320, 620)
        ctx.fill()


def draw_set_mid(ctx: cairo.Context, set_name: str, weather: str, sign_surf: cairo.ImageSurface) -> None:
    if set_name == "food_cart_thela":
        draw_tree(ctx, 135, 455, 1.05)
        draw_tree(ctx, 1140, 455, 0.95)
        draw_hut(ctx, 210, 330, 170, 120, (0.82, 0.32, 0.14))
        draw_hut(ctx, 900, 335, 185, 118, (0.76, 0.28, 0.12))
    elif set_name == "village_chowk":
        draw_hut(ctx, 110, 345, 175, 118, (0.82, 0.32, 0.14))
        draw_hut(ctx, 985, 345, 175, 118, (0.76, 0.28, 0.12))
        draw_tree(ctx, 640, 470, 1.38, banyan=True)
    elif set_name == "police_station":
        # Two-tone wall dado
        ctx.set_source_rgb(0.18, 0.42, 0.68)
        ctx.rectangle(-160, 405, BASE_W + 320, 190)
        ctx.fill()
        # Barred window
        ctx.rectangle(360, 120, 185, 190)
        fill_stroke(ctx, (0.52, 0.82, 0.98), 4.0)
        ctx.set_source_rgb(0.15, 0.15, 0.15)
        ctx.set_line_width(5)
        for bx in range(390, 535, 34):
            ctx.move_to(bx, 122)
            ctx.line_to(bx, 308)
            ctx.stroke()
        # Framed portrait
        ctx.rectangle(160, 125, 120, 150)
        fill_stroke(ctx, (0.94, 0.90, 0.82), 4.0)
        ctx.arc(220, 185, 28, 0, 2 * math.pi)
        fill_stroke(ctx, (0.86, 0.70, 0.56), 2.0)
        # Gram Police Station signboard
        ctx.set_source_surface(sign_surf, 640, 128)
        ctx.paint()
    elif set_name == "home_interior":
        ctx.set_source_rgb(0.90, 0.77, 0.55)
        ctx.rectangle(-160, -80, BASE_W + 320, 620)
        ctx.fill()
        # Wall niche with clay pots
        rounded_rect(ctx, 495, 145, 250, 175, 8)
        fill_stroke(ctx, (0.64, 0.45, 0.26), 3.0)
        for px, col in [(555, (0.72, 0.34, 0.16)), (625, (0.82, 0.62, 0.22)), (690, (0.68, 0.30, 0.14))]:
            ctx.arc(px, 285, 28, 0, 2 * math.pi)
            fill_stroke(ctx, col, 2.2)


def draw_thela_cart(ctx: cairo.Context, food_type: str, frame: int, sign_surf: cairo.ImageSurface) -> None:
    cx, cy = 470, 415
    # Spoked wheels
    for wx in (cx - 125, cx + 135):
        ctx.arc(wx, cy + 160, 66, 0, 2 * math.pi)
        ctx.set_source_rgb(0.14, 0.14, 0.14)
        ctx.set_line_width(10)
        ctx.stroke()
        ctx.set_line_width(3.5)
        for a in range(8):
            ang = a * math.pi / 4
            ctx.move_to(wx, cy + 160)
            ctx.line_to(wx + 62 * math.cos(ang), cy + 160 + 62 * math.sin(ang))
            ctx.stroke()

    # Cart wooden body
    rounded_rect(ctx, cx - 220, cy + 15, 440, 115, 10)
    fill_stroke(ctx, (0.72, 0.44, 0.18), 3.0)
    # Canopy posts & blue tarp top
    for px in (cx - 205, cx + 193):
        ctx.rectangle(px, cy - 220, 14, 240)
        fill_stroke(ctx, (0.54, 0.30, 0.12), 2.5)
    rounded_rect(ctx, cx - 235, cy - 245, 475, 38, 10)
    fill_stroke(ctx, (0.14, 0.46, 0.86), 3.0)
    ctx.set_source_surface(sign_surf, cx - 210, cy - 210)
    ctx.paint()

    # Blue LPG burner glow
    for fx in range(cx - 125, cx - 45, 18):
        ctx.arc(fx, cy + 12, 8 + 2 * math.sin(frame * 0.6 + fx), 0, 2 * math.pi)
        ctx.set_source_rgb(0.12, 0.64, 1.0)
        ctx.fill()

    # Cooking vessel & food props
    if food_type == "momos":
        for dy in (-28, -62):
            rounded_rect(ctx, cx - 155, cy + dy, 145, 34, 6)
            fill_stroke(ctx, (0.78, 0.81, 0.85), 2.5)
        for mx in range(cx - 135, cx - 25, 24):
            ctx.arc(mx, cy - 66, 13, math.pi, 2 * math.pi)
            fill_stroke(ctx, (0.96, 0.91, 0.76), 2.0)
    elif food_type == "chowmein_roll":
        # Giant black tawa + golden noodles + stacked rolls
        ctx.save()
        ctx.translate(cx - 75, cy + 2)
        ctx.scale(1.0, 0.32)
        ctx.arc(0, 0, 105, 0, 2 * math.pi)
        fill_stroke(ctx, (0.14, 0.14, 0.16), 3.0)
        ctx.restore()
        ctx.arc(cx - 75, cy - 6, 48, math.pi, 2 * math.pi)
        fill_stroke(ctx, (0.96, 0.66, 0.14), 2.2)
        # Stacked rolls on steel platter
        for row, cnt in [(0, 4), (1, 3), (2, 2)]:
            for idx in range(cnt):
                rx = cx + 70 + idx * 32 + row * 14
                ry = cy - 4 - row * 18
                rounded_rect(ctx, rx, ry, 42, 18, 7)
                fill_stroke(ctx, (0.92, 0.72, 0.24), 2.0)
    else:
        # Kadhai + Handi
        ctx.arc(cx - 85, cy - 4, 58, 0, math.pi)
        fill_stroke(ctx, (0.18, 0.18, 0.20), 2.8)
        rounded_rect(ctx, cx + 45, cy - 42, 105, 58, 12)
        fill_stroke(ctx, (0.80, 0.83, 0.87), 2.6)

    # Red & green sauce bottles
    for bx, col in [(cx - 205, (0.88, 0.12, 0.12)), (cx - 178, (0.18, 0.74, 0.22))]:
        rounded_rect(ctx, bx, cy - 36, 20, 50, 5)
        fill_stroke(ctx, col, 2.0)

    # Rising translucent steam wisps
    for i in range(4):
        phase = ((frame * 0.045) + i * 0.25) % 1.0
        sy = (cy - 45) - phase * 95
        sx = (cx - 85) + 12 * math.sin(phase * 6.0 + i)
        ctx.set_source_rgba(1, 1, 1, 0.55 * (1.0 - phase))
        ctx.arc(sx, sy, 14 + phase * 10, 0, 2 * math.pi)
        ctx.fill()


def draw_set_fore(
    ctx: cairo.Context,
    set_name: str,
    weather: str,
    food_type: str,
    frame: int,
    sign_surf: cairo.ImageSurface,
    draw_ground_only: bool = False,
    draw_props_only: bool = False,
) -> None:
    if not draw_props_only:
        if set_name in ("food_cart_thela", "village_chowk"):
            ctx.set_source_rgb(*(0.86, 0.92, 0.98) if weather == "snow" else (0.76, 0.60, 0.38))
            ctx.rectangle(-160, 445, BASE_W + 320, 360)
            ctx.fill()
        elif set_name == "police_station":
            ctx.set_source_rgb(0.68, 0.56, 0.44)
            ctx.rectangle(-160, 540, BASE_W + 320, 260)
            ctx.fill()
        elif set_name == "home_interior":
            ctx.set_source_rgb(0.64, 0.50, 0.34)
            ctx.rectangle(-160, 525, BASE_W + 320, 270)
            ctx.fill()

    if draw_ground_only:
        return

    if set_name == "food_cart_thela":
        draw_thela_cart(ctx, food_type, frame, sign_surf)
    elif set_name == "police_station":
        # Wooden desk + ledgers
        rounded_rect(ctx, 560, 430, 520, 180, 8)
        fill_stroke(ctx, (0.58, 0.30, 0.12), 3.0)
        for lx, col in [(620, (0.78, 0.14, 0.14)), (630, (0.16, 0.38, 0.78))]:
            rounded_rect(ctx, lx, 405 - (lx - 620) * 1.4, 105, 18, 3)
            fill_stroke(ctx, col, 2.0)
    elif set_name == "home_interior":
        # Charpai cot
        rounded_rect(ctx, 160, 445, 390, 55, 8)
        fill_stroke(ctx, (0.14, 0.44, 0.64), 2.8)
        for lx in (175, 515):
            ctx.rectangle(lx, 495, 18, 65)
            fill_stroke(ctx, (0.46, 0.25, 0.10), 2.4)


def draw_character_2d(ctx: cairo.Context, cfg: dict, actor_state: dict, frame: int, viseme: int) -> None:
    role = cfg.get("role", "vendor")
    shirt_rgb = hex_rgb(cfg.get("shirt_color", "#FF1E7A"))
    pant_rgb = hex_rgb(cfg.get("pant_color", "#F4F1EA"))
    skin_rgb = hex_rgb(cfg.get("skin_color", "#E6A578"))
    is_female = role in ("wife", "female_customer")

    x, y = actor_state.get("pos", [640, 580])
    scale = float(actor_state.get("scale", 1.0))
    facing = -1.0 if actor_state.get("flip", False) else 1.0
    pose = actor_state.get("pose", "idle")
    if viseme > 0 and pose == "idle":
        pose = "talk_gesture"
    walking = bool(actor_state.get("walk", False))

    bob_y = abs(6.0 * math.sin(frame * 0.35)) if walking else 1.8 * math.sin(frame * 0.10)

    ctx.save()
    ctx.translate(x, y - bob_y)
    ctx.scale(scale * facing, scale)

    # Legs / Saree Skirt
    swing = 18.0 * math.sin(frame * 0.35) if walking else 0.0
    if is_female:
        ctx.move_to(-34, -125)
        ctx.line_to(34, -125)
        ctx.line_to(44, 0)
        ctx.line_to(-44, 0)
        ctx.close_path()
        fill_stroke(ctx, pant_rgb, 2.8)
    else:
        for lx, sw in [(-18, swing), (18, -swing)]:
            ctx.save()
            ctx.translate(lx, -120)
            ctx.rotate(math.radians(sw))
            rounded_rect(ctx, -13, 0, 26, 120, 8)
            fill_stroke(ctx, pant_rgb, 2.6)
            ctx.restore()

    # Torso
    rounded_rect(ctx, -40, -242, 80, 125, 18)
    fill_stroke(ctx, shirt_rgb, 2.8)

    if role == "vendor":
        # Gamcha towel draped over shoulder
        gamcha_rgb = hex_rgb(cfg.get("gamcha_color", "#FFFFFF"))
        rounded_rect(ctx, -34, -245, 20, 88, 6)
        fill_stroke(ctx, gamcha_rgb, 2.2)
        rounded_rect(ctx, 14, -245, 20, 88, 6)
        fill_stroke(ctx, gamcha_rgb, 2.2)
    elif is_female:
        # Saree pallu diagonal drape
        ctx.move_to(-38, -240)
        ctx.line_to(-12, -240)
        ctx.line_to(40, -125)
        ctx.line_to(12, -125)
        ctx.close_path()
        fill_stroke(ctx, pant_rgb, 2.4)

    # Arms (pose-driven)
    l_ang = 12 + 4 * math.sin(frame * 0.12)
    r_ang = -12 - 4 * math.sin(frame * 0.12)
    if pose == "cook_flip":
        l_ang = 52 + 12 * math.sin(frame * 0.35)
        r_ang = -58 - 14 * math.cos(frame * 0.35)
    elif pose == "talk_gesture":
        r_ang = -48 - 18 * math.sin(frame * 0.32)
        l_ang = 24 + 8 * math.cos(frame * 0.22)
    elif pose == "plead":
        l_ang = 58
        r_ang = -58
    elif pose == "shiver":
        l_ang = -24 + 5 * math.sin(frame * 0.9)
        r_ang = 24 - 5 * math.sin(frame * 0.9)

    for ax, ang in [(-42, l_ang), (42, r_ang)]:
        ctx.save()
        ctx.translate(ax, -225)
        ctx.rotate(math.radians(ang))
        rounded_rect(ctx, -11, 0, 22, 92, 10)
        fill_stroke(ctx, shirt_rgb, 2.5)
        ctx.arc(0, 96, 13, 0, 2 * math.pi)
        fill_stroke(ctx, skin_rgb, 2.4)
        ctx.restore()

    # Neck & Head
    rounded_rect(ctx, -13, -268, 26, 30, 8)
    fill_stroke(ctx, skin_rgb, 2.4)

    ctx.save()
    ctx.translate(0, -305)
    # Head oval
    ctx.save()
    ctx.scale(1.0, 1.12)
    ctx.arc(0, 0, 42, 0, 2 * math.pi)
    fill_stroke(ctx, skin_rgb, 2.8)
    ctx.restore()

    # Hair / Cap
    hair_rgb = (0.48, 0.48, 0.52) if role == "elder" else (0.09, 0.09, 0.10)
    ctx.arc(0, -14, 42, math.pi, 2 * math.pi)
    fill_stroke(ctx, hair_rgb, 2.5)
    if role == "police":
        rounded_rect(ctx, -46, -58, 92, 22, 6)
        fill_stroke(ctx, (0.46, 0.38, 0.22), 2.5)
        rounded_rect(ctx, -28, -38, 56, 8, 3)
        fill_stroke(ctx, (0.10, 0.10, 0.10), 2.0)

    # Eyes + Blink (avoid frame 1 so hero thumbnail always has open eyes)
    blink = (frame % 75) in (35, 36, 37)
    for ex in (-15, 15):
        if blink:
            ctx.set_source_rgb(0.1, 0.1, 0.1)
            ctx.set_line_width(3.0)
            ctx.move_to(ex - 9, -4)
            ctx.line_to(ex + 9, -4)
            ctx.stroke()
        else:
            ctx.arc(ex, -4, 9.5, 0, 2 * math.pi)
            fill_stroke(ctx, (1.0, 1.0, 1.0), 2.0)
            ctx.arc(ex + 2, -4, 4.6, 0, 2 * math.pi)
            ctx.set_source_rgb(0.08, 0.08, 0.08)
            ctx.fill()
            ctx.arc(ex + 3.5, -5.8, 1.6, 0, 2 * math.pi)
            ctx.set_source_rgb(1.0, 1.0, 1.0)
            ctx.fill()
        # Eyebrow
        ctx.set_source_rgb(*hair_rgb)
        ctx.set_line_width(3.2)
        ctx.move_to(ex - 10, -17)
        ctx.line_to(ex + 10, -19)
        ctx.stroke()

    if role == "elder":
        ctx.set_source_rgb(0.18, 0.18, 0.20)
        ctx.set_line_width(2.5)
        for ex in (-15, 15):
            ctx.arc(ex, -4, 12, 0, 2 * math.pi)
            ctx.stroke()
        ctx.move_to(-3, -4)
        ctx.line_to(3, -4)
        ctx.stroke()

    # Nose
    ctx.set_source_rgb(0.15, 0.10, 0.08)
    ctx.set_line_width(2.2)
    ctx.move_to(0, -4)
    ctx.line_to(5, 8)
    ctx.line_to(-1, 10)
    ctx.stroke()

    # Mustache or Bindi
    if not is_female:
        ctx.move_to(-18, 17)
        ctx.curve_to(-8, 11, 8, 11, 18, 17)
        ctx.curve_to(8, 22, -8, 22, -18, 17)
        fill_stroke(ctx, hair_rgb, 1.5)
    else:
        ctx.arc(0, -24, 4.2, 0, 2 * math.pi)
        ctx.set_source_rgb(0.88, 0.05, 0.08)
        ctx.fill()

    # 5-Viseme Lip-Sync Mouth (0..4)
    if viseme == 0:
        ctx.set_source_rgb(0.25, 0.08, 0.08)
        ctx.set_line_width(2.8)
        ctx.move_to(-10, 27)
        ctx.curve_to(-3, 31, 3, 31, 10, 27)
        ctx.stroke()
    elif viseme == 4:
        ctx.arc(0, 29, 7.5, 0, 2 * math.pi)
        fill_stroke(ctx, (0.48, 0.08, 0.10), 2.0)
    else:
        mh = [0, 4.5, 8.0, 12.5, 8.0][viseme]
        mw = [10, 11, 13, 14, 9][viseme]
        ctx.save()
        ctx.translate(0, 28)
        ctx.scale(mw, mh)
        ctx.arc(0, 0, 1.0, 0, 2 * math.pi)
        ctx.restore()
        fill_stroke(ctx, (0.45, 0.07, 0.10), 2.0)

    ctx.restore()  # end head
    ctx.restore()  # end character


def camera_transform(preset: str, progress: float) -> tuple[float, float, float]:
    base = {
        "wide": (1.00, 0.0, 0.0),
        "medium_two": (1.14, 0.0, -35.0),
        "ots_left": (1.28, -95.0, -45.0),
        "ots_right": (1.28, 95.0, -45.0),
        "closeup": (1.48, 0.0, -75.0),
        "food_insert": (1.42, 110.0, -30.0),
        "hero": (1.18, 35.0, -20.0),
    }.get(preset, (1.10, 0.0, -20.0))
    zoom = base[0] + 0.035 * progress
    return zoom, base[1], base[2]


def render_shot_frame(
    shot: dict,
    char_defs: dict,
    frame: int,
    progress: float,
    viseme_map: dict,
    sign_surfs: dict,
    out_w: int,
    out_h: int,
    out_path: str,
    camera_override: str | None = None,
) -> None:
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, out_w, out_h)
    ctx = cairo.Context(surf)
    ctx.scale(out_w / BASE_W, out_h / BASE_H)

    cam_name = camera_override or shot.get("camera", "medium_two")
    zoom, pan_x, pan_y = camera_transform(cam_name, progress)
    set_name = shot.get("set", "food_cart_thela")
    weather = shot.get("weather", "normal")
    food_type = shot.get("food_type", "chowmein_roll")
    sign_key = f"{set_name}_{shot.get('sign_text', '')}"

    # Layer 1: Far Parallax
    ctx.save()
    ctx.translate(BASE_W / 2 + pan_x * 0.35, BASE_H / 2 + pan_y * 0.35)
    ctx.scale(1.0 + (zoom - 1.0) * 0.45, 1.0 + (zoom - 1.0) * 0.45)
    ctx.translate(-BASE_W / 2, -BASE_H / 2)
    draw_set_far(ctx, set_name, weather)
    ctx.restore()

    # Layer 2: Midground Parallax
    ctx.save()
    ctx.translate(BASE_W / 2 + pan_x * 0.72, BASE_H / 2 + pan_y * 0.72)
    ctx.scale(1.0 + (zoom - 1.0) * 0.75, 1.0 + (zoom - 1.0) * 0.75)
    ctx.translate(-BASE_W / 2, -BASE_H / 2)
    draw_set_mid(ctx, set_name, weather, sign_surfs[sign_key])
    ctx.restore()

    # Layer 3: Foreground Stage (ground -> behind-prop actors -> cart/desk -> front actors)
    ctx.save()
    ctx.translate(BASE_W / 2 + pan_x, BASE_H / 2 + pan_y)
    ctx.scale(zoom, zoom)
    ctx.translate(-BASE_W / 2, -BASE_H / 2)
    draw_set_fore(ctx, set_name, weather, food_type, frame, sign_surfs[sign_key], draw_ground_only=True)
    actors = shot.get("actors", {})
    for cid, a_state in actors.items():
        if cid in char_defs and char_defs[cid].get("role") in ("vendor", "police"):
            draw_character_2d(ctx, char_defs[cid], a_state, frame, viseme_map.get((cid, frame), 0))
    draw_set_fore(ctx, set_name, weather, food_type, frame, sign_surfs[sign_key], draw_props_only=True)
    for cid, a_state in actors.items():
        if cid in char_defs and char_defs[cid].get("role") not in ("vendor", "police"):
            draw_character_2d(ctx, char_defs[cid], a_state, frame, viseme_map.get((cid, frame), 0))
    ctx.restore()

    surf.write_to_png(out_path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Render 2D Hindi cartoon story frames using PyCairo.")
    parser.add_argument("--story", required=True)
    parser.add_argument("--timeline", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--max-frames", type=int, default=0)
    args = parser.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    with open(args.story, "r", encoding="utf-8") as f:
        story = json.load(f)
    with open(args.timeline, "r", encoding="utf-8") as f:
        timeline = json.load(f)

    total_frames = int(timeline["total_frames"])
    if args.max_frames > 0:
        total_frames = min(total_frames, args.max_frames)

    char_defs = story.get("characters", {})
    viseme_map: dict[tuple[str, int], int] = {}
    sign_surfs: dict[str, cairo.ImageSurface] = {}

    for shot in timeline["shots"]:
        s_key = f"{shot['set']}_{shot.get('sign_text', '')}"
        if s_key not in sign_surfs:
            if shot["set"] == "police_station":
                sign_surfs[s_key] = make_sign_surface("ग्राम पुलिस स्टेशन", "#B80000", "#FFFFFF", "#FFE600", 460, 82)
            else:
                sign_surfs[s_key] = make_sign_surface(shot.get("sign_text", "गाँव का ठेला"), "#FFFFFF", "#B80000", "#0D47A1", 420, 74)
        for line in shot["lines"]:
            spk = line["speaker"]
            sf = line["start_frame"]
            for idx, v in enumerate(line["visemes"]):
                viseme_map[(spk, sf + idx)] = v

    hero_rendered = False
    for shot in timeline["shots"]:
        s_start = max(1, int(shot["start_frame"]))
        s_end = min(total_frames, int(shot["end_frame"]))
        if s_start > total_frames:
            break

        if not hero_rendered and shot["set"] == "food_cart_thela":
            render_shot_frame(
                shot, char_defs, s_start, 0.0, viseme_map, sign_surfs,
                args.width, args.height, os.path.join(args.out_dir, "hero_frame.png"), camera_override="hero"
            )
            hero_rendered = True

        span = max(1, s_end - s_start)
        for f in range(s_start, s_end + 1):
            progress = (f - s_start) / float(span)
            render_shot_frame(
                shot, char_defs, f, progress, viseme_map, sign_surfs,
                args.width, args.height, os.path.join(args.out_dir, f"frame_{f:05d}.png")
            )

    print(f"Rendered 2D frames 1..{total_frames} into {args.out_dir}")


if __name__ == "__main__":
    main()
