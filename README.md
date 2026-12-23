# fb-auto-clipper

Pipeline สำหรับคัดช็อตเด็ด วิเคราะห์ฉาก และเรนเดอร์คลิปสั้นแนวตั้ง **9:16 (`1080×1920`, 30fps, H.264/AAC)** สำหรับ Facebook Reels (ความยาว 15–21 วินาที) พร้อมปกและเสียงมาตรฐาน `-14 LUFS`

## โครงสร้างหลัก
- `scene_analyzer.py` — วิเคราะห์ฉากอัตโนมัติ (รอยตัดฉาก, ช่องเงียบกันตัดคำขาด, พีคพลังงานเสียง RMS, และตรวจอัตราส่วน upscale ≤ 1.6x)
- `pro_reel_engine.py` — เอนจินเรนเดอร์แนวตั้งแบบโปร:
  - Split-screen 45/55 (บน = คนพูด, ล่าง = ฟุตเทจประกอบคนละภาพไร้ขอบ)
  - Safe Zone กันบังปุ่ม FB/TikTok (`y ≤ 1470`)
  - เส้นคั่นกลางพร้อมเงา, ป๊อปอัปเด้งนุ่มนวล, ซับเน้นคำ, เกรดสี Top/Bottom ให้กลมกลืน
  - ปรับความดังเสียง `loudnorm=I=-14:TP=-1.5:LRA=11` + `afade=t=out` ท้ายคลิป
- `skills/scene-clip-analyzer/SKILL.md` — คู่มือและเกณฑ์ให้คะแนนคลิปไวรัล 100 คะแนน
- `recipes/` — สคริปต์ตัวอย่าง (`build_pro_hk.py`, `build_pro_zaap3.py`, `build_pro_gun.py`)
- `sfx/` — คลังเอฟเฟกต์เสียงออนไลน์จริง
- `master_ch3_v4.py`, `clip_analyzer.py`, `run_pipeline.py`, `title_renderer.py`, `video_composer.py`, `fb_publisher.py` — โมดูลรุ่นก่อนและระบบช่วยเผยแพร่

## การใช้งาน
```bash
# 1. วิเคราะห์ฉาก / ช่องเงียบ / พีคเสียง
python3 scene_analyzer.py input.mp4 --out analysis.json

# 2. เรนเดอร์ Reel จาก recipe
python3 recipes/build_pro_hk.py
```

## หมายเหตุ
- ไฟล์วิดีโอ/งานเรนเดอร์ขนาดใหญ่ใน `work/` และ `queue/` ถูกข้ามใน `.gitignore`
- ตั้งค่า environment variables จาก `config.example.env` (อย่า commit ไฟล์ `.env` จริง)
