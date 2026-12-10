#!/usr/bin/env python3
"""Generate multi-character Hindi dialogue, 24 FPS visemes, SRT subtitles, and mixed SFX/BGM."""

import argparse
import asyncio
import json
import math
import os
import subprocess
import wave
import numpy as np

SAMPLE_RATE = 44100

DEFAULT_VOICE_PROFILES = {
    "narrator": {"voice": "hi-IN-MadhurNeural", "rate": "+0%", "pitch": "-2Hz"},
    "vendor": {"voice": "hi-IN-MadhurNeural", "rate": "+3%", "pitch": "+4Hz"},
    "wife": {"voice": "hi-IN-SwaraNeural", "rate": "+0%", "pitch": "+5Hz"},
    "elder": {"voice": "hi-IN-MadhurNeural", "rate": "-10%", "pitch": "-18Hz"},
    "police": {"voice": "hi-IN-MadhurNeural", "rate": "-4%", "pitch": "-12Hz"},
    "customer": {"voice": "hi-IN-MadhurNeural", "rate": "+5%", "pitch": "+12Hz"},
    "female_customer": {"voice": "hi-IN-SwaraNeural", "rate": "+4%", "pitch": "+10Hz"},
}


def run_ffmpeg(args: list[str]) -> None:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)


def write_wav_mono(path: str, samples: np.ndarray, sr: int = SAMPLE_RATE) -> None:
    clipped = np.clip(samples, -1.0, 1.0)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def read_wav_mono(path: str) -> tuple[np.ndarray, int]:
    with wave.open(path, "rb") as wf:
        sr = wf.getframerate()
        n_ch = wf.getnchannels()
        raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    if n_ch > 1:
        raw = raw.reshape(-1, n_ch).mean(axis=1)
    return raw, sr


async def synth_edge_tts(text: str, voice: str, rate: str, pitch: str, mp3_path: str) -> None:
    import edge_tts

    comm = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
    await comm.save(mp3_path)


def synth_offline_cadence(text: str, pitch_hz: float, wav_path: str) -> None:
    """Offline fallback synthesizer producing speech-like syllable envelopes for pipeline tests."""
    words = max(1, len(text.split()))
    dur = max(1.2, words * 0.36)
    t = np.linspace(0.0, dur, int(dur * SAMPLE_RATE), endpoint=False)
    syll_env = 0.5 + 0.5 * np.sin(2.0 * np.pi * 4.2 * t)
    syll_env *= (np.sin(2.0 * np.pi * 1.1 * t) > -0.6).astype(np.float32)
    f0 = pitch_hz * (1.0 + 0.08 * np.sin(2.0 * np.pi * 1.7 * t))
    sig = 0.28 * np.sin(2.0 * np.pi * f0 * t) + 0.14 * np.sin(4.0 * np.pi * f0 * t)
    sig *= syll_env
    write_wav_mono(wav_path, sig)


def synthesize_line(text: str, profile: dict, raw_wav_path: str, offline: bool) -> None:
    if not offline:
        mp3_path = raw_wav_path.replace(".wav", ".mp3")
        asyncio.run(
            synth_edge_tts(
                text=text,
                voice=profile["voice"],
                rate=profile.get("rate", "+0%"),
                pitch=profile.get("pitch", "+0Hz"),
                mp3_path=mp3_path,
            )
        )
        run_ffmpeg(["-i", mp3_path, "-ar", str(SAMPLE_RATE), "-ac", "1", raw_wav_path])
        return

    base_hz = 135.0 if "Madhur" in profile["voice"] else 210.0
    synth_offline_cadence(text, base_hz, raw_wav_path)


def extract_visemes(samples: np.ndarray, sr: int, fps: int) -> list[int]:
    """Quantize per-frame RMS audio energy into 5 mouth visemes (0..4)."""
    hop = max(1, int(sr / fps))
    total_frames = max(1, math.ceil(len(samples) / hop))
    rms_vals = []
    for idx in range(total_frames):
        chunk = samples[idx * hop : (idx + 1) * hop]
        rms = float(np.sqrt(np.mean(chunk ** 2))) if len(chunk) else 0.0
        rms_vals.append(rms)
    peak = max(rms_vals) if rms_vals else 1e-6
    peak = max(peak, 1e-4)
    visemes = []
    for idx, rms in enumerate(rms_vals):
        norm = rms / peak
        if norm < 0.08:
            v = 0
        elif norm < 0.25:
            v = 1
        elif norm < 0.48:
            v = 2
        elif norm < 0.72:
            v = 3
        else:
            v = 4 if (idx % 3 == 0) else 3
        visemes.append(v)
    return visemes


def format_srt_time(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    hrs, rem = divmod(ms, 3600000)
    mins, rem = divmod(rem, 60000)
    secs, ms = divmod(rem, 1000)
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"


def build_bgm_and_sfx(total_sec: float, weather: str, cooking_windows: list[tuple[float, float]]) -> np.ndarray:
    """Synthesize warm Indian pentatonic flute-pad BGM + subtle sizzle/wind ambience."""
    n = int(math.ceil(total_sec * SAMPLE_RATE))
    t = np.linspace(0.0, total_sec, n, endpoint=False)
    rng = np.random.default_rng(42)

    # Soft tanpura-like drone (C3 + G3) + gentle pentatonic melody
    drone = 0.06 * np.sin(2.0 * np.pi * 130.81 * t) + 0.04 * np.sin(2.0 * np.pi * 196.0 * t)
    notes = [261.63, 293.66, 329.63, 392.00, 440.00, 392.00, 329.63, 293.66]
    melody = np.zeros(n, dtype=np.float32)
    step_sec = 0.75
    for idx in range(int(math.ceil(total_sec / step_sec))):
        s0 = int(idx * step_sec * SAMPLE_RATE)
        s1 = min(n, int((idx + 1) * step_sec * SAMPLE_RATE))
        if s1 <= s0:
            continue
        freq = notes[idx % len(notes)]
        lt = np.linspace(0.0, (s1 - s0) / SAMPLE_RATE, s1 - s0, endpoint=False)
        env = np.sin(np.pi * np.clip(lt / step_sec, 0.0, 1.0)) ** 1.4
        melody[s0:s1] += 0.07 * env * (np.sin(2.0 * np.pi * freq * lt) + 0.25 * np.sin(4.0 * np.pi * freq * lt))

    bed = drone + melody

    # Weather / street ambience
    noise = rng.normal(0.0, 1.0, n).astype(np.float32)
    if weather == "snow":
        # Low-passed winter wind howl
        win = np.convolve(noise, np.ones(120, dtype=np.float32) / 120.0, mode="same")
        bed += 0.10 * win * (0.6 + 0.4 * np.sin(2.0 * np.pi * 0.18 * t))
    else:
        win = np.convolve(noise, np.ones(80, dtype=np.float32) / 80.0, mode="same")
        bed += 0.025 * win

    # Cooking sizzle/steam windows
    for w_start, w_end in cooking_windows:
        i0 = max(0, int(w_start * SAMPLE_RATE))
        i1 = min(n, int(w_end * SAMPLE_RATE))
        if i1 > i0:
            sizzle = rng.normal(0.0, 0.055, i1 - i0).astype(np.float32)
            sizzle -= np.convolve(sizzle, np.ones(12, dtype=np.float32) / 12.0, mode="same")
            bed[i0:i1] += sizzle

    return bed.astype(np.float32)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Hindi dialogue audio, visemes, SRT, and mixed track.")
    parser.add_argument("--story", required=True, help="Path to story JSON")
    parser.add_argument("--out-dir", required=True, help="Output audio directory")
    parser.add_argument("--offline-synth", action="store_true", help="Use offline cadence synth instead of Edge-TTS")
    args = parser.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    lines_dir = os.path.join(args.out_dir, "lines")
    os.makedirs(lines_dir, exist_ok=True)

    with open(args.story, "r", encoding="utf-8") as f:
        story = json.load(f)

    fps = int(story.get("fps", 24))
    char_defs = story.get("characters", {})
    shots_timeline = []
    srt_entries = []
    dialogue_segments = []
    cooking_windows = []

    cursor_sec = 0.0
    line_counter = 0

    for scene in story.get("scenes", []):
        scene_id = scene["id"]
        set_type = scene.get("set", "food_cart_thela")
        weather = scene.get("weather", story.get("weather", "normal"))

        for shot in scene.get("shots", []):
            shot_id = shot["id"]
            shot_start_sec = cursor_sec
            shot_lines_meta = []

            lines = shot.get("lines", [])
            if not lines:
                dur = float(shot.get("duration", 2.5))
                cursor_sec += dur
            else:
                for line in lines:
                    line_counter += 1
                    speaker = line["speaker"]
                    text = line["text"]
                    c_info = char_defs.get(speaker, {})
                    role = c_info.get("role", "narrator")
                    profile = dict(DEFAULT_VOICE_PROFILES.get(role, DEFAULT_VOICE_PROFILES["narrator"]))
                    for key in ("voice", "rate", "pitch"):
                        if key in c_info:
                            profile[key] = c_info[key]

                    wav_path = os.path.join(lines_dir, f"line_{line_counter:04d}_{speaker}.wav")
                    synthesize_line(text, profile, wav_path, offline=args.offline_synth)
                    samples, sr = read_wav_mono(wav_path)
                    dur_sec = len(samples) / float(sr)
                    visemes = extract_visemes(samples, sr, fps)

                    l_start = cursor_sec
                    l_end = cursor_sec + dur_sec
                    dialogue_segments.append((l_start, l_end, samples))
                    srt_entries.append((l_start, l_end, speaker, text))
                    shot_lines_meta.append(
                        {
                            "speaker": speaker,
                            "text": text,
                            "start_sec": round(l_start, 4),
                            "end_sec": round(l_end, 4),
                            "start_frame": int(round(l_start * fps)) + 1,
                            "end_frame": int(round(l_end * fps)) + 1,
                            "visemes": visemes,
                        }
                    )
                    pause = float(line.get("pause_after", 0.35))
                    cursor_sec = l_end + pause

            shot_end_sec = cursor_sec
            if set_type in ("food_cart_thela", "food_cart_dhaba") or shot.get("camera") == "food_insert":
                cooking_windows.append((shot_start_sec, shot_end_sec))

            shots_timeline.append(
                {
                    "scene_id": scene_id,
                    "shot_id": shot_id,
                    "set": set_type,
                    "weather": weather,
                    "camera": shot.get("camera", "medium_two"),
                    "actors": shot.get("actors", {}),
                    "food_type": shot.get("food_type", story.get("food_type", "chowmein_roll")),
                    "sign_text": scene.get("sign_text", story.get("sign_text", "गाँव का ठेला")),
                    "start_sec": round(shot_start_sec, 4),
                    "end_sec": round(shot_end_sec, 4),
                    "start_frame": int(round(shot_start_sec * fps)) + 1,
                    "end_frame": max(int(round(shot_start_sec * fps)) + 2, int(round(shot_end_sec * fps))),
                    "lines": shot_lines_meta,
                }
            )

    total_sec = max(1.0, cursor_sec + 0.5)
    total_frames = int(math.ceil(total_sec * fps))
    n_samples = int(math.ceil(total_sec * SAMPLE_RATE))

    dialogue_track = np.zeros(n_samples, dtype=np.float32)
    duck_mask = np.ones(n_samples, dtype=np.float32)
    for s0, _, samples in dialogue_segments:
        i0 = int(s0 * SAMPLE_RATE)
        i1 = min(n_samples, i0 + len(samples))
        dialogue_track[i0:i1] += samples[: i1 - i0]
        duck_mask[max(0, i0 - 4000) : min(n_samples, i1 + 4000)] = 0.28

    weather_global = story.get("weather", "normal")
    bgm_track = build_bgm_and_sfx(total_sec, weather_global, cooking_windows)
    master = dialogue_track * 0.95 + bgm_track * duck_mask

    master_wav = os.path.join(args.out_dir, "master_audio.wav")
    write_wav_mono(master_wav, master)

    srt_path = os.path.join(args.out_dir, "subtitles.srt")
    with open(srt_path, "w", encoding="utf-8") as f:
        for idx, (s0, s1, _, text) in enumerate(srt_entries, start=1):
            f.write(f"{idx}\n{format_srt_time(s0)} --> {format_srt_time(s1)}\n{text}\n\n")

    timeline = {
        "title": story.get("title", ""),
        "fps": fps,
        "total_sec": round(total_sec, 4),
        "total_frames": total_frames,
        "master_audio": master_wav,
        "subtitles_srt": srt_path,
        "shots": shots_timeline,
    }
    timeline_path = os.path.join(args.out_dir, "timeline.json")
    with open(timeline_path, "w", encoding="utf-8") as f:
        json.dump(timeline, f, ensure_ascii=False, indent=2)

    print(f"Built audio: {master_wav} ({total_sec:.2f}s, {total_frames} frames, {len(srt_entries)} lines)")


if __name__ == "__main__":
    main()
