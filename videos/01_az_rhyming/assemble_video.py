#!/usr/bin/env python3
"""Burn two-tier rainbow bubble captions & top-right letter badge via Pillow + ffmpeg, concat chunks, verify with ffprobe."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import math
import os
import subprocess
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
W, H = 1920, 1080
HERO_COLORS = ["#FFE135", "#4ADE80", "#38BDF8", "#FB7185", "#FB923C"]
POP_SCALES = [0.85, 1.03, 1.12, 1.00]


def load_fredoka(size: int, weight: int) -> ImageFont.FreeTypeFont:
    fredoka = os.path.join(SCRIPT_DIR, "assets", "fonts", "Fredoka.ttf")
    if os.path.exists(fredoka):
        font = ImageFont.truetype(fredoka, size)
        try:
            font.set_variation_by_axes([weight, 100])
        except Exception:
            pass
        return font
    for fallback in (
        os.path.join(SCRIPT_DIR, "assets", "fonts", "Poppins-Bold.ttf"),
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ):
        if os.path.exists(fallback):
            return ImageFont.truetype(fallback, size)
    return ImageFont.load_default()


def render_letter_badge_base(hud_label: str) -> Image.Image:
    """Render 140x140px rounded pill card in bold navy/yellow for top-right (1730, 48)."""
    size = 140
    img = Image.new("RGBA", (size + 16, size + 16), (0, 0, 0, 0))
    shadow = Image.new("RGBA", (size + 16, size + 16), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle([12, 12, size + 4, size + 4], radius=32, fill=(0, 0, 0, 140))
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=4))

    fg = Image.new("RGBA", (size + 16, size + 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(fg)
    d.rounded_rectangle([8, 8, size + 8, size + 8], radius=32, fill=(24, 42, 86, 240), outline=(255, 225, 53, 255), width=6)

    font_size = 76 if len(hud_label) == 1 else 46
    font = load_fredoka(font_size, 700)
    bb = d.textbbox((0, 0), hud_label, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tx = (size + 16 - tw) // 2 - bb[0]
    ty = (size + 16 - th) // 2 - bb[1]
    d.text((tx, ty), hud_label, font=font, fill="#FFE135", stroke_width=4, stroke_fill="#0F172A")
    return Image.alpha_composite(shadow, fg)


def render_hero_phrase_layer(words: list[str], font: ImageFont.FreeTypeFont, color_offset: int) -> Image.Image:
    """Top Caption Line: 92px Fredoka-Bold, rotating Yellow/Lime/Sky/Coral, 10px #1E1B18 outline + 4px shadow."""
    tmp = Image.new("RGBA", (W, 240), (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp)
    space_w = td.textbbox((0, 0), " ", font=font)[2]
    word_boxes = [td.textbbox((0, 0), w, font=font) for w in words]
    word_widths = [bb[2] - bb[0] for bb in word_boxes]
    total_w = sum(word_widths) + space_w * max(0, len(words) - 1)
    max_h = max((bb[3] - bb[1] for bb in word_boxes), default=92)

    cw = min(W, max(220, total_w + 90))
    ch = max(140, max_h + 70)
    shadow = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(shadow)
    fg = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    f_draw = ImageDraw.Draw(fg)

    x_cursor = (cw - total_w) // 2
    y_text = (ch - max_h) // 2 - 8
    for idx, (word, w_px) in enumerate(zip(words, word_widths)):
        fill_hex = HERO_COLORS[(color_offset + idx) % len(HERO_COLORS)]
        s_draw.text((x_cursor + 4, y_text + 4), word, font=font, fill=(0, 0, 0, 200), stroke_width=10, stroke_fill=(0, 0, 0, 200))
        f_draw.text((x_cursor, y_text), word, font=font, fill=fill_hex, stroke_width=10, stroke_fill="#1E1B18")
        x_cursor += w_px + space_w

    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=4))
    return Image.alpha_composite(shadow, fg)


def render_bottom_line_layer(text: str, base_size: int = 44) -> Image.Image:
    """Bottom Caption Line: 44px Fredoka-SemiBold, pure white #FFFFFF with thick 6px #000000 outline."""
    size = base_size
    font = load_fredoka(size, 600)
    tmp = Image.new("RGBA", (W, 120), (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp)
    while size > 28 and (td.textbbox((0, 0), text, font=font)[2] - td.textbbox((0, 0), text, font=font)[0]) > 1780:
        size -= 2
        font = load_fredoka(size, 600)

    shadow = Image.new("RGBA", (W, 120), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(shadow)
    fg = Image.new("RGBA", (W, 120), (0, 0, 0, 0))
    f_draw = ImageDraw.Draw(fg)

    bb = f_draw.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tx = (W - tw) // 2 - bb[0]
    ty = (120 - th) // 2 - bb[1]

    s_draw.text((tx + 3, ty + 3), text, font=font, fill=(0, 0, 0, 185), stroke_width=6, stroke_fill=(0, 0, 0, 185))
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=3))
    f_draw.text((tx, ty), text, font=font, fill="#FFFFFF", stroke_width=6, stroke_fill="#000000")
    return Image.alpha_composite(shadow, fg)


def burn_chunk_captions(
    src_mp4: str,
    dst_mp4: str,
    scene: dict,
    scene_phrases: list[dict],
    badge_base: Image.Image,
    phrase_assets: list[dict],
    fps: int,
    bpm: float,
) -> None:
    """Decode short 48-72 frame loop from src_mp4, loop to exact scene audio length, composite captions, encode dst_mp4."""
    os.makedirs(os.path.dirname(os.path.abspath(dst_mp4)), exist_ok=True)
    frame_bytes = W * H * 3

    dur_sec = float(scene["duration_sec"])
    target_frames = max(1, int(round(dur_sec * fps)))

    dec = subprocess.Popen(
        [
            "ffmpeg", "-loglevel", "error", "-i", src_mp4,
            "-vf", f"scale={W}:{H}:flags=lanczos",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1",
        ],
        stdout=subprocess.PIPE,
    )
    assert dec.stdout is not None
    base_frames: list[bytes] = []
    while True:
        raw = dec.stdout.read(frame_bytes)
        if not raw or len(raw) < frame_bytes:
            break
        base_frames.append(raw)
    dec.stdout.close()
    if dec.wait() != 0 or not base_frames:
        raise RuntimeError(f"FFmpeg decode failed for {src_mp4}")

    # Build frame index sequence: play intro frames once, then seamlessly loop remaining frames to match scene length
    n_base = len(base_frames)
    if n_base >= target_frames:
        frame_seq = list(range(target_frames))
    else:
        intro_frames = min(12, max(4, n_base // 4))
        frame_seq = list(range(intro_frames))
        loop_span = max(1, n_base - intro_frames)
        while len(frame_seq) < target_frames:
            frame_seq.append(intro_frames + ((len(frame_seq) - intro_frames) % loop_span))

    enc = subprocess.Popen(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{W}x{H}", "-r", str(fps), "-i", "pipe:0",
            "-t", f"{dur_sec:.4f}",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
            dst_mp4,
        ],
        stdin=subprocess.PIPE,
    )
    assert enc.stdin is not None

    beat_frames = (60.0 / bpm) * fps
    for lf_idx, src_idx in enumerate(frame_seq):
        lf = lf_idx + 1
        canvas = Image.frombytes("RGB", (W, H), base_frames[src_idx]).convert("RGBA")

        # Gentle 2-beat scale pulse when Pop taps the board
        pulse_scale = 1.0
        tap_start = 16
        pulse_len = int(round(2.0 * beat_frames))
        if tap_start <= lf < tap_start + pulse_len:
            u = (lf - tap_start) / float(pulse_len)
            pulse_scale = 1.0 + 0.14 * abs(math.sin(2.0 * math.pi * u))

        if abs(pulse_scale - 1.0) > 0.002:
            nw = int(round(badge_base.width * pulse_scale))
            nh = int(round(badge_base.height * pulse_scale))
            badge = badge_base.resize((nw, nh), Image.Resampling.LANCZOS)
        else:
            badge = badge_base
        bx = 1730 + (156 - badge.width) // 2 - 8
        by = 48 + (156 - badge.height) // 2 - 8
        canvas.alpha_composite(badge, dest=(bx, by))

        # Two-tier Rainbow Bubble Captions
        local_sec = lf_idx / float(fps)
        for idx, ph in enumerate(scene_phrases):
            if ph["local_start_sec"] <= local_sec <= ph["local_end_sec"] + 0.10:
                asset = phrase_assets[idx]
                age = max(0, int(round((local_sec - ph["local_start_sec"]) * fps)))
                pop_img = asset["pops"][min(age, len(POP_SCALES) - 1)]
                hx = (W - pop_img.width) // 2
                hy = 870 - pop_img.height // 2
                canvas.alpha_composite(pop_img, dest=(hx, hy))
                canvas.alpha_composite(asset["bottom"], dest=(0, 975 - asset["bottom"].height // 2))
                break

        enc.stdin.write(canvas.convert("RGB").tobytes())

    enc.stdin.close()
    del base_frames
    if enc.wait() != 0:
        raise RuntimeError(f"FFmpeg encode failed while captioning {src_mp4}")


def verify_with_ffprobe(mp4_path: str) -> dict:
    cmd = [
        "ffprobe", "-v", "error",
        "-show_format", "-show_streams",
        "-of", "json", mp4_path,
    ]
    res = subprocess.run(cmd, check=True, capture_output=True, text=True)
    info = json.loads(res.stdout)
    streams = info.get("streams", [])
    v_streams = [s for s in streams if s.get("codec_type") == "video"]
    a_streams = [s for s in streams if s.get("codec_type") == "audio"]
    if not v_streams or not a_streams:
        raise RuntimeError(f"Missing video or audio stream in {mp4_path}")
    v0 = v_streams[0]
    w, h = int(v0.get("width", 0)), int(v0.get("height", 0))
    dur = float(info.get("format", {}).get("duration", 0.0))
    if (w, h) != (W, H):
        raise RuntimeError(f"Expected {W}x{H}, got {w}x{h}")
    print(f"ffprobe verified {mp4_path}: {w}x{h}, codec={v0.get('codec_name')}, fps={v0.get('r_frame_rate')}, audio={a_streams[0].get('codec_name')}, duration={dur:.2f}s")
    return info


def main() -> None:
    parser = argparse.ArgumentParser(description="Burn captions & HUD, concatenate 28 chunks, and verify output_az_1080p.mp4.")
    parser.add_argument("--data", default=os.path.join(SCRIPT_DIR, "alphabet_data.json"))
    parser.add_argument("--timeline", default=os.path.join(SCRIPT_DIR, "output/audio/timeline.json"))
    parser.add_argument("--chunks-dir", default=os.path.join(SCRIPT_DIR, "output/chunks"))
    parser.add_argument("--cap-dir", default=os.path.join(SCRIPT_DIR, "output/captioned_chunks"))
    parser.add_argument("--master-audio", default=os.path.join(SCRIPT_DIR, "output/audio/master_audio.wav"))
    parser.add_argument("--scenes", default="", help="Optional comma-separated scene IDs to assemble (default: all 28)")
    parser.add_argument("--out", default=os.path.join(SCRIPT_DIR, "output_az_1080p.mp4"))
    args = parser.parse_args()

    with open(args.data, "r", encoding="utf-8") as f:
        data = json.load(f)
    with open(args.timeline, "r", encoding="utf-8") as f:
        timeline = json.load(f)

    meta = data["meta"]
    fps = int(meta["fps"])
    bpm = float(meta["bpm"])
    hero_font = load_fredoka(92, 700)

    # Group timeline phrases by scene_id and pre-render caption assets
    phrases_by_scene: dict[int, list[dict]] = {}
    for ph in timeline.get("phrases", []):
        phrases_by_scene.setdefault(int(ph["scene_id"]), []).append(ph)

    badge_cache: dict[str, Image.Image] = {}
    cap_chunks = []
    color_cursor = 0

    selected_ids = {int(s.strip()) for s in args.scenes.split(",") if s.strip()} if args.scenes.strip() else None
    jobs = []

    for sc in data["scenes"]:
        sid = int(sc["id"])
        if selected_ids is not None and sid not in selected_ids:
            continue
        src_mp4 = os.path.join(args.chunks_dir, sc["chunk_filename"])
        if not os.path.exists(src_mp4):
            raise FileNotFoundError(f"Missing rendered scene chunk: {src_mp4}")

        hud = sc["hud"]
        if hud not in badge_cache:
            badge_cache[hud] = render_letter_badge_base(hud)

        sc_phrases = phrases_by_scene.get(sid, [])
        phrase_assets = []
        for ph in sc_phrases:
            words = ph.get("hero_text", "").strip().split() or ph["text"].split()[:3]
            hero_base = render_hero_phrase_layer(words, hero_font, color_cursor)
            color_cursor += len(words)
            pops = []
            for sc_val in POP_SCALES:
                nw = max(1, int(round(hero_base.width * sc_val)))
                nh = max(1, int(round(hero_base.height * sc_val)))
                pops.append(hero_base.resize((nw, nh), Image.Resampling.LANCZOS))
            bottom = render_bottom_line_layer(ph["text"].strip(), 44)
            phrase_assets.append({"pops": pops, "bottom": bottom})

        dst_mp4 = os.path.join(args.cap_dir, f"cap_{sid:02d}.mp4")
        cap_chunks.append(dst_mp4)
        jobs.append((src_mp4, dst_mp4, sc, sc_phrases, badge_cache[hud], phrase_assets, fps, bpm))

    with ThreadPoolExecutor(max_workers=2) as pool:
        futs = [pool.submit(burn_chunk_captions, *job) for job in jobs]
        for fut, job in zip(futs, jobs):
            fut.result()
            print(f"Burned captions/HUD -> {job[1]}", flush=True)

    os.makedirs(args.cap_dir, exist_ok=True)
    concat_txt = os.path.join(args.cap_dir, "concat_list.txt")
    with open(concat_txt, "w", encoding="utf-8") as f:
        for p in cap_chunks:
            f.write(f"file '{os.path.abspath(p)}'\n")

    concat_video = os.path.join(args.cap_dir, "video_only.mp4")
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", concat_txt, "-c", "copy", concat_video],
        check=True,
    )

    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-i", concat_video, "-i", args.master_audio,
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
            args.out,
        ],
        check=True,
    )
    verify_with_ffprobe(args.out)


if __name__ == "__main__":
    main()
