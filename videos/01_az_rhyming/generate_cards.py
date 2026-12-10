#!/usr/bin/env python3
"""Generate crisp, colorful 1024x1024 (2x supersampled) 2D cartoon A-Z Magic Board cards in Pillow."""

import math
import os
from PIL import Image, ImageDraw, ImageFont

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SS = 2  # 2x supersampling: draw at 2048x2048, downsample to 1024x1024 for razor-sharp anti-aliasing
SIZE = 1024
CANVAS = SIZE * SS
OUTLINE = "#1E293B"
W = 10 * SS  # crisp cartoon ink outline width

CARDS_META = [
    ("A", "APPLE", "#FFF1F2", "#FDA4AF", "#E11D48"),
    ("B", "BALL", "#EFF6FF", "#93C5FD", "#2563EB"),
    ("C", "CAT", "#FFF7ED", "#FDBA74", "#EA580C"),
    ("D", "DRUM", "#FEF2F2", "#FCA5A5", "#DC2626"),
    ("E", "ELEPHANT", "#F0F9FF", "#7DD3FC", "#0284C7"),
    ("F", "FISH", "#ECFEFF", "#67E8F9", "#0891B2"),
    ("G", "GRAPES", "#FAF5FF", "#D8B4FE", "#7E22CE"),
    ("H", "HAT", "#FDF2F8", "#F9A8D4", "#DB2777"),
    ("I", "ICE CREAM", "#FFFBEB", "#FDE68A", "#D97706"),
    ("J", "JET", "#F0F9FF", "#93C5FD", "#1D4ED8"),
    ("K", "KITE", "#FEFCE8", "#FDE047", "#CA8A04"),
    ("L", "LION", "#FFF7ED", "#FDBA74", "#D97706"),
    ("M", "MANGO", "#FEFCE8", "#FCD34D", "#EA580C"),
    ("N", "NEST", "#F7FEE7", "#BEF264", "#65A30D"),
    ("O", "ORANGE", "#FFF7ED", "#FDBA74", "#EA580C"),
    ("P", "PENCIL", "#FEFCE8", "#FDE047", "#CA8A04"),
    ("Q", "QUEEN", "#FAF5FF", "#E9D5FF", "#9333EA"),
    ("R", "ROBOT", "#EFF6FF", "#93C5FD", "#2563EB"),
    ("S", "STAR", "#FEFCE8", "#FDE047", "#D97706"),
    ("T", "TRAIN", "#FEF2F2", "#FCA5A5", "#DC2626"),
    ("U", "UMBRELLA", "#FDF2F8", "#F9A8D4", "#DB2777"),
    ("V", "VIOLIN", "#FFF7ED", "#FDBA74", "#B45309"),
    ("W", "WATERMELON", "#ECFDF5", "#6EE7B7", "#059669"),
    ("X", "XYLOPHONE", "#F5F3FF", "#C4B5FD", "#7C3AED"),
    ("Y", "YO-YO", "#EFF6FF", "#93C5FD", "#2563EB"),
    ("Z", "ZEBRA", "#F8FAFC", "#CBD5E1", "#334155"),
]


def load_font(size: int, weight: int = 700) -> ImageFont.FreeTypeFont:
    fredoka = os.path.join(SCRIPT_DIR, "assets", "fonts", "Fredoka.ttf")
    if os.path.exists(fredoka):
        f = ImageFont.truetype(fredoka, size)
        try:
            f.set_variation_by_axes([weight, 100])
        except Exception:
            pass
        return f
    for fb in (
        os.path.join(SCRIPT_DIR, "assets", "fonts", "Poppins-Bold.ttf"),
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ):
        if os.path.exists(fb):
            return ImageFont.truetype(fb, size)
    return ImageFont.load_default()


def draw_star(d: ImageDraw.ImageDraw, cx: float, cy: float, r_out: float, r_in: float, n: int = 5, fill="#FACC15", outline=OUTLINE, width=W, rot_deg: float = -90.0):
    pts = []
    for i in range(n * 2):
        ang = math.radians(rot_deg + i * (180.0 / n))
        r = r_out if i % 2 == 0 else r_in
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    d.polygon(pts, fill=fill, outline=outline, width=width)


def draw_cute_face(d: ImageDraw.ImageDraw, cx: float, cy: float, eye_dx: float = 55 * SS, eye_r: float = 20 * SS, smile_w: float = 42 * SS, blush: bool = True):
    for sx in (-1, 1):
        ex = cx + sx * eye_dx
        d.ellipse([ex - eye_r, cy - eye_r, ex + eye_r, cy + eye_r], fill="#1E293B")
        hr = eye_r * 0.36
        d.ellipse([ex - eye_r * 0.45, cy - eye_r * 0.55, ex - eye_r * 0.45 + hr * 2, cy - eye_r * 0.55 + hr * 2], fill="#FFFFFF")
        if blush:
            d.ellipse([ex - eye_r * 1.4, cy + eye_r * 0.85, ex + eye_r * 0.6, cy + eye_r * 1.9], fill="#FDA4AF")
    d.arc([cx - smile_w, cy + eye_r * 0.4, cx + smile_w, cy + eye_r * 2.2], start=15, end=165, fill="#1E293B", width=8 * SS)


def draw_card_base(letter: str, word: str, bg_hex: str, border_hex: str, accent_hex: str) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGBA", (CANVAS, CANVAS), bg_hex)
    d = ImageDraw.Draw(img)

    # Radial pastel sunburst wedges
    cx, cy = CANVAS // 2, int(CANVAS * 0.44)
    for i in range(12):
        a0 = i * 30
        d.pieslice([cx - 1200 * SS, cy - 1200 * SS, cx + 1200 * SS, cy + 1200 * SS], start=a0, end=a0 + 15, fill="#FFFFFF66")

    # Soft decorative sparkles
    for sx, sy, sr in [(240 * SS, 220 * SS, 22 * SS), (810 * SS, 240 * SS, 18 * SS), (210 * SS, 670 * SS, 16 * SS), (830 * SS, 660 * SS, 24 * SS)]:
        draw_star(d, sx, sy, sr, sr * 0.42, n=4, fill="#FDE047", outline=border_hex, width=4 * SS, rot_deg=0)

    # Rounded border frame
    d.rounded_rectangle([32 * SS, 32 * SS, CANVAS - 32 * SS, CANVAS - 32 * SS], radius=76 * SS, outline=border_hex, width=22 * SS)
    d.rounded_rectangle([54 * SS, 54 * SS, CANVAS - 54 * SS, CANVAS - 54 * SS], radius=60 * SS, outline="#FFFFFF", width=8 * SS)

    # Top-left letter pill
    badge_x0, badge_y0 = 86 * SS, 82 * SS
    badge_s = 148 * SS
    d.rounded_rectangle([badge_x0, badge_y0, badge_x0 + badge_s, badge_y0 + badge_s], radius=38 * SS, fill=accent_hex, outline="#FFFFFF", width=8 * SS)
    lf = load_font(96 * SS, 700)
    bb = d.textbbox((0, 0), letter, font=lf)
    d.text(
        (badge_x0 + (badge_s - (bb[2] - bb[0])) / 2 - bb[0], badge_y0 + (badge_s - (bb[3] - bb[1])) / 2 - bb[1]),
        letter,
        font=lf,
        fill="#FFFFFF",
    )

    # Bottom word ribbon pill
    wf = load_font(84 * SS if len(word) <= 8 else 72 * SS, 700)
    wbb = d.textbbox((0, 0), word, font=wf)
    tw, th = wbb[2] - wbb[0], wbb[3] - wbb[1]
    pill_w = max(460 * SS, tw + 130 * SS)
    pill_h = 132 * SS
    px0 = (CANVAS - pill_w) // 2
    py0 = CANVAS - 208 * SS
    d.rounded_rectangle([px0 + 6 * SS, py0 + 8 * SS, px0 + pill_w + 6 * SS, py0 + pill_h + 8 * SS], radius=48 * SS, fill="#0F172A40")
    d.rounded_rectangle([px0, py0, px0 + pill_w, py0 + pill_h], radius=48 * SS, fill=accent_hex, outline="#FFFFFF", width=8 * SS)
    d.text((CANVAS / 2 - tw / 2 - wbb[0], py0 + (pill_h - th) / 2 - wbb[1]), word, font=wf, fill="#FFFFFF", stroke_width=4 * SS, stroke_fill="#0F172A")

    return img, d


def draw_illustration(letter: str, d: ImageDraw.ImageDraw) -> None:
    cx, cy = CANVAS // 2, int(CANVAS * 0.44)
    s = SS

    if letter == "A":
        # Glossy red apple with stem, leaf & cute face
        d.chord([cx - 210 * s, cy - 160 * s, cx + 60 * s, cy + 210 * s], 0, 360, fill="#EF4444", outline=OUTLINE, width=W)
        d.ellipse([cx - 215 * s, cy - 150 * s, cx + 40 * s, cy + 205 * s], fill="#EF4444", outline=OUTLINE, width=W)
        d.ellipse([cx - 40 * s, cy - 150 * s, cx + 215 * s, cy + 205 * s], fill="#EF4444", outline=OUTLINE, width=W)
        d.ellipse([cx - 170 * s, cy - 135 * s, cx + 170 * s, cy + 195 * s], fill="#EF4444")
        # Shine highlight
        d.ellipse([cx - 145 * s, cy - 105 * s, cx - 75 * s, cy - 15 * s], fill="#FCA5A5")
        # Stem & Leaf
        d.rounded_rectangle([cx - 16 * s, cy - 235 * s, cx + 16 * s, cy - 130 * s], radius=10 * s, fill="#78350F", outline=OUTLINE, width=W)
        d.polygon([(cx + 12 * s, cy - 185 * s), (cx + 125 * s, cy - 245 * s), (cx + 150 * s, cy - 165 * s), (cx + 55 * s, cy - 135 * s)], fill="#22C55E", outline=OUTLINE, width=W)
        draw_cute_face(d, cx, cy + 20 * s)

    elif letter == "B":
        # Colorful striped beach ball
        r = 220 * s
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill="#FACC15", outline=OUTLINE, width=W)
        d.pieslice([cx - r, cy - r, cx + r, cy + r], -35, 35, fill="#EF4444", outline=OUTLINE, width=W)
        d.pieslice([cx - r, cy - r, cx + r, cy + r], 145, 215, fill="#3B82F6", outline=OUTLINE, width=W)
        d.pieslice([cx - r, cy - r, cx + r, cy + r], 35, 145, fill="#22C55E", outline=OUTLINE, width=W)
        d.ellipse([cx - 48 * s, cy - 48 * s, cx + 48 * s, cy + 48 * s], fill="#FFFFFF", outline=OUTLINE, width=W)
        d.ellipse([cx - 130 * s, cy - 140 * s, cx - 55 * s, cy - 75 * s], fill="#FFFFFFBB")

    elif letter == "C":
        # Cute orange tabby kitten
        d.arc([cx + 70 * s, cy + 10 * s, cx + 245 * s, cy + 190 * s], -40, 140, fill="#F97316", width=36 * s)
        d.ellipse([cx - 135 * s, cy + 30 * s, cx + 135 * s, cy + 215 * s], fill="#FB923C", outline=OUTLINE, width=W)
        # Ears
        d.polygon([(cx - 165 * s, cy - 55 * s), (cx - 145 * s, cy - 235 * s), (cx - 35 * s, cy - 145 * s)], fill="#FB923C", outline=OUTLINE, width=W)
        d.polygon([(cx + 165 * s, cy - 55 * s), (cx + 145 * s, cy - 235 * s), (cx + 35 * s, cy - 145 * s)], fill="#FB923C", outline=OUTLINE, width=W)
        d.polygon([(cx - 140 * s, cy - 85 * s), (cx - 130 * s, cy - 195 * s), (cx - 60 * s, cy - 135 * s)], fill="#FDA4AF")
        d.polygon([(cx + 140 * s, cy - 85 * s), (cx + 130 * s, cy - 195 * s), (cx + 60 * s, cy - 135 * s)], fill="#FDA4AF")
        # Head
        d.ellipse([cx - 175 * s, cy - 165 * s, cx + 175 * s, cy + 105 * s], fill="#FDBA74", outline=OUTLINE, width=W)
        draw_cute_face(d, cx, cy - 35 * s, eye_dx=68 * s, eye_r=22 * s)
        d.polygon([(cx - 16 * s, cy - 15 * s), (cx + 16 * s, cy - 15 * s), (cx, cy + 5 * s)], fill="#F43F5E")
        for wy in (-20 * s, 5 * s):
            d.line([(cx - 210 * s, cy + wy), (cx - 110 * s, cy + wy + 8 * s)], fill=OUTLINE, width=6 * s)
            d.line([(cx + 110 * s, cy + wy + 8 * s), (cx + 210 * s, cy + wy)], fill=OUTLINE, width=6 * s)
        # Collar & gold bell
        d.rounded_rectangle([cx - 90 * s, cy + 75 * s, cx + 90 * s, cy + 108 * s], radius=14 * s, fill="#EF4444", outline=OUTLINE, width=W)
        d.ellipse([cx - 24 * s, cy + 94 * s, cx + 24 * s, cy + 142 * s], fill="#FACC15", outline=OUTLINE, width=W)

    elif letter == "D":
        # Bright marching drum & drumsticks
        d.ellipse([cx - 210 * s, cy + 75 * s, cx + 210 * s, cy + 195 * s], fill="#B91C1C", outline=OUTLINE, width=W)
        d.rectangle([cx - 210 * s, cy - 75 * s, cx + 210 * s, cy + 135 * s], fill="#EF4444", outline=OUTLINE, width=W)
        # Zigzag trim
        pts = []
        for i in range(7):
            px = cx - 205 * s + i * (410 * s / 6)
            py = cy + (115 * s if i % 2 == 0 else -45 * s)
            pts.append((px, py))
        d.line(pts, fill="#FDE047", width=16 * s)
        d.ellipse([cx - 215 * s, cy - 140 * s, cx + 215 * s, cy - 10 * s], fill="#FEF3C7", outline=OUTLINE, width=W)
        d.ellipse([cx - 180 * s, cy - 120 * s, cx + 180 * s, cy - 30 * s], fill="#FFFBEB", outline="#F59E0B", width=6 * s)
        # Drumsticks
        d.line([(cx - 190 * s, cy - 220 * s), (cx + 45 * s, cy - 80 * s)], fill="#D97706", width=18 * s)
        d.line([(cx + 190 * s, cy - 220 * s), (cx - 45 * s, cy - 80 * s)], fill="#D97706", width=18 * s)
        d.ellipse([cx + 24 * s, cy - 100 * s, cx + 68 * s, cy - 56 * s], fill="#FDE047", outline=OUTLINE, width=W)
        d.ellipse([cx - 68 * s, cy - 100 * s, cx - 24 * s, cy - 56 * s], fill="#FDE047", outline=OUTLINE, width=W)

    elif letter == "E":
        # Cute baby sky-blue elephant
        d.ellipse([cx - 255 * s, cy - 150 * s, cx - 55 * s, cy + 95 * s], fill="#7DD3FC", outline=OUTLINE, width=W)
        d.ellipse([cx + 55 * s, cy - 150 * s, cx + 255 * s, cy + 95 * s], fill="#7DD3FC", outline=OUTLINE, width=W)
        d.ellipse([cx - 220 * s, cy - 110 * s, cx - 95 * s, cy + 55 * s], fill="#FBCFE8")
        d.ellipse([cx + 95 * s, cy - 110 * s, cx + 220 * s, cy + 55 * s], fill="#FBCFE8")
        d.ellipse([cx - 135 * s, cy + 40 * s, cx + 135 * s, cy + 215 * s], fill="#38BDF8", outline=OUTLINE, width=W)
        d.ellipse([cx - 155 * s, cy - 170 * s, cx + 155 * s, cy + 100 * s], fill="#7DD3FC", outline=OUTLINE, width=W)
        draw_cute_face(d, cx, cy - 45 * s, eye_dx=64 * s, eye_r=20 * s, blush=True)
        # Curved trunk
        d.rounded_rectangle([cx - 34 * s, cy - 15 * s, cx + 34 * s, cy + 145 * s], radius=30 * s, fill="#38BDF8", outline=OUTLINE, width=W)
        d.ellipse([cx + 5 * s, cy + 95 * s, cx + 95 * s, cy + 155 * s], fill="#38BDF8", outline=OUTLINE, width=W)

    elif letter == "F":
        # Clownfish in water bubbles
        for bx, by, br in [(cx - 190 * s, cy - 140 * s, 26 * s), (cx + 185 * s, cy - 155 * s, 32 * s), (cx + 215 * s, cy - 65 * s, 18 * s)]:
            d.ellipse([bx - br, by - br, bx + br, by + br], fill="#E0F2FE", outline="#0284C7", width=6 * s)
        d.polygon([(cx + 115 * s, cy), (cx + 245 * s, cy - 105 * s), (cx + 245 * s, cy + 105 * s)], fill="#FB923C", outline=OUTLINE, width=W)
        d.ellipse([cx - 205 * s, cy - 130 * s, cx + 155 * s, cy + 130 * s], fill="#F97316", outline=OUTLINE, width=W)
        # White clownfish stripes
        d.rounded_rectangle([cx - 75 * s, cy - 115 * s, cx - 20 * s, cy + 115 * s], radius=24 * s, fill="#FFFFFF", outline=OUTLINE, width=W)
        d.rounded_rectangle([cx + 45 * s, cy - 95 * s, cx + 92 * s, cy + 95 * s], radius=20 * s, fill="#FFFFFF", outline=OUTLINE, width=W)
        d.ellipse([cx - 155 * s, cy - 55 * s, cx - 105 * s, cy - 5 * s], fill="#1E293B")
        d.ellipse([cx - 145 * s, cy - 48 * s, cx - 125 * s, cy - 28 * s], fill="#FFFFFF")
        d.arc([cx - 180 * s, cy + 5 * s, cx - 105 * s, cy + 65 * s], 10, 160, fill=OUTLINE, width=8 * s)

    elif letter == "G":
        # Lush purple grape cluster
        d.rounded_rectangle([cx - 14 * s, cy - 245 * s, cx + 14 * s, cy - 125 * s], radius=10 * s, fill="#65A30D", outline=OUTLINE, width=W)
        d.polygon([(cx + 10 * s, cy - 205 * s), (cx + 130 * s, cy - 250 * s), (cx + 140 * s, cy - 165 * s)], fill="#22C55E", outline=OUTLINE, width=W)
        positions = [
            (-90, -100), (0, -105), (90, -100),
            (-125, -20), (-42, -20), (42, -20), (125, -20),
            (-82, 65), (0, 65), (82, 65),
            (-42, 145), (42, 145),
            (0, 210),
        ]
        gr = 54 * s
        for gx, gy in positions:
            px, py = cx + gx * s, cy + gy * s
            d.ellipse([px - gr, py - gr, px + gr, py + gr], fill="#9333EA", outline=OUTLINE, width=W)
            d.ellipse([px - gr * 0.55, py - gr * 0.65, px - gr * 0.15, py - gr * 0.25], fill="#E9D5FF")

    elif letter == "H":
        # Cute pink sun hat with yellow ribbon & flower
        d.ellipse([cx - 260 * s, cy + 25 * s, cx + 260 * s, cy + 165 * s], fill="#F472B6", outline=OUTLINE, width=W)
        d.chord([cx - 165 * s, cy - 180 * s, cx + 165 * s, cy + 120 * s], 180, 360, fill="#EC4899", outline=OUTLINE, width=W)
        d.rounded_rectangle([cx - 168 * s, cy + 10 * s, cx + 168 * s, cy + 65 * s], radius=22 * s, fill="#FACC15", outline=OUTLINE, width=W)
        # Flower accent
        fx, fy = cx + 125 * s, cy + 25 * s
        for a in range(0, 360, 72):
            ang = math.radians(a)
            d.ellipse([fx + 28 * s * math.cos(ang) - 24 * s, fy + 28 * s * math.sin(ang) - 24 * s, fx + 28 * s * math.cos(ang) + 24 * s, fy + 28 * s * math.sin(ang) + 24 * s], fill="#FFFFFF", outline=OUTLINE, width=6 * s)
        d.ellipse([fx - 20 * s, fy - 20 * s, fx + 20 * s, fy + 20 * s], fill="#FACC15", outline=OUTLINE, width=6 * s)

    elif letter == "I":
        # Double-scoop waffle cone with cherry & sprinkles
        d.polygon([(cx - 115 * s, cy + 10 * s), (cx + 115 * s, cy + 10 * s), (cx, cy + 260 * s)], fill="#F59E0B", outline=OUTLINE, width=W)
        d.line([(cx - 55 * s, cy + 20 * s), (cx + 45 * s, cy + 160 * s)], fill="#B45309", width=6 * s)
        d.line([(cx + 55 * s, cy + 20 * s), (cx - 45 * s, cy + 160 * s)], fill="#B45309", width=6 * s)
        d.ellipse([cx - 135 * s, cy - 115 * s, cx + 135 * s, cy + 65 * s], fill="#F472B6", outline=OUTLINE, width=W)
        d.ellipse([cx - 115 * s, cy - 215 * s, cx + 115 * s, cy - 55 * s], fill="#6EE7B7", outline=OUTLINE, width=W)
        # Cherry
        d.ellipse([cx - 36 * s, cy - 265 * s, cx + 36 * s, cy - 193 * s], fill="#EF4444", outline=OUTLINE, width=W)
        d.arc([cx - 10 * s, cy - 300 * s, cx + 65 * s, cy - 220 * s], 160, 290, fill="#15803D", width=7 * s)
        for sx, sy, col in [(-60, -145, "#FACC15"), (35, -165, "#EF4444"), (-25, -45, "#3B82F6"), (65, -25, "#FFFFFF")]:
            d.rounded_rectangle([cx + sx * s, cy + sy * s, cx + (sx + 26) * s, cy + (sy + 12) * s], radius=6 * s, fill=col)

    elif letter == "J":
        # Red cartoon toy jet with puffy clouds
        for clx, cly in [(cx - 180 * s, cy + 95 * s), (cx - 125 * s, cy + 110 * s)]:
            d.ellipse([clx - 48 * s, cly - 35 * s, clx + 48 * s, cly + 35 * s], fill="#FFFFFF", outline="#93C5FD", width=5 * s)
        d.polygon([(cx - 40 * s, cy - 10 * s), (cx - 140 * s, cy - 175 * s), (cx + 45 * s, cy - 20 * s)], fill="#F8FAFC", outline=OUTLINE, width=W)
        d.polygon([(cx - 40 * s, cy + 20 * s), (cx - 140 * s, cy + 185 * s), (cx + 45 * s, cy + 30 * s)], fill="#F8FAFC", outline=OUTLINE, width=W)
        d.polygon([(cx - 210 * s, cy - 30 * s), (cx - 245 * s, cy - 145 * s), (cx - 120 * s, cy - 35 * s)], fill="#EF4444", outline=OUTLINE, width=W)
        d.ellipse([cx - 220 * s, cy - 68 * s, cx + 225 * s, cy + 68 * s], fill="#EF4444", outline=OUTLINE, width=W)
        d.ellipse([cx + 25 * s, cy - 58 * s, cx + 150 * s, cy + 12 * s], fill="#38BDF8", outline=OUTLINE, width=W)
        d.ellipse([cx + 55 * s, cy - 45 * s, cx + 115 * s, cy - 15 * s], fill="#E0F2FE")

    elif letter == "K":
        # Rainbow diamond kite with ribbon bows
        d.arc([cx - 10 * s, cy + 90 * s, cx + 165 * s, cy + 275 * s], -40, 150, fill=OUTLINE, width=7 * s)
        d.polygon([(cx, cy - 230 * s), (cx + 185 * s, cy - 45 * s), (cx, cy + 145 * s), (cx - 185 * s, cy - 45 * s)], fill="#EF4444", outline=OUTLINE, width=W)
        d.polygon([(cx, cy - 230 * s), (cx + 185 * s, cy - 45 * s), (cx, cy - 45 * s)], fill="#FACC15", outline=OUTLINE, width=W)
        d.polygon([(cx, cy - 45 * s), (cx + 185 * s, cy - 45 * s), (cx, cy + 145 * s)], fill="#3B82F6", outline=OUTLINE, width=W)
        d.polygon([(cx - 185 * s, cy - 45 * s), (cx, cy - 45 * s), (cx, cy + 145 * s)], fill="#22C55E", outline=OUTLINE, width=W)
        d.line([(cx, cy - 230 * s), (cx, cy + 145 * s)], fill=OUTLINE, width=7 * s)
        d.line([(cx - 185 * s, cy - 45 * s), (cx + 185 * s, cy - 45 * s)], fill=OUTLINE, width=7 * s)
        for bx, by, col in [(cx + 85 * s, cy + 185 * s, "#F472B6"), (cx + 135 * s, cy + 235 * s, "#FACC15")]:
            d.polygon([(bx - 28 * s, by - 18 * s), (bx + 28 * s, by + 18 * s), (bx + 28 * s, by - 18 * s), (bx - 28 * s, by + 18 * s)], fill=col, outline=OUTLINE, width=5 * s)

    elif letter == "L":
        # Friendly golden lion cub
        for i in range(12):
            ang = math.radians(i * 30)
            mx = cx + 165 * s * math.cos(ang)
            my = cy - 25 * s + 165 * s * math.sin(ang)
            d.ellipse([mx - 70 * s, my - 70 * s, mx + 70 * s, my + 70 * s], fill="#EA580C", outline=OUTLINE, width=W)
        d.ellipse([cx - 170 * s, cy - 195 * s, cx + 170 * s, cy + 145 * s], fill="#EA580C")
        d.ellipse([cx - 130 * s, cy - 155 * s, cx + 130 * s, cy + 105 * s], fill="#FACC15", outline=OUTLINE, width=W)
        draw_cute_face(d, cx, cy - 35 * s, eye_dx=54 * s, eye_r=19 * s)
        d.polygon([(cx - 18 * s, cy - 5 * s), (cx + 18 * s, cy - 5 * s), (cx, cy + 18 * s)], fill="#78350F")

    elif letter == "M":
        # Ripe golden-orange tropical mango
        d.polygon([(cx + 10 * s, cy - 210 * s), (cx + 145 * s, cy - 250 * s), (cx + 150 * s, cy - 160 * s), (cx + 50 * s, cy - 145 * s)], fill="#22C55E", outline=OUTLINE, width=W)
        d.ellipse([cx - 155 * s, cy - 175 * s, cx + 165 * s, cy + 195 * s], fill="#FBBF24", outline=OUTLINE, width=W)
        d.pieslice([cx - 155 * s, cy - 175 * s, cx + 165 * s, cy + 195 * s], 190, 320, fill="#F97316")
        d.ellipse([cx - 155 * s, cy - 175 * s, cx + 165 * s, cy + 195 * s], outline=OUTLINE, width=W)
        d.ellipse([cx - 105 * s, cy - 110 * s, cx - 45 * s, cy - 15 * s], fill="#FEF08A")

    elif letter == "N":
        # Woven brown twig nest with 3 pastel speckled eggs
        for ex, ey, ecol in [(cx - 75 * s, cy - 45 * s, "#93C5FD"), (cx + 75 * s, cy - 45 * s, "#FBCFE8"), (cx, cy - 70 * s, "#A7F3D0")]:
            d.ellipse([ex - 52 * s, ey - 72 * s, ex + 52 * s, ey + 68 * s], fill=ecol, outline=OUTLINE, width=W)
        d.chord([cx - 220 * s, cy - 40 * s, cx + 220 * s, cy + 185 * s], 0, 180, fill="#92400E", outline=OUTLINE, width=W)
        d.ellipse([cx - 220 * s, cy - 45 * s, cx + 220 * s, cy + 45 * s], fill="#B45309", outline=OUTLINE, width=W)
        for ty in (10 * s, 50 * s, 90 * s):
            d.line([(cx - 180 * s, cy + ty), (cx + 180 * s, cy + ty + 18 * s)], fill="#78350F", width=10 * s)

    elif letter == "O":
        # Bright juicy orange + slice
        d.ellipse([cx - 195 * s, cy - 165 * s, cx + 155 * s, cy + 185 * s], fill="#F97316", outline=OUTLINE, width=W)
        d.ellipse([cx - 135 * s, cy - 115 * s, cx - 65 * s, cy - 35 * s], fill="#FDBA74")
        d.polygon([(cx - 15 * s, cy - 165 * s), (cx + 100 * s, cy - 245 * s), (cx + 125 * s, cy - 155 * s)], fill="#22C55E", outline=OUTLINE, width=W)
        # Citrus wedge in front
        d.pieslice([cx + 15 * s, cy + 10 * s, cx + 255 * s, cy + 250 * s], 0, 180, fill="#FB923C", outline=OUTLINE, width=W)
        d.pieslice([cx + 35 * s, cy + 28 * s, cx + 235 * s, cy + 228 * s], 5, 175, fill="#FEF08A")

    elif letter == "P":
        # Cheerful yellow cartoon pencil tilted diagonally
        d.polygon([(cx - 165 * s, cy + 115 * s), (cx + 85 * s, cy - 135 * s), (cx + 155 * s, cy - 65 * s), (cx - 95 * s, cy + 185 * s)], fill="#FACC15", outline=OUTLINE, width=W)
        # Pink eraser & silver band
        d.polygon([(cx + 85 * s, cy - 135 * s), (cx + 145 * s, cy - 195 * s), (cx + 215 * s, cy - 125 * s), (cx + 155 * s, cy - 65 * s)], fill="#F472B6", outline=OUTLINE, width=W)
        d.polygon([(cx + 65 * s, cy - 115 * s), (cx + 105 * s, cy - 155 * s), (cx + 175 * s, cy - 85 * s), (cx + 135 * s, cy - 45 * s)], fill="#CBD5E1", outline=OUTLINE, width=W)
        # Sharpened tip
        d.polygon([(cx - 165 * s, cy + 115 * s), (cx - 95 * s, cy + 185 * s), (cx - 210 * s, cy + 230 * s)], fill="#FDE68A", outline=OUTLINE, width=W)
        d.polygon([(cx - 185 * s, cy + 170 * s), (cx - 145 * s, cy + 205 * s), (cx - 210 * s, cy + 230 * s)], fill="#1E293B")

    elif letter == "Q":
        # Royal sparkling golden crown with gems
        pts = [
            (cx - 205 * s, cy + 125 * s),
            (cx - 230 * s, cy - 95 * s),
            (cx - 105 * s, cy + 5 * s),
            (cx, cy - 165 * s),
            (cx + 105 * s, cy + 5 * s),
            (cx + 230 * s, cy - 95 * s),
            (cx + 205 * s, cy + 125 * s),
        ]
        d.polygon(pts, fill="#FACC15", outline=OUTLINE, width=W)
        d.rounded_rectangle([cx - 215 * s, cy + 85 * s, cx + 215 * s, cy + 155 * s], radius=24 * s, fill="#EAB308", outline=OUTLINE, width=W)
        for jx, jy, jcol in [(cx, cy - 15 * s, "#EF4444"), (cx - 115 * s, cy + 35 * s, "#3B82F6"), (cx + 115 * s, cy + 35 * s, "#22C55E")]:
            d.ellipse([jx - 28 * s, jy - 28 * s, jx + 28 * s, jy + 28 * s], fill=jcol, outline="#FFFFFF", width=5 * s)
        for tx, ty in [(cx - 230 * s, cy - 105 * s), (cx, cy - 175 * s), (cx + 230 * s, cy - 105 * s)]:
            d.ellipse([tx - 22 * s, ty - 22 * s, tx + 22 * s, ty + 22 * s], fill="#FDE047", outline=OUTLINE, width=W)

    elif letter == "R":
        # Friendly sky-blue cartoon robot
        d.line([(cx, cy - 185 * s), (cx, cy - 255 * s)], fill=OUTLINE, width=10 * s)
        d.ellipse([cx - 24 * s, cy - 285 * s, cx + 24 * s, cy - 237 * s], fill="#EF4444", outline=OUTLINE, width=W)
        d.rounded_rectangle([cx - 140 * s, cy - 190 * s, cx + 140 * s, cy - 15 * s], radius=38 * s, fill="#60A5FA", outline=OUTLINE, width=W)
        for ex in (-58 * s, 58 * s):
            d.ellipse([cx + ex - 28 * s, cy - 135 * s, cx + ex + 28 * s, cy - 79 * s], fill="#FDE047", outline=OUTLINE, width=W)
        d.rounded_rectangle([cx - 65 * s, cy - 62 * s, cx + 65 * s, cy - 35 * s], radius=12 * s, fill="#FFFFFF", outline=OUTLINE, width=6 * s)
        d.rounded_rectangle([cx - 160 * s, cy + 5 * s, cx + 160 * s, cy + 205 * s], radius=36 * s, fill="#3B82F6", outline=OUTLINE, width=W)
        d.rounded_rectangle([cx - 95 * s, cy + 45 * s, cx + 95 * s, cy + 155 * s], radius=22 * s, fill="#DBEAFE", outline=OUTLINE, width=6 * s)
        d.ellipse([cx - 28 * s, cy + 72 * s, cx + 28 * s, cy + 128 * s], fill="#EF4444")

    elif letter == "S":
        # Radiant golden smiling star
        draw_star(d, cx, cy, 235 * s, 108 * s, n=5, fill="#FACC15", outline=OUTLINE, width=W)
        draw_cute_face(d, cx, cy + 5 * s, eye_dx=48 * s, eye_r=17 * s, smile_w=34 * s)

    elif letter == "T":
        # Cheerful red-blue-yellow locomotive toy train
        d.ellipse([cx + 95 * s, cy - 235 * s, cx + 155 * s, cy - 175 * s], fill="#FFFFFF", outline="#CBD5E1", width=5 * s)
        d.ellipse([cx + 145 * s, cy - 275 * s, cx + 225 * s, cy - 205 * s], fill="#FFFFFF", outline="#CBD5E1", width=5 * s)
        d.rounded_rectangle([cx + 75 * s, cy - 165 * s, cx + 135 * s, cy - 60 * s], radius=12 * s, fill="#1E293B", outline=OUTLINE, width=W)
        d.rounded_rectangle([cx - 195 * s, cy - 155 * s, cx - 35 * s, cy + 105 * s], radius=22 * s, fill="#3B82F6", outline=OUTLINE, width=W)
        d.rounded_rectangle([cx - 160 * s, cy - 120 * s, cx - 70 * s, cy - 35 * s], radius=14 * s, fill="#E0F2FE", outline=OUTLINE, width=6 * s)
        d.rounded_rectangle([cx - 45 * s, cy - 75 * s, cx + 185 * s, cy + 105 * s], radius=28 * s, fill="#EF4444", outline=OUTLINE, width=W)
        d.rounded_rectangle([cx - 210 * s, cy + 85 * s, cx + 215 * s, cy + 135 * s], radius=16 * s, fill="#FACC15", outline=OUTLINE, width=W)
        for wx, wr in [(cx - 120 * s, 56 * s), (cx + 15 * s, 44 * s), (cx + 130 * s, 44 * s)]:
            d.ellipse([wx - wr, cy + 135 * s - wr, wx + wr, cy + 135 * s + wr], fill="#1E293B", outline="#FACC15", width=8 * s)

    elif letter == "U":
        # Rainbow dome umbrella
        d.line([(cx, cy - 220 * s), (cx, cy + 165 * s)], fill="#F59E0B", width=16 * s)
        d.arc([cx, cy + 115 * s, cx + 85 * s, cy + 205 * s], 0, 180, fill="#F59E0B", width=16 * s)
        d.chord([cx - 235 * s, cy - 195 * s, cx + 235 * s, cy + 175 * s], 180, 360, fill="#EF4444", outline=OUTLINE, width=W)
        d.chord([cx - 160 * s, cy - 195 * s, cx + 160 * s, cy + 175 * s], 180, 360, fill="#FACC15", outline=OUTLINE, width=W)
        d.chord([cx - 80 * s, cy - 195 * s, cx + 80 * s, cy + 175 * s], 180, 360, fill="#38BDF8", outline=OUTLINE, width=W)

    elif letter == "V":
        # Warm amber violin & bow
        d.rounded_rectangle([cx - 18 * s, cy - 255 * s, cx + 18 * s, cy - 55 * s], radius=10 * s, fill="#78350F", outline=OUTLINE, width=W)
        d.ellipse([cx - 115 * s, cy - 95 * s, cx + 115 * s, cy + 65 * s], fill="#D97706", outline=OUTLINE, width=W)
        d.ellipse([cx - 145 * s, cy + 15 * s, cx + 145 * s, cy + 215 * s], fill="#D97706", outline=OUTLINE, width=W)
        d.ellipse([cx - 105 * s, cy - 60 * s, cx + 105 * s, cy + 185 * s], fill="#F59E0B")
        d.rounded_rectangle([cx - 28 * s, cy + 105 * s, cx + 28 * s, cy + 165 * s], radius=10 * s, fill="#451A03")
        d.line([(cx - 175 * s, cy + 135 * s), (cx + 185 * s, cy - 145 * s)], fill="#78350F", width=12 * s)

    elif letter == "W":
        # Juicy triangular/half-moon watermelon slice centered cleanly
        wy = cy + 20 * s
        d.chord([cx - 240 * s, wy - 190 * s, cx + 240 * s, wy + 170 * s], 0, 180, fill="#16A34A", outline=OUTLINE, width=W)
        d.chord([cx - 214 * s, wy - 178 * s, cx + 214 * s, wy + 145 * s], 0, 180, fill="#ECFDF5")
        d.chord([cx - 194 * s, wy - 166 * s, cx + 194 * s, wy + 125 * s], 0, 180, fill="#EF4444", outline=OUTLINE, width=6 * s)
        d.line([(cx - 240 * s, wy - 10 * s), (cx + 240 * s, wy - 10 * s)], fill=OUTLINE, width=W)
        for sx, sy in [(-95, 32), (-38, 68), (38, 68), (95, 32), (0, 22)]:
            d.ellipse([cx + sx * s - 10 * s, wy + sy * s - 16 * s, cx + sx * s + 10 * s, wy + sy * s + 16 * s], fill="#1E293B")

    elif letter == "X":
        # Rainbow xylophone with 6 colorful bars + mallets
        d.polygon([(cx - 230 * s, cy - 110 * s), (cx + 230 * s, cy - 75 * s), (cx + 230 * s, cy + 85 * s), (cx - 230 * s, cy + 120 * s)], fill="#B45309", outline=OUTLINE, width=W)
        cols = ["#EF4444", "#F97316", "#FACC15", "#22C55E", "#3B82F6", "#A855F7"]
        for i, col in enumerate(cols):
            bx = cx - 185 * s + i * 74 * s
            bh = 135 * s - i * 11 * s
            d.rounded_rectangle([bx - 26 * s, cy - bh, bx + 26 * s, cy + bh], radius=16 * s, fill=col, outline=OUTLINE, width=6 * s)
        d.line([(cx - 170 * s, cy + 205 * s), (cx - 45 * s, cy + 25 * s)], fill="#78350F", width=12 * s)
        d.ellipse([cx - 65 * s, cy + 5 * s, cx - 25 * s, cy + 45 * s], fill="#EF4444", outline=OUTLINE, width=6 * s)

    elif letter == "Y":
        # Spinning yellow & blue yo-yo with string
        d.arc([cx - 10 * s, cy - 265 * s, cx + 175 * s, cy - 25 * s], 90, 270, fill=OUTLINE, width=7 * s)
        d.ellipse([cx - 145 * s, cy - 115 * s, cx + 165 * s, cy + 195 * s], fill="#3B82F6", outline=OUTLINE, width=W)
        d.ellipse([cx - 165 * s, cy - 135 * s, cx + 145 * s, cy + 175 * s], fill="#FACC15", outline=OUTLINE, width=W)
        draw_star(d, cx - 10 * s, cy + 20 * s, 90 * s, 42 * s, n=5, fill="#EF4444", outline=OUTLINE, width=6 * s)

    elif letter == "Z":
        # Cute smiling black-and-white zebra foal
        # Legs + hooves
        for lx in (cx - 65 * s, cx + 25 * s, cx + 95 * s, cx + 150 * s):
            d.rounded_rectangle([lx - 18 * s, cy + 75 * s, lx + 18 * s, cy + 205 * s], radius=12 * s, fill="#FFFFFF", outline=OUTLINE, width=W)
            d.rounded_rectangle([lx - 18 * s, cy + 170 * s, lx + 18 * s, cy + 205 * s], radius=8 * s, fill="#1E293B", outline=OUTLINE, width=W)
        # Body + stripes
        d.ellipse([cx - 75 * s, cy - 10 * s, cx + 185 * s, cy + 145 * s], fill="#FFFFFF", outline=OUTLINE, width=W)
        for bx in (cx + 15 * s, cx + 75 * s, cx + 130 * s):
            d.rounded_rectangle([bx - 12 * s, cy + 10 * s, bx + 12 * s, cy + 95 * s], radius=8 * s, fill="#1E293B")
        # Neck + spiky zebra mane
        d.polygon([(cx - 120 * s, cy - 75 * s), (cx - 10 * s, cy - 120 * s), (cx + 25 * s, cy + 55 * s), (cx - 75 * s, cy + 65 * s)], fill="#FFFFFF", outline=OUTLINE, width=W)
        for mx, my in [(-25, -135), (0, -95), (20, -55)]:
            d.polygon([(cx + mx * s, cy + my * s), (cx + (mx + 50) * s, cy + (my - 25) * s), (cx + (mx + 25) * s, cy + (my + 25) * s)], fill="#1E293B")
        # Ears
        d.polygon([(cx - 135 * s, cy - 125 * s), (cx - 125 * s, cy - 220 * s), (cx - 65 * s, cy - 155 * s)], fill="#FFFFFF", outline=OUTLINE, width=W)
        d.polygon([(cx - 45 * s, cy - 140 * s), (cx - 15 * s, cy - 225 * s), (cx + 20 * s, cy - 140 * s)], fill="#FFFFFF", outline=OUTLINE, width=W)
        # Zebra head & gray muzzle
        d.ellipse([cx - 165 * s, cy - 165 * s, cx + 35 * s, cy + 25 * s], fill="#FFFFFF", outline=OUTLINE, width=W)
        d.rounded_rectangle([cx - 135 * s, cy - 125 * s, cx - 75 * s, cy - 107 * s], radius=6 * s, fill="#1E293B")
        d.rounded_rectangle([cx - 55 * s, cy - 125 * s, cx + 5 * s, cy - 107 * s], radius=6 * s, fill="#1E293B")
        d.ellipse([cx - 195 * s, cy - 55 * s, cx - 25 * s, cy + 65 * s], fill="#CBD5E1", outline=OUTLINE, width=W)
        d.ellipse([cx - 145 * s, cy - 15 * s, cx - 125 * s, cy + 5 * s], fill="#1E293B")
        d.ellipse([cx - 95 * s, cy - 15 * s, cx - 75 * s, cy + 5 * s], fill="#1E293B")
        d.arc([cx - 140 * s, cy + 5 * s, cx - 70 * s, cy + 45 * s], 10, 170, fill="#1E293B", width=7 * s)
        # Eye
        d.ellipse([cx - 105 * s, cy - 95 * s, cx - 65 * s, cy - 55 * s], fill="#1E293B")
        d.ellipse([cx - 97 * s, cy - 88 * s, cx - 80 * s, cy - 71 * s], fill="#FFFFFF")


def generate_az_welcome_card(out_dir: str) -> str:
    img, d = draw_card_base("★", "A TO Z!", "#EFF6FF", "#93C5FD", "#2563EB")
    cx, cy = CANVAS // 2, int(CANVAS * 0.43)
    s = SS
    cols = ["#EF4444", "#F97316", "#FACC15", "#22C55E", "#3B82F6", "#A855F7"]
    for i, c in enumerate(cols):
        r = 265 * s - i * 26 * s
        d.arc([cx - r, cy - r + 80 * s, cx + r, cy + r + 80 * s], 180, 360, fill=c, width=22 * s)
    f_big = load_font(156 * s, 700)
    bb = d.textbbox((0, 0), "A–Z", font=f_big)
    d.text((cx - (bb[2] - bb[0]) / 2 - bb[0], cy - 25 * s), "A–Z", font=f_big, fill="#FACC15", stroke_width=10 * s, stroke_fill=OUTLINE)
    out_path = os.path.join(out_dir, "card_AZ.png")
    img.resize((SIZE, SIZE), Image.Resampling.LANCZOS).save(out_path)
    return out_path


def generate_polka_texture(out_dir: str | None = None) -> str:
    if out_dir is None:
        out_dir = os.path.join(SCRIPT_DIR, "assets", "textures")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "mia_polka_tex.png")
    size = 1024
    img = Image.new("RGB", (size, size), "#F07AA5")
    d = ImageDraw.Draw(img)
    cols, rows = 10, 6
    dx, dy, r = size / cols, size / rows, 22
    for row in range(-1, rows + 2):
        for col_i in range(-1, cols + 2):
            cx = (col_i + (0.5 if row % 2 else 0.0)) * dx
            cy = row * dy + dy * 0.5
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill="#FFFFFF")
    img.save(path)
    return path


def generate_all_cards(out_dir: str | None = None) -> list[str]:
    if out_dir is None:
        out_dir = os.path.join(SCRIPT_DIR, "assets", "cards")
    os.makedirs(out_dir, exist_ok=True)
    paths = [generate_az_welcome_card(out_dir)]
    for letter, word, bg, border, accent in CARDS_META:
        img, d = draw_card_base(letter, word, bg, border, accent)
        draw_illustration(letter, d)
        out_path = os.path.join(out_dir, f"card_{letter}.png")
        img.resize((SIZE, SIZE), Image.Resampling.LANCZOS).save(out_path)
        paths.append(out_path)
    return paths


if __name__ == "__main__":
    generate_polka_texture()
    generated = generate_all_cards()
    print(f"Generated {len(generated)} crisp 1024x1024 Magic Board cards in assets/cards/")
