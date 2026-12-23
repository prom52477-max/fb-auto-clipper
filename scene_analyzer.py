#!/usr/bin/env python3
"""
Reusable Scene & Audio Energy Analyzer for fb_auto_clipper.
Uses FFmpeg (scene cuts, silence gaps, RMS audio energy) + optional faster-whisper
to pinpoint exact camera boundaries, punchline energy peaks, safe upscale ratios,
and clean word-boundary end times.
"""
import argparse
import json
import os
import re
import subprocess
import numpy as np


def run_capture(cmd):
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    return p.returncode, p.stdout, p.stderr


def probe_video(path):
    rc, out, err = run_capture([
        "ffprobe", "-v", "error", "-print_format", "json",
        "-show_format", "-show_streams", path
    ])
    if rc != 0:
        raise RuntimeError(f"ffprobe failed: {err}")
    data = json.loads(out)
    v = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), {})
    a = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), {})
    return {
        "duration": float(data.get("format", {}).get("duration", 0.0)),
        "width": int(v.get("width", 0)),
        "height": int(v.get("height", 0)),
        "fps": v.get("r_frame_rate", "0/0"),
        "has_audio": bool(a),
        "sample_rate": int(a.get("sample_rate", 0)) if a else 0,
    }


def detect_scenes(path, threshold=0.28, start=None, duration=None):
    cmd = ["ffmpeg", "-hide_banner", "-nostats"]
    if start is not None:
        cmd += ["-ss", str(start)]
    if duration is not None:
        cmd += ["-t", str(duration)]
    cmd += [
        "-i", path,
        "-vf", f"select='gt(scene,{threshold})',showinfo",
        "-an", "-f", "null", "-"
    ]
    _, _, err = run_capture(cmd)
    cuts = []
    for m in re.finditer(r"pts_time:([0-9.]+)", err):
        t = float(m.group(1))
        if not cuts or (t - cuts[-1]) >= 0.25:
            cuts.append(round(t, 2))
    return cuts


def detect_silences(path, noise_db=-32, min_dur=0.22, start=None, duration=None):
    cmd = ["ffmpeg", "-hide_banner", "-nostats"]
    if start is not None:
        cmd += ["-ss", str(start)]
    if duration is not None:
        cmd += ["-t", str(duration)]
    cmd += [
        "-i", path,
        "-af", f"silencedetect=noise={noise_db}dB:d={min_dur}",
        "-vn", "-f", "null", "-"
    ]
    _, _, err = run_capture(cmd)
    silences = []
    cur_start = None
    for line in err.splitlines():
        m_s = re.search(r"silence_start:\s*([0-9.]+)", line)
        m_e = re.search(r"silence_end:\s*([0-9.]+)", line)
        if m_s:
            cur_start = float(m_s.group(1))
        elif m_e and cur_start is not None:
            silences.append((round(cur_start, 2), round(float(m_e.group(1)), 2)))
            cur_start = None
    return silences


def detect_audio_peaks(path, window_sec=0.2, top_k=8, start=None, duration=None):
    """Extract raw mono PCM via ffmpeg and find top-k RMS energy peaks (spaced >= 1.2s)."""
    sr = 16000
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error"]
    if start is not None:
        cmd += ["-ss", str(start)]
    if duration is not None:
        cmd += ["-t", str(duration)]
    cmd += ["-i", path, "-vn", "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"]
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode != 0 or not p.stdout:
        return []
    audio = np.frombuffer(p.stdout, dtype=np.int16).astype(np.float32) / 32768.0
    win = int(sr * window_sec)
    if len(audio) < win:
        return []
    n_win = len(audio) // win
    frames = audio[: n_win * win].reshape(n_win, win)
    rms = np.sqrt(np.mean(frames ** 2, axis=1))
    order = np.argsort(rms)[::-1]
    peaks = []
    for idx in order:
        t = round(float(idx * window_sec), 2)
        if t < 0.8:
            continue
        if all(abs(t - pt["time"]) >= 1.2 for pt in peaks):
            db = round(float(20 * np.log10(max(rms[idx], 1e-6))), 1)
            peaks.append({"time": t, "rms": round(float(rms[idx]), 4), "db": db})
        if len(peaks) >= top_k:
            break
    peaks.sort(key=lambda x: x["time"])
    return peaks


def check_upscale(crop_w, crop_h, target_w, target_h):
    fx = target_w / max(crop_w, 1)
    fy = target_h / max(crop_h, 1)
    factor = round(max(fx, fy), 2)
    return {
        "crop": f"{crop_w}x{crop_h}",
        "target": f"{target_w}x{target_h}",
        "upscale_factor": factor,
        "status": "OK" if factor <= 1.6 else ("WARN_SOFT" if factor <= 1.85 else "FAIL_BLURRY"),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video", help="Input video path")
    ap.add_argument("--start", type=float, default=None)
    ap.add_argument("--duration", type=float, default=None)
    ap.add_argument("--threshold", type=float, default=0.28)
    ap.add_argument("--out", default=None, help="Optional JSON output path")
    args = ap.parse_args()

    info = probe_video(args.video)
    scenes = detect_scenes(args.video, args.threshold, args.start, args.duration)
    silences = detect_silences(args.video, start=args.start, duration=args.duration) if info["has_audio"] else []
    peaks = detect_audio_peaks(args.video, start=args.start, duration=args.duration) if info["has_audio"] else []

    report = {
        "video": args.video,
        "probe": info,
        "window": {"start": args.start, "duration": args.duration},
        "scene_cuts": scenes,
        "silences": silences,
        "audio_peaks": peaks,
    }
    txt = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(txt)
    print(txt)


if __name__ == "__main__":
    main()
