#!/usr/bin/env python3
"""
PRO Reel #2: 3 แซ่บ 20 ธ.ค. 69 (NON-Hone-Krasae Comedy!) — 94/100 by Scout Agent 3
"แม่ชมเจอ 'เลอแคลร์' ในลิฟต์ คุยกันชิลๆ เพราะไม่รู้จัก ลูกชายช็อกถาม..ทำไมไม่ขอลายเซ็น!"
Native 1920x1080 multi-cam studio — ZERO blur, ZERO TV borders!
"""
import sys
sys.path.insert(0, "/home/pormzaxdth/ดาวน์โหลด/tt/fb_auto_clipper")
from pro_reel_engine import render_pro_reel

BASE = "/home/pormzaxdth/ดาวน์โหลด/tt/fb_auto_clipper"
WORK = f"{BASE}/work/pro_dec21/zaap3"
SRC = f"{WORK}/zaap3_leclerc_raw.mp4"

cfg = {
    "work_dir": WORK,
    "out_mp4": f"{BASE}/queue/pending/PRO_zaap3_dec20_leclerc_reel.mp4",
    "out_cover": f"{BASE}/queue/pending/PRO_zaap3_dec20_leclerc_cover.png",
    "duration": 20.4,   # SRC 4.6 -> 25.0s (clean cut start, ends cleanly after "เอาการ์ดไปให้เซ็น!")
    "credit_text": "Cr. Polyplus Entertainment",
    "accent_rgb": (255, 82, 128),  # Warm coral-pink accent matching 3 แซ่บ vibe!
    "title": (
        "แม่ชมเจอ 'เลอแคลร์' ในลิฟต์",
        "คุยกันชิลๆ เพราะไม่รู้จัก!",
        "ลูกชายช็อก..ทำไมไม่ขอลายเซ็น",
    ),
    "main_src": SRC,
    "main_ss": 4.6,
    # Top: native 1080p clean studio crop (0.94x downscale = RAZOR SHARP!)
    "top_segments": [
        {
            "start": 0.0, "duration": 7.2,
            "crop": (1150, 920, 420, 70),
            "settle_at": 40,
            "punches": [135],
        },
        {
            "start": 7.2, "duration": 13.2,
            "crop": (1150, 920, 480, 70),
            "punches": [120, 225, 360],
        },
    ],
    # Bottom: 100% DIFFERENT angles from zaap3_leclerc_raw.mp4 (holding up Charles Leclerc's photo!)
    "bot_segments": [
        {"src": SRC, "start": 2.8, "duration": 5.5, "crop": (980, 958, 490, 50), "slow": 3.0},
        {"src": SRC, "start": 12.2, "duration": 9.0, "crop": (1000, 978, 420, 50), "slow": 1.0},
        {"src": SRC, "start": 26.5, "duration": 5.9, "crop": (980, 958, 470, 50), "slow": 1.3},
    ],
    "cold_top": {"src": SRC, "start": 5.0, "crop": (1150, 920, 420, 70)},
    "cold_bot": {"src": SRC, "start": 15.0, "crop": (1000, 978, 420, 50)},
    "cover_top": (SRC, 5.0, (1150, 920, 420, 70)),
    "cover_bot": (SRC, 15.0, (1000, 978, 420, 50)),
    # Kinetic pop-up stamps synced to actual RMS audio peaks (15.8s -> +11.2s, 19.4s -> +14.8s!)
    "popups": [
        {"text": "ไม่รู้ว่าแกเป็นใคร!!", "rgb": (255, 224, 26), "start": 7.6, "end": 10.2, "angle": -3},
        {"text": "ทำไมไม่ขอลายเซ็น?!", "rgb": (255, 100, 140), "start": 14.5, "end": 17.2, "angle": 3},
        {"text": "ถ้าแม่รู้จะเอาการ์ดไปเซ็น!", "rgb": (255, 224, 26), "start": 17.8, "end": 20.1, "angle": -2},
    ],
    # Safe-zone Thai captions (strictly above y=1470!)
    "captions": [
        {"text": "แม่เจอเขาที่คานในลิฟต์... เขาก็เซย์ไฮ", "start": 1.5, "end": 5.6, "rgb": (255, 255, 255)},
        {"text": "แม่ก็คุยไปงั้น... ไม่รู้ว่าแกเป็นใคร!", "start": 6.4, "end": 10.6, "rgb": (255, 224, 26)},
        {"text": "มารู้ตอนหลัง อ๋อ! คนนี้ใช่ค่ะลูก", "start": 11.2, "end": 14.2, "rgb": (255, 255, 255)},
        {"text": "แม่ไม่เอาเปเปอร์ไปเซ็นให้ผมอ่ะ!", "start": 14.5, "end": 17.4, "rgb": (255, 165, 20)},
        {"text": "ก็แม่ไม่รู้ ถ้ารู้จะเอาการ์ดไปให้เซ็น!", "start": 17.6, "end": 20.2, "rgb": (255, 255, 255)},
    ],
    "sfx_events": [
        {"key": "impact", "ms": 0, "vol": 0.45},
        {"key": "shutter", "ms": 1240, "vol": 0.48},
        {"key": "whoosh", "ms": 1290, "vol": 0.34},
        {"key": "pop", "ms": 7600, "vol": 0.48},
        {"key": "scratch", "ms": 14350, "vol": 0.38},
        {"key": "boom", "ms": 14550, "vol": 0.44},
        {"key": "wow", "ms": 18200, "vol": 0.32},
    ],
}

if __name__ == "__main__":
    render_pro_reel(cfg)
