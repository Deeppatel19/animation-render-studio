#!/usr/bin/env python3
"""Generate Edge-TTS 4-character vocals, 120 BPM procedural numpy BGM, and RMS lip-sync timeline."""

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
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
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


async def synth_edge_tts(text: str, voice_name: str, rate: str, pitch: str, mp3_path: str) -> None:
    import edge_tts

    comm = edge_tts.Communicate(text=text, voice=voice_name, rate=rate, pitch=pitch)
    await comm.save(mp3_path)


def synth_offline_tone(text: str, base_hz: float, wav_path: str) -> None:
    words = max(1, len(text.split()))
    dur = max(1.0, min(4.5, words * 0.28))
    t = np.linspace(0.0, dur, int(dur * SAMPLE_RATE), endpoint=False, dtype=np.float32)
    env = (0.5 + 0.5 * np.sin(2.0 * np.pi * 4.0 * t)) * (np.sin(2.0 * np.pi * 1.25 * t) > -0.6)
    sig = 0.28 * np.sin(2.0 * np.pi * base_hz * t) + 0.10 * np.sin(4.0 * np.pi * base_hz * t)
    write_wav_mono(wav_path, (sig * env).astype(np.float32))


def time_fit_wav(src_wav: str, dst_wav: str, factor: float) -> None:
    """Speed up audio cleanly via ffmpeg atempo when needed to fit inside scene slot."""
    if factor <= 1.01:
        if src_wav != dst_wav:
            samples, sr = read_wav_mono(src_wav)
            write_wav_mono(dst_wav, samples, sr)
        return
    filters = []
    rem = factor
    while rem > 2.0:
        filters.append("atempo=2.0")
        rem /= 2.0
    filters.append(f"atempo={rem:.4f}")
    run_ffmpeg(["-i", src_wav, "-filter:a", ",".join(filters), "-ar", str(SAMPLE_RATE), "-ac", "1", dst_wav])


def trim_silence(samples: np.ndarray, threshold: float = 0.01, pad_samples: int = 1200) -> np.ndarray:
    idx = np.where(np.abs(samples) > threshold)[0]
    if len(idx) == 0:
        return samples
    i0 = max(0, int(idx[0]) - pad_samples)
    i1 = min(len(samples), int(idx[-1]) + pad_samples)
    return samples[i0:i1]


def build_120bpm_bgm(total_sec: float, bpm: float = 120.0) -> np.ndarray:
    """Synthesize a bright 120 BPM marimba/xylophone nursery-rhyme BGM in C major."""
    n = int(round(total_sec * SAMPLE_RATE))
    bgm = np.zeros(n, dtype=np.float32)
    beat_dur = 60.0 / bpm  # 0.50s per beat at 120 BPM
    sub_dur = beat_dur * 0.5  # 0.25s eighth-note marimba pulse
    rng = np.random.default_rng(120)

    # Cheerful 16-step C-major marimba arpeggio (C5, E5, G5, E5, F5, A5, G5, E5, D5, F5, G5, B5, C6, G5, E5, D5)
    marimba_hz = [
        523.25, 659.25, 783.99, 659.25,
        698.46, 880.00, 783.99, 659.25,
        587.33, 698.46, 783.99, 987.77,
        1046.50, 783.99, 659.25, 587.33,
    ]
    bass_hz = [130.81, 130.81, 174.61, 174.61, 146.83, 196.00, 130.81, 196.00]

    total_beats = int(math.ceil(total_sec / beat_dur))
    for b in range(total_beats):
        i0 = int(b * beat_dur * SAMPLE_RATE)
        i1 = min(n, int((b + 1) * beat_dur * SAMPLE_RATE))
        if i1 <= i0:
            continue
        lt = np.linspace(0.0, (i1 - i0) / SAMPLE_RATE, i1 - i0, endpoint=False, dtype=np.float32)

        # Soft kick on beats 0, 2; light clap/shaker on beats 1, 3
        if b % 2 == 0:
            f_k = 130.0 * np.exp(-lt * 18.0) + 48.0
            kick = 0.22 * np.sin(2.0 * np.pi * f_k * lt) * np.exp(-lt * 12.0)
            bgm[i0:i1] += kick
        else:
            clap = 0.06 * rng.normal(0.0, 1.0, len(lt)).astype(np.float32) * np.exp(-lt * 24.0)
            bgm[i0:i1] += clap

        # Warm bass note on each beat
        bf = bass_hz[b % len(bass_hz)]
        bgm[i0:i1] += 0.13 * np.exp(-lt * 4.5) * np.sin(2.0 * np.pi * bf * lt)

    # Marimba eighth-note sparkles
    total_subs = int(math.ceil(total_sec / sub_dur))
    for s in range(total_subs):
        i0 = int(s * sub_dur * SAMPLE_RATE)
        i1 = min(n, int((s + 1) * sub_dur * SAMPLE_RATE))
        if i1 <= i0:
            continue
        lt = np.linspace(0.0, (i1 - i0) / SAMPLE_RATE, i1 - i0, endpoint=False, dtype=np.float32)
        mf = marimba_hz[s % len(marimba_hz)]
        env = np.exp(-lt * 11.0)
        tone = 0.10 * env * (np.sin(2.0 * np.pi * mf * lt) + 0.22 * np.sin(4.0 * np.pi * mf * lt))
        bgm[i0:i1] += tone

    return bgm


def compute_frame_rms_envelope(stem: np.ndarray, total_frames: int, fps: int, sr: int = SAMPLE_RATE) -> list[float]:
    """Compute per-frame normalized RMS [0.0..1.0] with noise gate so silent frames are strictly 0.0."""
    sp_per_frame = sr / float(fps)
    raw_rms = np.zeros(total_frames, dtype=np.float32)
    for f in range(total_frames):
        i0 = int(round(f * sp_per_frame))
        i1 = min(len(stem), int(round((f + 1) * sp_per_frame)))
        if i1 > i0:
            seg = stem[i0:i1]
            raw_rms[f] = float(np.sqrt(np.mean(seg * seg)))
    peak = float(np.percentile(raw_rms[raw_rms > 0.005], 95)) if np.any(raw_rms > 0.005) else 1.0
    peak = max(peak, 0.02)
    out = []
    for v in raw_rms:
        if v < 0.006:
            out.append(0.0)
        else:
            out.append(round(min(1.0, float(v / peak)), 4))
    return out


async def synthesize_phrase_for_speakers(
    text: str,
    speakers: list[str],
    cast_cfg: dict,
    cache_prefix: str,
    offline: bool,
) -> dict[str, np.ndarray]:
    """Synthesize phrase for one or more speakers, returning {speaker_id: mono_samples}."""
    results: dict[str, np.ndarray] = {}
    for spk in speakers:
        vcfg = cast_cfg[spk]["voice"]
        wav_path = f"{cache_prefix}_{spk}.wav"
        if not os.path.exists(wav_path):
            if offline:
                base_hz = {"pop": 180.0, "boy": 235.0, "mia": 265.0, "pip": 300.0}.get(spk, 240.0)
                synth_offline_tone(text, base_hz, wav_path)
            else:
                mp3_path = f"{cache_prefix}_{spk}.mp3"
                await synth_edge_tts(text, vcfg["voice_name"], vcfg["rate"], vcfg["pitch"], mp3_path)
                run_ffmpeg(["-i", mp3_path, "-ar", str(SAMPLE_RATE), "-ac", "1", wav_path])
        samples, _ = read_wav_mono(wav_path)
        samples = trim_silence(samples)
        peak = float(np.max(np.abs(samples))) if len(samples) else 1.0
        if peak > 0.01:
            samples = samples / peak * 0.85
        results[spk] = samples
    return results


async def build_all_audio(data_path: str, out_dir: str, offline: bool) -> None:
    with open(data_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    meta = data["meta"]
    cast_cfg = data["cast"]
    scenes = data["scenes"]

    fps = int(meta["fps"])
    bpm = float(meta["bpm"])
    total_sec = float(meta["total_duration_sec"])
    total_frames = int(round(total_sec * fps))
    n_samples = int(round(total_sec * SAMPLE_RATE))

    os.makedirs(out_dir, exist_ok=True)
    raw_dir = os.path.join(out_dir, "phrases")
    scenes_dir = os.path.join(out_dir, "scenes")
    stems_dir = os.path.join(out_dir, "stems")
    for d in (raw_dir, scenes_dir, stems_dir):
        os.makedirs(d, exist_ok=True)

    stems: dict[str, np.ndarray] = {cid: np.zeros(n_samples, dtype=np.float32) for cid in ("pop", "boy", "mia", "pip")}
    vocal_mix = np.zeros(n_samples, dtype=np.float32)
    timeline_phrases = []

    for sc in scenes:
        sid = int(sc["id"])
        s0 = float(sc["start_sec"])
        s1 = float(sc["end_sec"])
        dur = s1 - s0
        phrases = sc["phrases"]

        # Allocate phrase windows cleanly inside [s0 + 0.30, s1 - 0.30]
        # For 8s letter scenes, Pop speaks around 0.35s, recipient enters after Pop + 0.25s pause.
        pad_start = 0.35
        pad_end = 0.30
        avail = max(1.0, dur - pad_start - pad_end)
        gap = 0.22 if len(phrases) > 1 else 0.0

        # Synthesize all phrases in scene first to measure true natural durations
        raw_phrases = []
        for pidx, ph in enumerate(phrases):
            spk_tag = ph["speaker"]
            if spk_tag == "class":
                spks = ["boy", "mia", "pip"]
            elif spk_tag == "all":
                spks = ["pop", "boy", "mia", "pip"]
            else:
                spks = [spk_tag]

            prefix = os.path.join(raw_dir, f"s{sid:02d}_p{pidx:02d}")
            spk_map = await synthesize_phrase_for_speakers(ph["text"], spks, cast_cfg, prefix, offline)
            max_len = max(len(arr) for arr in spk_map.values())
            raw_phrases.append((pidx, ph, spks, spk_map, max_len / float(SAMPLE_RATE)))

        total_spoken = sum(item[4] for item in raw_phrases) + gap * max(0, len(raw_phrases) - 1)
        avail_spoken = avail
        speed_factor = max(1.0, total_spoken / avail_spoken) if total_spoken > avail_spoken else 1.0

        cursor = s0 + pad_start
        for pidx, ph, spks, spk_map, _ in raw_phrases:
            fitted_map: dict[str, np.ndarray] = {}
            for spk in spks:
                src_w = os.path.join(raw_dir, f"s{sid:02d}_p{pidx:02d}_{spk}.wav")
                # Write trimmed audio first so time_fit_wav operates on trimmed audio
                trimmed_w = os.path.join(raw_dir, f"s{sid:02d}_p{pidx:02d}_{spk}_trim.wav")
                write_wav_mono(trimmed_w, spk_map[spk])
                fit_w = os.path.join(raw_dir, f"s{sid:02d}_p{pidx:02d}_{spk}_fit.wav")
                time_fit_wav(trimmed_w, fit_w, speed_factor)
                arr, _ = read_wav_mono(fit_w)
                fitted_map[spk] = arr

            ph_dur = max(len(arr) for arr in fitted_map.values()) / float(SAMPLE_RATE)
            p_start = cursor
            p_end = min(s1 - 0.10, p_start + ph_dur)

            # Mix stems & vocal track
            gain = 1.0 if len(spks) == 1 else (0.55 if len(spks) == 3 else 0.45)
            i0 = int(round(p_start * SAMPLE_RATE))
            for spk, arr in fitted_map.items():
                i1 = min(n_samples, i0 + len(arr))
                chunk = arr[: max(0, i1 - i0)]
                stems[spk][i0:i1] += chunk
                vocal_mix[i0:i1] += chunk * gain

            timeline_phrases.append(
                {
                    "scene_id": sid,
                    "scene_key": sc["scene_key"],
                    "speaker": ph["speaker"],
                    "active_speakers": spks,
                    "text": ph["text"],
                    "hero_text": ph["hero_text"],
                    "start_sec": round(p_start, 4),
                    "end_sec": round(p_end, 4),
                    "local_start_sec": round(p_start - s0, 4),
                    "local_end_sec": round(p_end - s0, 4),
                    "start_frame": int(round(p_start * fps)) + 1,
                    "end_frame": int(round(p_end * fps)),
                }
            )
            cursor = p_end + gap

    # Build 120 BPM BGM and apply gentle vocal ducking
    bgm = build_120bpm_bgm(total_sec, bpm=bpm)
    # Smooth vocal envelope for ducking (window ~ 0.08s)
    abs_v = np.abs(vocal_mix)
    win = int(0.08 * SAMPLE_RATE)
    kernel = np.ones(win, dtype=np.float32) / float(win)
    v_env = np.convolve(abs_v, kernel, mode="same")
    duck = np.clip(1.0 - v_env * 1.4, 0.38, 1.0)
    master = vocal_mix * 0.92 + bgm * 0.42 * duck
    master = np.clip(master, -0.98, 0.98)

    master_wav = os.path.join(out_dir, "master_audio.wav")
    write_wav_mono(master_wav, master)

    for cid, stem in stems.items():
        write_wav_mono(os.path.join(stems_dir, f"{cid}.wav"), stem)

    # Slice per-scene audio WAVs for chunked seg_00..seg_27 rendering/muxing
    for sc in scenes:
        sid = int(sc["id"])
        i0 = int(round(float(sc["start_sec"]) * SAMPLE_RATE))
        i1 = min(n_samples, int(round(float(sc["end_sec"]) * SAMPLE_RATE)))
        write_wav_mono(os.path.join(scenes_dir, f"scene_{sid:02d}.wav"), master[i0:i1])

    lipsync = {cid: compute_frame_rms_envelope(stems[cid], total_frames, fps) for cid in ("pop", "boy", "mia", "pip")}

    timeline = {
        "title": meta["title"],
        "fps": fps,
        "bpm": bpm,
        "total_duration_sec": total_sec,
        "total_frames": total_frames,
        "master_audio": master_wav,
        "phrases": timeline_phrases,
        "lipsync": lipsync,
    }
    timeline_path = os.path.join(out_dir, "timeline.json")
    with open(timeline_path, "w", encoding="utf-8") as f:
        json.dump(timeline, f, ensure_ascii=False, indent=2)

    print(f"Generated master audio ({total_sec:.1f}s, {total_frames} frames, {bpm} BPM) -> {master_wav}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Edge-TTS 4-character audio + 120 BPM BGM.")
    parser.add_argument("--data", default="alphabet_data.json")
    parser.add_argument("--out-dir", default="output/audio")
    parser.add_argument("--offline-synth", action="store_true")
    args = parser.parse_args()
    asyncio.run(build_all_audio(args.data, args.out_dir, args.offline_synth))


if __name__ == "__main__":
    main()
