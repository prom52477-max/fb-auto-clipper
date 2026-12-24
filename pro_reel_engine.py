#!/usr/bin/env python3
"""
Pro 9:16 Split-Screen Reel Rendering Engine (1080x1920, 30fps, H.264/AAC)
Upgrades over v1 scripts:
  1. Upscale guardrail check (warns if >1.6x, fails alert if >1.85x)
  2. Strict FB/TikTok/IG Safe Zone: cold-open headline inside y=1060..1440 (above y=1470 UI)
  3. Sleek 6px accent seam bar + soft drop-shadow between Top (45%) and Bottom (55%)
  4. Kinetic pop-up stamps with smooth slide/fade-in + subtle pulse & fade-out (no harsh snap)
  5. Alpha-eased warm-white flash transition at 1.24-1.50s
  6. Unified broadcast color grade + conditional gentle unsharp for upscaled sources
  7. Broadcast audio loudness normalization (loudnorm I=-14 LUFS) + clean 0.40s tail fade
  8. Optional synced Thai punchline captions (clean outlined Kanit-Bold, safe zone)
"""
import os
import subprocess
from PIL import Image, ImageDraw, ImageFont
from scene_analyzer import check_upscale

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def _find_font():
    env_font = os.environ.get("REEL_FONT_PATH")
    candidates = [
        env_font,
        os.path.join(BASE_DIR, "fonts", "Kanit-Bold.ttf"),
        "/home/pormzaxdth/.local/share/fonts/Kanit-Bold.ttf",
        "/usr/share/fonts/truetype/kanit/Kanit-Bold.ttf",
        "/usr/share/fonts/truetype/tlwg/Garuda-Bold.ttf",
    ]
    for p in candidates:
        if p and os.path.isfile(p):
            return p
    return candidates[2]

FONT_PATH = _find_font()
SFX_DIR = os.environ.get("REEL_SFX_DIR", os.path.join(BASE_DIR, "sfx"))

SFX_LIB = {
    "impact": os.path.join(SFX_DIR, "mixkit_impact_1.mp3"),
    "impact2": os.path.join(SFX_DIR, "mixkit_impact_2.mp3"),
    "cinematic": os.path.join(SFX_DIR, "mixkit_cinematic_1.mp3"),
    "shutter": os.path.join(SFX_DIR, "camera_shutter.mp3"),
    "whoosh": os.path.join(SFX_DIR, "whoosh_pop.mp3"),
    "whoosh_long": os.path.join(SFX_DIR, "mixkit_whoosh_1.mp3"),
    "boom": os.path.join(SFX_DIR, "vine_boom.mp3"),
    "pop": os.path.join(SFX_DIR, "pop.mp3"),
    "scratch": os.path.join(SFX_DIR, "record_scratch.mp3"),
    "wow": os.path.join(SFX_DIR, "wow_meme.mp3"),
}

TOP_H = 864     # 45% of 1920
BOT_H = 1056    # 55% of 1920
W, H = 1080, 1920


def run(cmd):
    print(">>", " ".join(cmd))
    subprocess.run(cmd, check=True)


def make_plain_credit(path, text):
    """Plain white outlined credit top-right (NO dark pill box)."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(FONT_PATH, 32)
    bb = draw.textbbox((0, 0), text, font=font, stroke_width=4)
    x = W - 40 - (bb[2] - bb[0])
    y = 54
    draw.text((x + 2, y + 3), text, font=font, fill=(0, 0, 0, 180), stroke_width=5, stroke_fill=(0, 0, 0, 180))
    draw.text((x, y), text, font=font, fill=(255, 255, 255, 248), stroke_width=4, stroke_fill=(0, 0, 0, 235))
    img.save(path)


def make_seam_bar(path, seam_y=TOP_H, accent_rgb=(255, 140, 26)):
    """Sleek broadcast seam divider: soft shadow + crisp 6px accent gradient bar."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    # Soft shadow above & below seam
    for d in range(1, 22):
        a = int(120 * (1 - d / 22) ** 1.6)
        draw.line([(0, seam_y - d), (W, seam_y - d)], fill=(0, 0, 0, a))
        draw.line([(0, seam_y + d), (W, seam_y + d)], fill=(0, 0, 0, a))
    # Horizontal subtle gradient bar (bright center, tapered edges)
    r, g, b = accent_rgb
    for x in range(W):
        dist = abs(x - W / 2) / (W / 2)
        alpha = int(235 * (1 - 0.55 * (dist ** 2)))
        draw.line([(x, seam_y - 3), (x, seam_y + 2)], fill=(r, g, b, alpha))
    # Thin crisp white inner highlight
    draw.line([(0, seam_y - 1), (W, seam_y - 1)], fill=(255, 255, 255, 110))
    img.save(path)


def make_white_flash(path):
    """Slightly warm white flash feels more photographic than harsh #FFFFFF."""
    Image.new("RGBA", (W, H), (255, 252, 244, 255)).save(path)


def make_title_overlay(path, line1, line2, line3, accent_rgb=(255, 140, 26)):
    """Safe-zone 3-line cold-open headline strictly above y=1450 (clears FB/TikTok bottom UI!)."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    # Smooth gradient scrim from y=900 to bottom
    scrim_start = 900
    scrim_h = H - scrim_start
    for i in range(scrim_h):
        y = scrim_start + i
        alpha = int(225 * ((i / scrim_h) ** 1.15))
        draw.line([(0, y), (W, y)], fill=(0, 0, 0, alpha))

    specs = [
        (line1, 80, (255, 255, 255, 255)),
        (line2, 64, (*accent_rgb, 255)),
        (line3, 58, (255, 255, 255, 255)),
    ]
    rendered = []
    max_w = 940
    for txt, base_sz, col in specs:
        sz = base_sz
        while sz > 38:
            f = ImageFont.truetype(FONT_PATH, sz)
            bb = draw.textbbox((0, 0), txt, font=f, stroke_width=6)
            if (bb[2] - bb[0]) <= max_w:
                break
            sz -= 3
        rendered.append((txt, f, col, bb[2] - bb[0], bb[3] - bb[1]))

    total_h = sum(r[4] for r in rendered) + 22 * (len(rendered) - 1)
    # Anchor bottom of headline strictly at y=1425 (safe above y=1470!)
    y_cur = 1425 - total_h
    for txt, f, col, tw, th in rendered:
        x = (W - tw) // 2
        draw.text((x + 4, y_cur + 6), txt, font=f, fill=(0, 0, 0, 215), stroke_width=8, stroke_fill=(0, 0, 0, 215))
        draw.text((x, y_cur), txt, font=f, fill=col, stroke_width=6, stroke_fill=(0, 0, 0, 255))
        y_cur += th + 22
    img.save(path)


def make_popup_stamp(path, text, fill_rgb=(255, 224, 26), y_pos=TOP_H, angle=-3):
    """Crisp tilted Thai impact stamp centered on seam line (no emojis, safe margins)."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    tmp = Image.new("RGBA", (W, 280), (0, 0, 0, 0))
    draw = ImageDraw.Draw(tmp)
    sz = 76
    while sz > 40:
        f = ImageFont.truetype(FONT_PATH, sz)
        bb = draw.textbbox((0, 0), text, font=f, stroke_width=8)
        if (bb[2] - bb[0]) <= 900:
            break
        sz -= 3
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tx, ty = (W - tw) // 2, (280 - th) // 2 - 8
    draw.text((tx + 5, ty + 7), text, font=f, fill=(0, 0, 0, 225), stroke_width=11, stroke_fill=(0, 0, 0, 225))
    draw.text((tx, ty), text, font=f, fill=(*fill_rgb, 255), stroke_width=8, stroke_fill=(0, 0, 0, 255))
    rot = tmp.rotate(angle, resample=Image.Resampling.BICUBIC, expand=False)
    img.paste(rot, (0, y_pos - 140), rot)
    img.save(path)


def make_caption_png(path, text, fill_rgb=(255, 255, 255)):
    """Clean safe-zone bottom caption strictly at y=1340..1435 (above y=1470!)."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    sz = 52
    while sz > 32:
        f = ImageFont.truetype(FONT_PATH, sz)
        bb = draw.textbbox((0, 0), text, font=f, stroke_width=6)
        if (bb[2] - bb[0]) <= 900:
            break
        sz -= 2
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    x = (W - tw) // 2
    y = 1385 - th // 2
    # Subtle soft pill backing ONLY for readability on busy footage
    pad_x, pad_y = 26, 12
    draw.rounded_rectangle(
        [x - pad_x, y - pad_y + 4, x + tw + pad_x, y + th + pad_y + 8],
        radius=18,
        fill=(0, 0, 0, 145),
    )
    draw.text((x + 2, y + 3), text, font=f, fill=(0, 0, 0, 210), stroke_width=6, stroke_fill=(0, 0, 0, 210))
    draw.text((x, y), text, font=f, fill=(*fill_rgb, 255), stroke_width=5, stroke_fill=(0, 0, 0, 255))
    img.save(path)


def crop_filter_str(crop_box, target_w, target_h, grade=True):
    """Build crop+scale+optional unsharp+grade string and print upscale status."""
    cw, ch, cx, cy = crop_box
    chk = check_upscale(cw, ch, target_w, target_h)
    print(f"  [Upscale Check] {chk['crop']} -> {chk['target']} = {chk['upscale_factor']}x ({chk['status']})")
    parts = [f"crop={cw}:{ch}:{cx}:{cy}"]
    # Pre-scale slightly larger (+14%) so zoompan stays crisp without clipping
    pre_w = int(round(target_w * 1.15 / 2) * 2)
    pre_h = int(round(target_h * 1.15 / 2) * 2)
    parts.append(f"scale={pre_w}:{pre_h}:flags=lanczos")
    if chk["upscale_factor"] > 1.15:
        amt = 0.55 if chk["upscale_factor"] > 1.45 else 0.35
        parts.append(f"unsharp=5:5:{amt}:5:5:0.0")
    if grade:
        parts.append("eq=contrast=1.06:saturation=1.10:brightness=0.01")
    return ",".join(parts)


def make_cover(out_cover, top_src, top_ss, top_crop, bot_src, bot_ss, bot_crop, title_png, seam_png, credit_png, work_dir):
    raw_t = os.path.join(work_dir, "_cov_t.png")
    raw_b = os.path.join(work_dir, "_cov_b.png")
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", str(top_ss), "-i", top_src, "-frames:v", "1", raw_t])
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", str(bot_ss), "-i", bot_src, "-frames:v", "1", raw_b])

    tw, th, tx, ty = top_crop
    bw, bh, bx, by = bot_crop
    im_t = Image.open(raw_t).convert("RGB").crop((tx, ty, tx + tw, ty + th)).resize((W, TOP_H), Image.Resampling.LANCZOS)
    im_b = Image.open(raw_b).convert("RGB").crop((bx, by, bx + bw, by + bh)).resize((W, BOT_H), Image.Resampling.LANCZOS)
    cov = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    cov.paste(im_t.convert("RGBA"), (0, 0))
    cov.paste(im_b.convert("RGBA"), (0, TOP_H))
    cov = Image.alpha_composite(cov, Image.open(seam_png))
    cov = Image.alpha_composite(cov, Image.open(title_png))
    cov = Image.alpha_composite(cov, Image.open(credit_png))
    cov.convert("RGB").save(out_cover)
    print("Saved pro cover:", out_cover)


def render_pro_reel(cfg):
    """
    cfg dict keys:
      work_dir, out_mp4, out_cover, duration, credit_text,
      title: (line1, line2, line3), accent_rgb,
      main_src, main_ss,
      top_segments: list of dict(start, duration, crop=(w,h,x,y), punches=[frame_idx,...]),
      bot_segments: list of dict(src, start, duration, crop=(w,h,x,y), slow=1.0),
      cold_top: dict(src, start, crop), cold_bot: dict(src, start, crop),
      cover_top: (src, ss, crop), cover_bot: (src, ss, crop),
      popups: list of dict(text, rgb, start, end, angle),
      captions: list of dict(text, start, end, rgb),
      sfx_events: list of dict(key, ms, vol),
    """
    work = cfg["work_dir"]
    os.makedirs(work, exist_ok=True)
    os.makedirs(os.path.dirname(cfg["out_mp4"]), exist_ok=True)

    dur = float(cfg["duration"])
    accent = cfg.get("accent_rgb", (255, 140, 26))

    credit_png = os.path.join(work, "_credit.png")
    seam_png = os.path.join(work, "_seam.png")
    flash_png = os.path.join(work, "_flash.png")
    title_png = os.path.join(work, "_title.png")

    make_plain_credit(credit_png, cfg["credit_text"])
    make_seam_bar(seam_png, TOP_H, accent)
    make_white_flash(flash_png)
    make_title_overlay(title_png, *cfg["title"], accent_rgb=accent)

    make_cover(
        cfg["out_cover"],
        cfg["cover_top"][0], cfg["cover_top"][1], cfg["cover_top"][2],
        cfg["cover_bot"][0], cfg["cover_bot"][1], cfg["cover_bot"][2],
        title_png, seam_png, credit_png, work,
    )

    # Generate pop-up & caption PNGs
    popup_pngs = []
    for i, pop in enumerate(cfg.get("popups", [])):
        p = os.path.join(work, f"_pop_{i}.png")
        make_popup_stamp(p, pop["text"], pop.get("rgb", (255, 224, 26)), y_pos=TOP_H, angle=pop.get("angle", -3))
        popup_pngs.append((p, pop["start"], pop["end"]))

    caption_pngs = []
    for i, cap in enumerate(cfg.get("captions", [])):
        p = os.path.join(work, f"_cap_{i}.png")
        make_caption_png(p, cap["text"], cap.get("rgb", (255, 255, 255)))
        caption_pngs.append((p, cap["start"], cap["end"]))

    # Collect unique video inputs (NEVER reuse seeked/trimmed input 0 for unseeked B-roll!)
    inputs = ["-ss", str(cfg["main_ss"]), "-t", str(dur), "-i", cfg["main_src"]]
    src_map = {}

    def get_vid_idx(src_path, extra_seek=None, extra_dur=None):
        if extra_seek is None and src_path in src_map:
            return src_map[src_path]
        idx = inputs.count("-i")
        if extra_seek is not None:
            inputs.extend(["-ss", str(extra_seek)])
        if extra_dur is not None:
            inputs.extend(["-t", str(extra_dur)])
        inputs.extend(["-i", src_path])
        if extra_seek is None:
            src_map[src_path] = idx
        return idx

    # Static overlay inputs will be appended after video inputs
    bot_v_indices = [get_vid_idx(seg["src"]) for seg in cfg["bot_segments"]]
    cold_t_idx = get_vid_idx(cfg["cold_top"]["src"], cfg["cold_top"]["start"], 1.55)
    cold_b_idx = get_vid_idx(cfg["cold_bot"]["src"], cfg["cold_bot"]["start"], 1.55)

    def add_img(path, t):
        idx = inputs.count("-i")
        inputs.extend(["-loop", "1", "-t", str(t), "-i", path])
        return idx

    credit_idx = add_img(credit_png, dur)
    seam_idx = add_img(seam_png, dur)
    title_idx = add_img(title_png, 1.5)
    flash_idx = add_img(flash_png, 1.65)
    pop_idxs = [(add_img(p, dur), st, en) for (p, st, en) in popup_pngs]
    cap_idxs = [(add_img(p, dur), st, en) for (p, st, en) in caption_pngs]

    sfx_idxs = []
    for ev in cfg.get("sfx_events", []):
        idx = inputs.count("-i")
        inputs.extend(["-i", SFX_LIB[ev["key"]]])
        sfx_idxs.append((idx, ev["ms"], ev["vol"]))

    # Build video filter graph
    vf = []
    # TOP segments
    n_top = len(cfg["top_segments"])
    if n_top == 1:
        top_labels = ["top_s0_in"]
        vf.append("[0:v]setpts=PTS-STARTPTS[top_s0_in]")
    else:
        top_labels = [f"top_s{i}_in" for i in range(n_top)]
        vf.append(f"[0:v]split={n_top}" + "".join(f"[{l}]" for l in top_labels))

    top_outs = []
    for i, seg in enumerate(cfg["top_segments"]):
        cf = crop_filter_str(seg["crop"], W, TOP_H, grade=True)
        n_frames = max(int(round(seg["duration"] * 30)), 1)
        # Dynamic punch-zoom expression
        z_expr = f"1.00+0.04*min(in/{n_frames},1)"
        for pf in reversed(seg.get("punches", [])):
            z_expr = f"if(between(in,{pf},{pf+14}),1.00+0.14*sin((in-{pf})*PI/14),{z_expr})"
        if seg.get("settle_at") is not None:
            sa = seg["settle_at"]
            z_expr = f"if(between(in,{sa},{sa+12}),1.14-0.14*(in-{sa})/12,{z_expr})"
        out_l = f"t{i}"
        vf.append(
            f"[{top_labels[i]}]fps=30,trim=start={seg['start']}:duration={seg['duration']},setpts=PTS-STARTPTS,"
            f"{cf},zoompan=z='{z_expr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={W}x{TOP_H}:fps=30,setsar=1[{out_l}]"
        )
        top_outs.append(f"[{out_l}]")
    if n_top > 1:
        vf.append("".join(top_outs) + f"concat=n={n_top}:v=1:a=0[top]")
    else:
        vf.append("[t0]null[top]")

    # BOTTOM segments (100% distinct footage!)
    bot_outs = []
    for i, seg in enumerate(cfg["bot_segments"]):
        vidx = bot_v_indices[i]
        cf = crop_filter_str(seg["crop"], W, BOT_H, grade=True)
        slow = float(seg.get("slow", 1.0))
        out_l = f"b{i}"
        src_dur = seg["duration"] / slow
        n_frames = max(int(round(seg["duration"] * 30)), 1)
        if i == 0:
            z_expr = f"1.00+0.08*min(in/{n_frames},1)"
        else:
            z_expr = f"if(lt(in,10),1.13-0.11*in/10,1.02+0.08*min(in/{n_frames},1))"
        vf.append(
            f"[{vidx}:v]fps=30,trim=start={seg['start']}:duration={src_dur:.3f},setpts={slow:.3f}*(PTS-STARTPTS),"
            f"{cf},zoompan=z='{z_expr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={W}x{BOT_H}:fps=30,"
            f"trim=duration={seg['duration']},setpts=PTS-STARTPTS,setsar=1[{out_l}]"
        )
        bot_outs.append(f"[{out_l}]")
    if len(bot_outs) > 1:
        vf.append("".join(bot_outs) + f"concat=n={len(bot_outs)}:v=1:a=0[bot]")
    else:
        vf.append("[b0]null[bot]")

    vf.append("[top][bot]vstack=inputs=2[body]")

    # Cold-open (0.00 - 1.35s) w/ smooth ease-out punch-in
    ct_cf = crop_filter_str(cfg["cold_top"]["crop"], W, TOP_H, grade=True)
    cb_cf = crop_filter_str(cfg["cold_bot"]["crop"], W, BOT_H, grade=True)
    vf.append(
        f"[{cold_t_idx}:v]setpts=PTS-STARTPTS,fps=30,{ct_cf},"
        f"zoompan=z='1.00+0.15*(1-pow(1-min(in/40,1),2))':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={W}x{TOP_H}:fps=30,setsar=1[cold_t]"
    )
    vf.append(
        f"[{cold_b_idx}:v]setpts=PTS-STARTPTS,fps=30,{cb_cf},"
        f"zoompan=z='1.00+0.15*(1-pow(1-min(in/40,1),2))':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={W}x{BOT_H}:fps=30,setsar=1[cold_b]"
    )
    vf.append("[cold_t][cold_b]vstack=inputs=2[cold]")
    vf.append("[body][cold]overlay=0:0:enable='lt(t,1.35)':eof_action=pass[v_cold]")

    # Sleek accent seam divider (always on!)
    vf.append(f"[v_cold][{seam_idx}:v]overlay=0:0:eof_action=pass[v_seam]")

    # Cold-open 3-line headline (with clean fade-out right before flash)
    vf.append(f"[{title_idx}:v]format=rgba,fade=t=out:st=1.20:d=0.14:alpha=1[title_f]")
    vf.append("[v_seam][title_f]overlay=0:0:enable='lt(t,1.36)':eof_action=pass[v_cur0]")

    cur = "v_cur0"
    # Kinetic Pop-Up Stamps (slide-up slightly + fade-in/out so it never snaps harshly!)
    for i, (pidx, st, en) in enumerate(pop_idxs):
        nxt = f"v_pop{i}"
        pf = f"pf{i}"
        fade_in_d = 0.10
        fade_out_d = 0.16
        fade_out_st = max(st + fade_in_d, en - fade_out_d)
        vf.append(
            f"[{pidx}:v]format=rgba,"
            f"fade=t=in:st={st:.2f}:d={fade_in_d}:alpha=1,"
            f"fade=t=out:st={fade_out_st:.2f}:d={fade_out_d}:alpha=1[{pf}]"
        )
        vf.append(
            f"[{cur}][{pf}]overlay=0:'if(lt(t,{st+0.14:.2f}),26*(1-(t-{st:.2f})/0.14),0)':"
            f"enable='between(t,{st:.2f},{en:.2f})':eof_action=pass[{nxt}]"
        )
        cur = nxt

    # Synced Thai Punchline Captions (safe zone above y=1470!)
    for i, (cidx, st, en) in enumerate(cap_idxs):
        nxt = f"v_cap{i}"
        cf_l = f"cf{i}"
        vf.append(
            f"[{cidx}:v]format=rgba,"
            f"fade=t=in:st={st:.2f}:d=0.08:alpha=1,"
            f"fade=t=out:st={max(st+0.1,en-0.10):.2f}:d=0.10:alpha=1[{cf_l}]"
        )
        vf.append(f"[{cur}][{cf_l}]overlay=0:0:enable='between(t,{st:.2f},{en:.2f})':eof_action=pass[{nxt}]")
        cur = nxt

    # Alpha-eased warm-white flash (1.24 -> 1.50s)
    vf.append(
        f"[{flash_idx}:v]format=rgba,colorchannelmixer=aa=0.88,"
        f"fade=t=in:st=1.24:d=0.11:alpha=1,fade=t=out:st=1.35:d=0.15:alpha=1[flash]"
    )
    vf.append(f"[{cur}][flash]overlay=0:0:eof_action=pass[vf]")

    # Plain white outlined credit top-right
    vf.append(f"[vf][{credit_idx}:v]overlay=0:0:shortest=1[vout]")

    # Build audio filter graph (broadcast loudnorm + clean SFX mix + 0.40s tail fade)
    tail_st = max(0.0, dur - 0.40)
    af = [
        f"[0:a]aformat=sample_rates=44100:channel_layouts=stereo,"
        f"loudnorm=I=-14:TP=-1.5:LRA=11,afade=t=out:st={tail_st:.2f}:d=0.40[amain]"
    ]
    mix_labels = ["[amain]"]
    for i, (sidx, ms, vol) in enumerate(sfx_idxs):
        lbl = f"s{i}"
        af.append(f"[{sidx}:a]aformat=sample_rates=44100:channel_layouts=stereo,volume={vol:.2f},adelay={ms}|{ms}[{lbl}]")
        mix_labels.append(f"[{lbl}]")
    af.append(
        f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:dropout_transition=0:normalize=0,"
        f"alimiter=limit=0.95:attack=5:release=50[aout]"
    )

    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
        *inputs,
        "-filter_complex", ";".join(vf + af),
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "30",
        "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
        cfg["out_mp4"],
    ]
    run(cmd)
    print("RENDERED PRO REEL:", cfg["out_mp4"])
