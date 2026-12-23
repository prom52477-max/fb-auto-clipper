#!/usr/bin/env python3
"""
PRO Reel #1: โหนกระแส 21 ธ.ค. 69 — "ผัวปาไอโฟนทิ้งบ่อน้ำ! เมียสงสารเรียกกู้ภัยมางม... เจอแต่เคส พี่โดนหลอกแล้ว!"
Scored 95/100 by Scout Agent 1. Built with scene-clip-analyzer + pro_reel_engine.
"""
import sys
sys.path.insert(0, "/home/pormzaxdth/ดาวน์โหลด/tt/fb_auto_clipper")
from pro_reel_engine import render_pro_reel

BASE = "/home/pormzaxdth/ดาวน์โหลด/tt/fb_auto_clipper"
WORK = f"{BASE}/work/pro_dec21/hk"
SRC = f"{WORK}/hk_case_raw.mp4"

cfg = {
    "work_dir": WORK,
    "out_mp4": f"{BASE}/queue/pending/PRO_hk_dec21_case_reel.mp4",
    "out_cover": f"{BASE}/queue/pending/PRO_hk_dec21_case_cover.png",
    "duration": 17.7,   # SRC 2.8 -> 20.5s (ends cleanly in 20.19-20.58s silence gap!)
    "credit_text": "Cr. โหนกระแส",
    "accent_rgb": (255, 140, 26),
    "title": (
        "ผัวปาไอโฟนทิ้งบ่อน้ำ!",
        "เมียสงสารเรียกกู้ภัยมางม",
        "เจอแต่เคส... พี่โดนหลอกแล้ว!",
    ),
    "main_src": SRC,
    "main_ss": 2.8,
    # Top: speaker inside right PiP (strictly borderless inner frame: y=392..750)
    # Synced punches to RMS energy peaks (raw t=4.4, 6.4, 8.2, 9.4, 15.4 -> offset -2.8s = 1.6, 3.6, 5.4, 6.6, 12.6s)
    "top_segments": [
        {
            "start": 0.0, "duration": 17.7,
            "crop": (448, 358, 1345, 392),
            "settle_at": 40,
            "punches": [108, 198, 378, 495],
        }
    ],
    # Bottom: 100% DIFFERENT borderless real evidence footage (inside white/blue frame!)
    # 0.0-6.5s: diver searching bushes at pond (SRC 6.0..12.5s)
    # 6.5-12.5s: orange rescuer holding up empty phone case (SRC 16.3..22.3s)
    # 12.5-17.7s: huge crisp close-up of empty iPhone case! (SRC 25.5..30.7s)
    "bot_segments": [
        {"src": SRC, "start": 6.0, "duration": 6.5, "crop": (720, 704, 115, 140), "slow": 1.0},
        {"src": SRC, "start": 16.3, "duration": 6.0, "crop": (720, 704, 140, 140), "slow": 1.0},
        {"src": SRC, "start": 25.5, "duration": 5.2, "crop": (720, 704, 290, 140), "slow": 1.0},
    ],
    "cold_top": {"src": SRC, "start": 17.5, "crop": (448, 358, 1345, 392)},
    "cold_bot": {"src": SRC, "start": 26.0, "crop": (720, 704, 290, 140)},
    "cover_top": (SRC, 17.5, (448, 358, 1345, 392)),
    "cover_bot": (SRC, 26.0, (720, 704, 290, 140)),
    # Kinetic pop-up stamps along seam (synced to exact spoken twists!)
    "popups": [
        {"text": "พี่โดนหลอกแล้วนะ!!", "rgb": (255, 224, 26), "start": 3.5, "end": 5.8, "angle": -3},
        {"text": "เป็นแค่เคสโทรศัพท์!!", "rgb": (255, 165, 20), "start": 7.6, "end": 10.2, "angle": 3},
        {"text": "เครื่องบิดออกไปแล้ว!!", "rgb": (255, 68, 51), "start": 14.9, "end": 17.3, "angle": -2},
    ],
    # Safe-zone Thai punchline captions (above y=1470!)
    "captions": [
        {"text": "กู้ภัยงมเจอเคส... บอกพี่โดนหลอกแล้ว!", "start": 1.5, "end": 5.4, "rgb": (255, 255, 255)},
        {"text": "เขาไม่ได้โยนโทรศัพท์ เป็นแค่เคสค่ะ!", "start": 5.6, "end": 9.8, "rgb": (255, 224, 26)},
        {"text": "ที่เห็นลอยผ่านหน้าไป = แค่เคส!", "start": 10.2, "end": 14.4, "rgb": (255, 255, 255)},
        {"text": "แต่โทรศัพท์น่ะ... บิดออกไปแล้ว!", "start": 14.7, "end": 17.4, "rgb": (255, 165, 20)},
    ],
    # Balanced real online SFX synced to audio peaks & visual cuts
    "sfx_events": [
        {"key": "impact", "ms": 0, "vol": 0.48},
        {"key": "shutter", "ms": 1240, "vol": 0.50},
        {"key": "whoosh", "ms": 1290, "vol": 0.36},
        {"key": "pop", "ms": 3500, "vol": 0.48},
        {"key": "whoosh", "ms": 6500, "vol": 0.32},
        {"key": "boom", "ms": 7600, "vol": 0.46},
        {"key": "scratch", "ms": 14750, "vol": 0.42},
        {"key": "boom", "ms": 14950, "vol": 0.48},
    ],
}

if __name__ == "__main__":
    render_pro_reel(cfg)
