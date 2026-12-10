#!/usr/bin/env python3
"""Generate Edge-TTS kids song vocals, 125 BPM nursery-rhyme beat, and lyric timeline."""

import argparse
import asyncio
import json
import math
import os
import subprocess
import wave
import numpy as np

SAMPLE_RATE = 44100


def run_ffmpeg(args: list[str]) -> None:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)


def write_wav_mono(path: str, samples: np.ndarray, sr: int = SAMPLE_RATE) -> None:
    pcm = (np.clip(samples, -1.0, 1.0) * 32767.0).astype(np.int16)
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


async def synth_edge(text: str, voice: str, rate: str, pitch: str, mp3_path: str) -> None:
    import edge_tts

    await edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch).save(mp3_path)


def synth_offline(text: str, base_hz: float, wav_path: str) -> None:
    words = max(1, len(text.split()))
    dur = max(1.4, words * 0.42)
    t = np.linspace(0.0, dur, int(dur * SAMPLE_RATE), endpoint=False)
    env = (0.5 + 0.5 * np.sin(2.0 * np.pi * 4.16 * t)) * (np.sin(2.0 * np.pi * 1.04 * t) > -0.55)
    sig = 0.28 * np.sin(2.0 * np.pi * base_hz * t) + 0.12 * np.sin(4.0 * np.pi * base_hz * t)
    write_wav_mono(wav_path, sig * env)


def build_125bpm_beat(total_sec: float, bpm: float = 125.0) -> np.ndarray:
    """Synthesize a cheerful 125 BPM kids nursery-rhyme backing track."""
    n = int(math.ceil(total_sec * SAMPLE_RATE))
    beat = np.zeros(n, dtype=np.float32)
    beat_dur = 60.0 / bpm  # 0.48s per beat
    rng = np.random.default_rng(125)

    # C major bouncy xylophone pattern (C5, E5, G5, E5, F5, A5, G5, D5)
    melody_hz = [523.25, 659.25, 783.99, 659.25, 698.46, 880.00, 783.99, 587.33]
    bass_hz = [130.81, 130.81, 196.00, 196.00, 174.61, 174.61, 196.00, 146.83]

    total_beats = int(math.ceil(total_sec / beat_dur))
    for b in range(total_beats):
        i0 = int(b * beat_dur * SAMPLE_RATE)
        i1 = min(n, int((b + 1) * beat_dur * SAMPLE_RATE))
        if i1 <= i0:
            continue
        lt = np.linspace(0.0, (i1 - i0) / SAMPLE_RATE, i1 - i0, endpoint=False)

        # Kick on beats 0, 2; soft clap/shaker on 1, 3
        if b % 2 == 0:
            f_k = 135.0 * np.exp(-lt * 18.0) + 48.0
            kick = 0.24 * np.sin(2.0 * np.pi * f_k * lt) * np.exp(-lt * 12.0)
            beat[i0:i1] += kick
        else:
            clap = 0.08 * rng.normal(0.0, 1.0, len(lt)).astype(np.float32) * np.exp(-lt * 22.0)
            beat[i0:i1] += clap

        # Xylophone + warm bass
        mf = melody_hz[b % len(melody_hz)]
        bf = bass_hz[b % len(bass_hz)]
        m_env = np.exp(-lt * 7.5)
        b_env = np.exp(-lt * 4.5)
        beat[i0:i1] += 0.11 * m_env * (np.sin(2.0 * np.pi * mf * lt) + 0.25 * np.sin(4.0 * np.pi * mf * lt))
        beat[i0:i1] += 0.14 * b_env * np.sin(2.0 * np.pi * bf * lt)

    return beat


def main() -> None:
    parser = argparse.ArgumentParser(description="Build kids song Edge-TTS vocals + 125 BPM beat.")
    parser.add_argument("--story", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--offline-synth", action="store_true")
    args = parser.parse_args()

    skill_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(skill_dir, "assets", "characters.json"), "r", encoding="utf-8") as f:
        cast_manifest = json.load(f)["cast"]
    with open(args.story, "r", encoding="utf-8") as f:
        story = json.load(f)

    os.makedirs(args.out_dir, exist_ok=True)
    lines_dir = os.path.join(args.out_dir, "lines")
    os.makedirs(lines_dir, exist_ok=True)

    fps = int(story.get("fps", 24))
    bpm = float(story.get("bpm", 125.0))
    countdown_start = int(story.get("countdown_seconds", 120))

    cursor = 0.5
    lyrics_timeline = []
    dialogue_segs = []

    for idx, item in enumerate(story.get("lines", []), start=1):
        spk = item["speaker"]
        text = item["text"]
        c_voice = cast_manifest.get(spk, {}).get("voice", {"voice_name": "en-US-AnaNeural", "rate": "+0%", "pitch": "+0Hz"})
        wav_path = os.path.join(lines_dir, f"line_{idx:03d}_{spk}.wav")

        if args.offline_synth:
            hz = 260.0 if spk in ("mia", "pip") else 215.0
            synth_offline(text, hz, wav_path)
        else:
            mp3_path = wav_path.replace(".wav", ".mp3")
            asyncio.run(synth_edge(text, c_voice["voice_name"], c_voice["rate"], c_voice["pitch"], mp3_path))
            run_ffmpeg(["-i", mp3_path, "-ar", str(SAMPLE_RATE), "-ac", "1", wav_path])

        samples, sr = read_wav_mono(wav_path)
        dur = len(samples) / float(sr)
        s0 = cursor
        s1 = cursor + dur
        dialogue_segs.append((s0, samples))
        lyrics_timeline.append(
            {
                "speaker": spk,
                "text": text,
                "hero_text": item.get("hero_text", ""),
                "pose": item.get("pose", "waving"),
                "choreography": item.get("choreography", "brush_hop"),
                "start_sec": round(s0, 4),
                "end_sec": round(s1, 4),
                "start_frame": int(round(s0 * fps)) + 1,
                "end_frame": int(round(s1 * fps)) + 1,
            }
        )
        cursor = s1 + float(item.get("pause_after", 0.35))

    total_sec = max(2.0, cursor + 0.5)
    total_frames = int(math.ceil(total_sec * fps))
    n_samples = int(math.ceil(total_sec * SAMPLE_RATE))

    vocal_track = np.zeros(n_samples, dtype=np.float32)
    for s0, samples in dialogue_segs:
        i0 = int(s0 * SAMPLE_RATE)
        i1 = min(n_samples, i0 + len(samples))
        vocal_track[i0:i1] += samples[: i1 - i0]

    beat_track = build_125bpm_beat(total_sec, bpm=bpm)
    master = vocal_track * 0.90 + beat_track * 0.45
    master_wav = os.path.join(args.out_dir, "master_audio.wav")
    write_wav_mono(master_wav, master)

    timeline = {
        "title": story.get("title", "Brush Your Teeth Song"),
        "fps": fps,
        "bpm": bpm,
        "countdown_seconds": countdown_start,
        "total_sec": round(total_sec, 4),
        "total_frames": total_frames,
        "master_audio": master_wav,
        "cast": story.get("cast", ["mia", "boy", "pop", "pip"]),
        "lines": lyrics_timeline,
    }
    with open(os.path.join(args.out_dir, "timeline.json"), "w", encoding="utf-8") as f:
        json.dump(timeline, f, ensure_ascii=False, indent=2)

    print(f"Built kids audio: {master_wav} ({total_sec:.2f}s, {total_frames} frames, {bpm} BPM)")


if __name__ == "__main__":
    main()
