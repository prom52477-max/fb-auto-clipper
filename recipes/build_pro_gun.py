#!/usr/bin/env python3
"""
PRO Reel #3: กัน จอมพลัง × กระทรวงยุติธรรม (21 ธ.ค. 69) — 95/100 by Scout Agent 2
"จะอายัดจะปิด...ตามสบายเลย! กัน จอมพลัง ฟาดเดือดปมมูลนิธิ พาคนกลับบ้านไปเยอะแล้ว!"
TRUE NATIVE 1920x1080 FULL-SCREEN (0.94x Top, 1.12x Bottom — ZERO blur, ZERO logos!)
"""
import sys
sys.path.insert(0, "/home/pormzaxdth/ดาวน์โหลด/tt/fb_auto_clipper")
from pro_reel_engine import render_pro_reel

BASE = "/home/pormzaxdth/ดาวน์โหลด/tt/fb_auto_clipper"
WORK = f"{BASE}/work/pro_dec21/gun"
SRC_MAIN = f"{WORK}/gun_main.mp4"
SRC_BROLL = f"{WORK}/gun_broll.mp4"

cfg = {
    "work_dir": WORK,
    "out_mp4": f"{BASE}/queue/pending/PRO_gun_dec21_freeze_reel.mp4",
    "out_cover": f"{BASE}/queue/pending/PRO_gun_dec21_freeze_cover.png",
    "duration": 16.5,   # SRC 1.8 -> 18.3s (ends cleanly in 18.08-20.49s silence gap!)
    "credit_text": "Cr. PPTV HD 36",
    "accent_rgb": (255, 118, 28),
    "title": (
        "จะอายัดจะปิด...ตามสบายเลย!",
        "กัน จอมพลัง ฟาดเดือดปมมูลนิธิ",
        "พาคนกลับบ้านไปเยอะแล้ว!!",
    ),
    "main_src": SRC_MAIN,
    "main_ss": 1.8,
    # Top: NATIVE 1080p press-scrum close-up of กัน จอมพลัง (ZERO PPTV/LIVE badges!)
    # Punches synced to exact RMS audio peaks: 4.2s(f126), 11.4s(f342), 14.0s(f420), 15.6s(f468)
    "top_segments": [
        {
            "start": 0.0, "duration": 16.5,
            "crop": (1150, 920, 380, 140),
            "settle_at": 40,
            "punches": [126, 342, 420, 468],
        }
    ],
    # Bottom: 100% DIFFERENT full-screen 1080p reaction angle of กัน จอมพลัง + team at mics
    "bot_segments": [
        {"src": SRC_BROLL, "start": 2.0, "duration": 8.5, "crop": (960, 938, 455, 140), "slow": 1.0},
        {"src": SRC_BROLL, "start": 12.5, "duration": 8.0, "crop": (960, 938, 455, 140), "slow": 1.0},
    ],
    "cold_top": {"src": SRC_MAIN, "start": 13.8, "crop": (1150, 920, 380, 140)},
    "cold_bot": {"src": SRC_BROLL, "start": 5.0, "crop": (960, 938, 455, 140)},
    "cover_top": (SRC_MAIN, 13.8, (1150, 920, 380, 140)),
    "cover_bot": (SRC_BROLL, 5.0, (960, 938, 455, 140)),
    # Kinetic pop-up stamps along seam (synced to exact spoken punches!)
    "popups": [
        {"text": "พาคนกลับบ้านไปเยอะแล้ว!!", "rgb": (255, 224, 26), "start": 1.6, "end": 4.0, "angle": -2},
        {"text": "จะอายัดจะปิด?!", "rgb": (255, 140, 26), "start": 10.6, "end": 13.0, "angle": 3},
        {"text": "ทำไปได้เลย ตามสบาย!!", "rgb": (255, 68, 51), "start": 13.6, "end": 16.2, "angle": -3},
    ],
    # Safe-zone Thai captions (strictly above y=1470!)
    "captions": [
        {"text": "มันได้พาคนกลับบ้านไปเยอะแล้ว...", "start": 1.4, "end": 4.2, "rgb": (255, 255, 255)},
        {"text": "ภัยพิบัติต่างๆ ทำหน้าที่เต็มที่แล้ว", "start": 4.6, "end": 9.8, "rgb": (255, 224, 26)},
        {"text": "เพราะฉะนั้นวันนี้ จะอายัด จะปิด...", "start": 10.4, "end": 13.3, "rgb": (255, 255, 255)},
        {"text": "ทำไปได้เลยครับ... ตามสบายเลย!", "start": 13.6, "end": 16.3, "rgb": (255, 165, 20)},
    ],
    "sfx_events": [
        {"key": "impact", "ms": 0, "vol": 0.48},
        {"key": "shutter", "ms": 1240, "vol": 0.50},
        {"key": "whoosh", "ms": 1290, "vol": 0.36},
        {"key": "whoosh", "ms": 8450, "vol": 0.30},
        {"key": "boom", "ms": 10600, "vol": 0.44},
        {"key": "cinematic", "ms": 13400, "vol": 0.30},
        {"key": "boom", "ms": 13800, "vol": 0.48},
    ],
}

if __name__ == "__main__":
    render_pro_reel(cfg)
