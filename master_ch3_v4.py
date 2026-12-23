"""
Master Channel 3 / Viral News Reels Template (v4)
Based on 5 Facebook references (r1-r5) with:
- 0.00-1.50s Explosive Cold-Open (r4/r5 style): Full-Screen 9:16 peak hook + 3-line White-Orange-White title + real cinematic impact SFX
- 1.36-1.66s White Flash transition + real Camera Shutter & Whoosh SFX
- 1.50s+ Seamless 2-panel split-screen (100% topic-matched real visuals) + dynamic Full-Screen 9:16 cuts
- Real, widely-used online SFX (MyInstants + Mixkit in fb_auto_clipper/sfx/) — ZERO synthetic/AI SFX
"""

import os
import subprocess
from PIL import Image, ImageDraw, ImageFont, ImageEnhance

BASE_DIR = "/home/pormzaxdth/ดาวน์โหลด/tt/fb_auto_clipper"
FONT_PATH = "/home/pormzaxdth/.local/share/fonts/Kanit-Bold.ttf"
SFX_DIR = os.path.join(BASE_DIR, "sfx")
OUT_DIR = os.path.join(BASE_DIR, "queue/pending")
WORK = os.path.join(BASE_DIR, "work/dec10/ch3")

SFX = {
    "impact": os.path.join(SFX_DIR, "mixkit_impact_1.mp3"),
    "shutter": os.path.join(SFX_DIR, "camera_shutter.mp3"),
    "whoosh": os.path.join(SFX_DIR, "whoosh_pop.mp3"),
    "whoosh_big": os.path.join(SFX_DIR, "mixkit_whoosh_1.mp3"),
    "boom": os.path.join(SFX_DIR, "vine_boom.mp3"),
}

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(WORK, exist_ok=True)


def run(cmd):
    print(">>", " ".join(cmd) if isinstance(cmd, list) else cmd)
    subprocess.run(cmd, check=True)


def make_credit_overlay(path, text="CR : โหนกระแส"):
    img = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(FONT_PATH, 30)
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad_x, pad_y = 18, 8
    x1 = 1080 - 34 - tw - pad_x * 2
    y1 = 44
    x2 = 1080 - 34
    y2 = y1 + th + pad_y * 2 + 4
    draw.rounded_rectangle([x1, y1, x2, y2], radius=14, fill=(0, 0, 0, 150))
    draw.text((x1 + pad_x, y1 + pad_y - 2), text, font=font, fill=(255, 255, 255, 245))
    img.save(path)


def make_white_flash(path):
    Image.new("RGBA", (1080, 1920), (255, 255, 255, 255)).save(path)


def make_ch3_title_overlay(path, line1, line2, line3):
    """Exact Channel 3 (r4/r5) lower-center 3-line White-Orange-White bold outlined headline over smooth dark bottom scrim."""
    img = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    scrim_h = 740
    for i in range(scrim_h):
        y = 1920 - scrim_h + i
        alpha = int(230 * ((i / scrim_h) ** 1.25))
        draw.line([(0, y), (1080, y)], fill=(0, 0, 0, alpha))

    specs = [
        (line1, 90, (255, 255, 255, 255)),
        (line2, 72, (255, 140, 26, 255)),   # Channel 3 signature orange #FF8C1A
        (line3, 62, (255, 255, 255, 255)),
    ]

    rendered = []
    for txt, base_sz, col in specs:
        sz = base_sz
        while sz > 38:
            f = ImageFont.truetype(FONT_PATH, sz)
            bb = draw.textbbox((0, 0), txt, font=f, stroke_width=6)
            if (bb[2] - bb[0]) <= 980:
                break
            sz -= 4
        rendered.append((txt, f, col, bb[2] - bb[0], bb[3] - bb[1]))

    y_cur = 1310
    for txt, f, col, tw, th in rendered:
        x = (1080 - tw) // 2
        draw.text((x + 4, y_cur + 6), txt, font=f, fill=(0, 0, 0, 210), stroke_width=8, stroke_fill=(0, 0, 0, 210))
        draw.text((x, y_cur), txt, font=f, fill=col, stroke_width=6, stroke_fill=(0, 0, 0, 255))
        y_cur += th + 24

    img.save(path)


def build_sfx_audio_filter(base_a_idx, sfx_events, first_sfx_input_idx):
    """
    Build ffmpeg audio filter_complex mixing main dialogue with real online SFX at exact timestamps.
    sfx_events: list of (sfx_key, delay_sec, volume)
    Returns (extra_inputs, filter_str, out_label)
    """
    extra_inputs = []
    parts = [f"[{base_a_idx}:a]aformat=sample_rates=44100:channel_layouts=stereo,volume=1.08[amain]"]
    mix_labels = ["[amain]"]

    for i, (key, t_sec, vol) in enumerate(sfx_events):
        in_idx = first_sfx_input_idx + i
        extra_inputs.extend(["-i", SFX[key]])
        ms = int(round(t_sec * 1000))
        lbl = f"[sfx{i}]"
        parts.append(
            f"[{in_idx}:a]aformat=sample_rates=44100:channel_layouts=stereo,"
            f"volume={vol:.2f},adelay={ms}|{ms}{lbl}"
        )
        mix_labels.append(lbl)

    n_in = len(mix_labels)
    parts.append(
        f"{''.join(mix_labels)}amix=inputs={n_in}:duration=first:dropout_transition=0:normalize=0,"
        f"alimiter=limit=0.95:attack=5:release=50[aout]"
    )
    return extra_inputs, ";".join(parts), "[aout]"


def build_all_v4():
    for k, p in SFX.items():
        if not os.path.exists(p):
            raise FileNotFoundError(f"Missing real SFX: {p}")

    credit_png = os.path.join(WORK, "credit.png")
    white_png = os.path.join(WORK, "white_flash.png")
    make_credit_overlay(credit_png)
    make_white_flash(white_png)

    # ==========================================================================
    # CLIP 1 (v4): โยนบาปให้ย่า! ตร.วางทองปลอม 3 บาทค้ำหนี้ พี่หนุ่มสวน "กูยังเชื่อ!"
    # 0.00-1.50s: Explosive 1.5s Full-Screen Hook + Impact SFX
    # 1.36-1.66s: White Flash + Camera Shutter + Whoosh
    # 30.0s: Dynamic Full-Screen 9:16 cut + Vine Boom ("กูยังเชื่อ!")
    # 40.0s: Whoosh back to 2-panel split-screen
    # ==========================================================================
    t1_png = os.path.join(WORK, "title1_v4.png")
    make_ch3_title_overlay(t1_png, "โยนบาปให้ย่า!", "ตร.วางทองปลอม 3 บาทค้ำหนี้", "พี่หนุ่มสวนยับ “กูยังเชื่อ!”")

    sfx1_events = [
        ("impact", 0.00, 0.55),
        ("shutter", 1.38, 0.65),
        ("whoosh", 1.42, 0.45),
        ("boom", 30.00, 0.55),
        ("whoosh", 40.00, 0.42),
    ]
    sfx1_inputs, sfx1_filter, aout1 = build_sfx_audio_filter(0, sfx1_events, 6)

    v1_filter = (
        "[0:v]split=2[s_top][s_full];"
        "[s_top]crop=960:768:0:45,scale=1080:864:flags=lanczos,setsar=1[top];"
        "[2:v]scale=1188:-1,zoompan=z='min(zoom+0.00035,1.08)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1056:fps=30,setsar=1[bot];"
        "[top][bot]vstack=inputs=2[splitv];"
        "[s_full]crop=520:924:220:40,scale=1080:1920:flags=lanczos,setsar=1[fullv];"
        "[splitv][fullv]overlay=0:0:enable='between(t,30,40)'[body];"
        "[1:v]crop=520:924:220:40,scale=1080:1920:flags=lanczos,setsar=1,setpts=PTS-STARTPTS[cold];"
        "[body][cold]overlay=0:0:enable='lt(t,1.50)':eof_action=pass[with_cold];"
        "[4:v]format=rgba[title];"
        "[with_cold][title]overlay=0:0:enable='lt(t,1.50)':eof_action=pass[with_title];"
        "[5:v]format=rgba,fade=t=in:st=1.36:d=0.14:alpha=1,fade=t=out:st=1.50:d=0.16:alpha=1[flash];"
        "[with_title][flash]overlay=0:0:eof_action=pass[with_flash];"
        "[with_flash][3:v]overlay=0:0:shortest=1[vout]"
    )

    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
        "-ss", "2.0", "-t", "75.5", "-i", os.path.join(BASE_DIR, "work/dec10/seg_gold_yaya.mp4"),
        "-ss", "33.5", "-t", "1.7", "-i", os.path.join(BASE_DIR, "work/dec10/seg_gold_yaya.mp4"),
        "-loop", "1", "-t", "75.5", "-i", os.path.join(WORK, "c1_bot_clean.png"),
        "-loop", "1", "-t", "75.5", "-i", credit_png,
        "-loop", "1", "-t", "1.6", "-i", t1_png,
        "-loop", "1", "-t", "1.8", "-i", white_png,
        *sfx1_inputs,
        "-filter_complex", f"{v1_filter};{sfx1_filter}",
        "-map", "[vout]", "-map", aout1,
        "-c:v", "libx264", "-preset", "fast", "-crf", "21", "-pix_fmt", "yuv420p", "-r", "30",
        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
        os.path.join(OUT_DIR, "ep2342_clip1_gold_yaya_reel.mp4"),
    ])

    # ==========================================================================
    # CLIP 2 (v4): พี่หนุ่มร้อง "อุ๊ยตาย!!" ตร.อ้างพระทองคำ 250,000 เช็กราคาจริงเหลือ 3,000
    # 0.00-1.50s: Explosive 1.5s Full-Screen Hook (พี่หนุ่ม holding red box) + Impact SFX
    # 1.36-1.66s: White Flash + Camera Shutter + Whoosh
    # 38.0s: Reveal real price sheet "ชุดละ 3,000 บาท" + Vine Boom + Whoosh!
    # ==========================================================================
    t2_png = os.path.join(WORK, "title2_v4.png")
    make_ch3_title_overlay(t2_png, "พี่หนุ่มร้อง “อุ๊ยตาย!!”", "ตร.อ้างพระทองคำ 250,000", "เช็กราคาจริงเหลือแค่ 3,000")

    sfx2_events = [
        ("impact", 0.00, 0.55),
        ("shutter", 1.38, 0.65),
        ("whoosh", 1.42, 0.45),
        ("whoosh", 37.90, 0.45),
        ("boom", 38.00, 0.60),
    ]
    sfx2_inputs, sfx2_filter, aout2 = build_sfx_audio_filter(0, sfx2_events, 7)

    v2_filter = (
        "[0:v]crop=1160:928:260:40,scale=1080:864:flags=lanczos,setsar=1[top];"
        "[2:v]scale=1188:-1,zoompan=z='min(zoom+0.0004,1.08)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1056:fps=30,setsar=1[b1];"
        "[3:v]scale=1188:-1,zoompan=z='min(zoom+0.0004,1.08)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1056:fps=30,setsar=1[b2];"
        "[b1][b2]overlay=0:0:enable='gte(t,38)'[bot];"
        "[top][bot]vstack=inputs=2[body];"
        "[1:v]crop=608:1080:400:0,scale=1080:1920:flags=lanczos,setsar=1,setpts=PTS-STARTPTS[cold];"
        "[body][cold]overlay=0:0:enable='lt(t,1.50)':eof_action=pass[with_cold];"
        "[5:v]format=rgba[title];"
        "[with_cold][title]overlay=0:0:enable='lt(t,1.50)':eof_action=pass[with_title];"
        "[6:v]format=rgba,fade=t=in:st=1.36:d=0.14:alpha=1,fade=t=out:st=1.50:d=0.16:alpha=1[flash];"
        "[with_title][flash]overlay=0:0:eof_action=pass[with_flash];"
        "[with_flash][4:v]overlay=0:0:shortest=1[vout]"
    )

    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
        "-ss", "3.0", "-t", "70.0", "-i", os.path.join(WORK, "seg2_amulet.mp4"),
        "-ss", "29.5", "-t", "1.7", "-i", os.path.join(WORK, "seg2_amulet.mp4"),
        "-loop", "1", "-t", "70.0", "-i", os.path.join(WORK, "c2_bot1_clean.png"),
        "-loop", "1", "-t", "70.0", "-i", os.path.join(WORK, "c2_bot2_clean.png"),
        "-loop", "1", "-t", "70.0", "-i", credit_png,
        "-loop", "1", "-t", "1.6", "-i", t2_png,
        "-loop", "1", "-t", "1.8", "-i", white_png,
        *sfx2_inputs,
        "-filter_complex", f"{v2_filter};{sfx2_filter}",
        "-map", "[vout]", "-map", aout2,
        "-c:v", "libx264", "-preset", "fast", "-crf", "21", "-pix_fmt", "yuv420p", "-r", "30",
        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
        os.path.join(OUT_DIR, "ep2342_clip2_amulet_250k_reel.mp4"),
    ])

    # ==========================================================================
    # CLIP 3 (v4): กรรชัยแฉเล่ห์ ตร.ไซเบอร์ หลอกพิมพ์ "ดอก 3%" ในสลิป พลิกคดีฉ้อโกงเป็นแพ่ง
    # 0.00-1.50s: Explosive 1.5s Full-Screen Hook + Impact SFX
    # 1.36-1.66s: White Flash + Camera Shutter + Whoosh
    # 51.5s: Cut to Full-Screen ทนายแก้ว + Whoosh
    # 54.0s: Cut to Full-Screen พี่หนุ่ม + Vine Boom!
    # ==========================================================================
    t3_png = os.path.join(WORK, "title3_v4.png")
    make_ch3_title_overlay(t3_png, "กรรชัยแฉเล่ห์ ตร.ไซเบอร์!", "หลอกพิมพ์ “ดอก 3%” ในสลิป", "จงใจพลิกคดีฉ้อโกงเป็นแพ่ง")

    sfx3_events = [
        ("impact", 0.00, 0.55),
        ("shutter", 1.38, 0.65),
        ("whoosh", 1.42, 0.45),
        ("whoosh", 51.50, 0.42),
        ("boom", 54.00, 0.52),
    ]
    sfx3_inputs, sfx3_filter, aout3 = build_sfx_audio_filter(0, sfx3_events, 5)

    v3_filter = (
        "[0:v]split=5[s_pip][s_slip][s_tk][s_num][s_vic];"
        "[s_pip]crop=680:400:1170:380,scale=1080:864:flags=lanczos,setsar=1[top];"
        "[s_slip]crop=920:900:150:10,scale=1080:1056:flags=lanczos,setsar=1[bot];"
        "[top][bot]vstack=inputs=2[splitv];"
        "[s_tk]crop=608:1080:560:0,scale=1080:1920:flags=lanczos,setsar=1[f_tk];"
        "[s_num]crop=608:1080:280:0,scale=1080:1920:flags=lanczos,setsar=1[f_num];"
        "[s_vic]crop=608:1080:160:0,scale=1080:1920:flags=lanczos,setsar=1[f_vic];"
        "[splitv][f_tk]overlay=0:0:enable='between(t,51.5,54.0)'[b1];"
        "[b1][f_num]overlay=0:0:enable='between(t,54.0,57.5)'[b2];"
        "[b2][f_vic]overlay=0:0:enable='gte(t,57.5)'[body];"
        "[1:v]crop=608:1080:280:0,scale=1080:1920:flags=lanczos,setsar=1,setpts=PTS-STARTPTS[cold];"
        "[body][cold]overlay=0:0:enable='lt(t,1.50)':eof_action=pass[with_cold];"
        "[3:v]format=rgba[title];"
        "[with_cold][title]overlay=0:0:enable='lt(t,1.50)':eof_action=pass[with_title];"
        "[4:v]format=rgba,fade=t=in:st=1.36:d=0.14:alpha=1,fade=t=out:st=1.50:d=0.16:alpha=1[flash];"
        "[with_title][flash]overlay=0:0:eof_action=pass[with_flash];"
        "[with_flash][2:v]overlay=0:0:shortest=1[vout]"
    )

    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
        "-ss", "1.0", "-t", "63.0", "-i", os.path.join(WORK, "seg3_interest.mp4"),
        "-ss", "55.5", "-t", "1.7", "-i", os.path.join(WORK, "seg3_interest.mp4"),
        "-loop", "1", "-t", "63.0", "-i", credit_png,
        "-loop", "1", "-t", "1.6", "-i", t3_png,
        "-loop", "1", "-t", "1.8", "-i", white_png,
        *sfx3_inputs,
        "-filter_complex", f"{v3_filter};{sfx3_filter}",
        "-map", "[vout]", "-map", aout3,
        "-c:v", "libx264", "-preset", "fast", "-crf", "21", "-pix_fmt", "yuv420p", "-r", "30",
        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
        os.path.join(OUT_DIR, "ep2342_clip3_interest_3pct_reel.mp4"),
    ])

    print("ALL 3 CLIPS (v4 MASTER TEMPLATE + REAL ONLINE SFX) BUILT SUCCESSFULLY!")


if __name__ == "__main__":
    build_all_v4()
