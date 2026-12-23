"""
9:16 Vertical Video Composer (1080x1920)
======================================================================================
- Zooms cleanly into a tall 1080x1100 frame (~57% of screen height) so speakers are
  big, crisp, and clearly visible on mobile, with narrower top/bottom blurred margins.
- Overlays a crisp 2-line white Thai headline and source credit in the lower safe area.
- Supports clean hard-cut speaker focus ("left", "center", "right") with ZERO shake
  and ZERO gimmicky AI filters.
"""

import os
import subprocess
from title_renderer import render_popup_card_png, render_top_headline_png


def compose_vertical_clip(
    input_video: str,
    output_video: str,
    start_sec: float,
    end_sec: float,
    headline: str,
    bg_style: str = "blur",
    speaker_cuts: list[tuple[float, float, str]] | None = None,
    default_focus: str = "center",
    frame_height: int = 1100,
    title_position: str = "bottom",
    credit_text: str | None = "CR : โหนกระแส",
    headline_style: str = "outline",
    headline_theme: str = "crimson",
    credit_position: str = "center",
    popups: list[dict] | None = None,
    punch_in: tuple[float, float] | None = None,
    enable_pop_sfx: bool = True,
) -> str:
    """
    Cut [start_sec, end_sec] using the locked 1080x1100 blurred-margin layout,
    bold white outline 2-line Thai headline + centered 'CR : โหนกระแส', and optional
    dynamic Picture-in-Picture (PiP) subject pop-up cards + subtle climax punch-in.
    """
    duration = float(end_sec) - float(start_sec)
    if not 15.0 <= duration <= 20.0:
        raise ValueError(f"Clip duration must be 15–20 seconds; got {duration:.2f}s")
    if title_position != "bottom":
        raise ValueError("title_position is locked to 'bottom'")
    if not 1100 <= frame_height <= 1360:
        raise ValueError(f"frame_height must be between 1100 and 1360; got {frame_height}")
    pending_dir = os.path.realpath(os.path.join(os.path.dirname(__file__), "queue", "pending"))
    output_path = os.path.realpath(output_video)
    if os.path.commonpath([pending_dir, output_path]) != pending_dir:
        raise ValueError(f"Rendered clips must be saved under queue/pending/: {pending_dir}")
    os.makedirs(os.path.dirname(os.path.abspath(output_video)), exist_ok=True)

    title_png = os.path.splitext(output_video)[0] + "_title.png"
    render_top_headline_png(
        headline,
        title_png,
        canvas_width=1080,
        canvas_height=380,
        credit_text=credit_text,
        style=headline_style,
        theme=headline_theme,
        credit_position=credit_position,
    )

    # Blurred background margins above y=410 and below y=1510 (locked default)
    if bg_style == "blur":
        bg_chain = (
            "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920,boxblur=25:5,eq=brightness=-0.22:saturation=0.8[bg];"
        )
    else:
        bg_chain = "color=c=black:s=1080x1920:r=30[bg];"

    # Center the 1100px tall video inside 1920px height (y=410..1510, 100% inside FB 4:5 crop)
    box_y = (1920 - frame_height) // 2
    # Lower-center over the lower portion of the displayed video (y ≈ 1230..1490)
    title_y = box_y + frame_height - 395

    def crop_expr_for(pos: str) -> str:
        if pos in {"left", "left_tight"}:
            return "0"
        if pos in {"right", "right_tight"}:
            return "iw-1080"
        return "(iw-1080)/2"

    # Scale source to the 1080×1100 speaker window, then crop by the requested focus.
    if speaker_cuts:
        grouped: dict[str, list[str]] = {}
        for a, b, pos in speaker_cuts:
            grouped.setdefault(pos, []).append(f"between(t,{a:.2f},{b:.2f})")

        extra_positions = [
            p
            for p in ("left", "left_tight", "center", "right", "right_tight", "wide")
            if p in grouped and p != default_focus
        ]
        split_count = 1 + len(extra_positions)
        split_labels = ["[s_base]"] + [f"[s_{p}]" for p in extra_positions]

        if default_focus == "wide":
            base_filter = (
                f"[s_base]scale=1080:-2:force_original_aspect_ratio=decrease[fg_base];"
                f"[bg][fg_base]overlay=(W-w)/2:{box_y}+({frame_height}-h)/2:shortest=1[c0];"
            )
        elif default_focus in {"left_tight", "right_tight"}:
            tight_x = "60" if default_focus == "left_tight" else "iw-1200"
            base_filter = (
                f"[s_base]scale=-2:{int(frame_height * 1.24)}:flags=lanczos,"
                f"crop=1080:{frame_height}:{tight_x}:{int(frame_height * 0.08)}[fg_base];"
                f"[bg][fg_base]overlay=0:{box_y}:shortest=1[c0];"
            )
        else:
            base_filter = (
                f"[s_base]scale=-2:{frame_height}:flags=lanczos,"
                f"crop=1080:{frame_height}:{crop_expr_for(default_focus)}:0[fg_base];"
                f"[bg][fg_base]overlay=0:{box_y}:shortest=1[c0];"
            )

        fg_chain = f"[0:v]split={split_count}{''.join(split_labels)};{base_filter}"
        prev = "[c0]"
        for i, pos in enumerate(extra_positions):
            nxt = "[comp]" if i == len(extra_positions) - 1 else f"[c{i+1}]"
            cond = "+".join(grouped[pos])
            if pos == "wide":
                # Full uncropped 16:9 view (centered inside the speaker zone) to show full evidence/photos clearly
                pad_col = "black@0.85" if bg_style == "blur" else "black"
                fg_chain += (
                    f"[s_wide]scale=1080:-2:force_original_aspect_ratio=decrease,"
                    f"pad=1080:{frame_height}:(ow-iw)/2:(oh-ih)/2:color={pad_col}[fg_wide];"
                    f"{prev}[fg_wide]overlay=0:{box_y}:enable='gt({cond},0)'{nxt};"
                )
            elif pos == "left_tight":
                fg_chain += (
                    f"[s_{pos}]scale=-2:{int(frame_height * 1.24)}:flags=lanczos,"
                    f"crop=1080:{frame_height}:60:{int(frame_height * 0.08)}[fg_{pos}];"
                    f"{prev}[fg_{pos}]overlay=0:{box_y}:enable='gt({cond},0)'{nxt};"
                )
            elif pos == "right_tight":
                fg_chain += (
                    f"[s_{pos}]scale=-2:{int(frame_height * 1.24)}:flags=lanczos,"
                    f"crop=1080:{frame_height}:iw-1200:{int(frame_height * 0.08)}[fg_{pos}];"
                    f"{prev}[fg_{pos}]overlay=0:{box_y}:enable='gt({cond},0)'{nxt};"
                )
            else:
                fg_chain += (
                    f"[s_{pos}]scale=-2:{frame_height}:flags=lanczos,"
                    f"crop=1080:{frame_height}:{crop_expr_for(pos)}:0[fg_{pos}];"
                    f"{prev}[fg_{pos}]overlay=0:{box_y}:enable='gt({cond},0)'{nxt};"
                )
            prev = nxt
        if not extra_positions:
            fg_chain = fg_chain.replace("[c0];", "[comp];")
    else:
        if default_focus in {"left_tight", "right_tight"}:
            tight_x = "60" if default_focus == "left_tight" else "iw-1200"
            focus_filter = (
                f"scale=-2:{int(frame_height * 1.24)}:flags=lanczos,"
                f"crop=1080:{frame_height}:{tight_x}:{int(frame_height * 0.08)}"
            )
        else:
            focus_filter = f"scale=-2:{frame_height}:flags=lanczos,crop=1080:{frame_height}:{crop_expr_for(default_focus)}:0"
        fg_chain = f"[0:v]{focus_filter}[fg_base];[bg][fg_base]overlay=0:{box_y}:shortest=1[comp];"

    # Optional subtle 1.09x climax punch-in on the speaker box (keeps text/CR rock-solid)
    extra_chain = ""
    current_v = "[comp]"
    if punch_in is not None:
        pi_s, pi_e = float(punch_in[0]), float(punch_in[1])
        extra_chain += (
            f"{current_v}split=2[v_main][v_zoom_src];"
            f"[v_zoom_src]crop=1080:{frame_height}:0:{box_y},"
            f"scale=1178:-2:flags=lanczos,crop=1080:{frame_height}:(iw-1080)/2:(ih-{frame_height})/2[v_zoom];"
            f"[v_main][v_zoom]overlay=0:{box_y}:enable='between(t,{pi_s:.2f},{pi_e:.2f})'[comp_z];"
        )
        current_v = "[comp_z]"

    # Render & animate Picture-in-Picture (PiP) Subject Pop-up Cards ("พูดถึงใคร เอาภาพคนนั้นขึ้น")
    extra_inputs: list[str] = []
    popup_starts: list[float] = []
    if popups:
        base_stem = os.path.splitext(output_video)[0]
        for idx, pop in enumerate(popups):
            card_w, card_h = pop.get("size", (420, 370))
            card_png = f"{base_stem}_popup_{idx}.png"
            render_popup_card_png(
                image_path=pop["image"],
                output_png=card_png,
                label=pop.get("label"),
                card_width=card_w,
                card_height=card_h,
                fit_mode=pop.get("fit_mode", "cover"),
            )
            in_idx = 2 + idx
            extra_inputs.extend(["-loop", "1", "-t", f"{duration:.2f}", "-i", card_png])
            st = max(0.0, float(pop["start"]))
            et = min(duration, float(pop["end"]))
            popup_starts.append(st)
            fade_out_st = max(st + 0.15, et - 0.16)
            pos = pop.get("position", "top_right")
            total_card_w = card_w + 36  # matches pad=18*2 in render_popup_card_png
            # Straddle the upper video edge (y=295) so large cards stay 100% inside FB 4:5 crop
            # while never blocking the speaker's face!
            target_y = pop.get("y", max(275, box_y - 115))
            if pos == "top_center":
                target_x = (1080 - total_card_w) // 2
                # Smooth 0.22s drop-in from above
                x_expr = f"{target_x}"
                y_expr = f"if(lt(t,{st+0.22:.2f}),{target_y}-90*(1-(t-{st:.2f})/0.22),{target_y})"
            elif pos == "top_left":
                target_x = 12
                x_expr = f"if(lt(t,{st+0.22:.2f}),{target_x}-140*(1-(t-{st:.2f})/0.22),{target_x})"
                y_expr = f"{target_y}"
            else:
                target_x = 1080 - total_card_w - 12
                x_expr = f"if(lt(t,{st+0.22:.2f}),{target_x}+140*(1-(t-{st:.2f})/0.22),{target_x})"
                y_expr = f"{target_y}"

            nxt_v = f"[comp_p{idx}]"
            extra_chain += (
                f"[{in_idx}:v]format=rgba,"
                f"fade=t=in:st={st:.2f}:d=0.14:alpha=1,"
                f"fade=t=out:st={fade_out_st:.2f}:d=0.16:alpha=1[pop_{idx}];"
                f"{current_v}[pop_{idx}]overlay=x='{x_expr}':y='{y_expr}':enable='between(t,{st:.2f},{et:.2f})'{nxt_v};"
            )
            current_v = nxt_v

    fade_out_start = max(0.0, duration - 0.10)
    # Broadcast vocal clarity chain: cut rumble/hiss -> denoise crowd -> boost vocal presence -> compress -> -14 LUFS
    voice_chain = (
        "[0:a]highpass=f=120,lowpass=f=7500,"
        "afftdn=nf=-22,"
        "equalizer=f=2800:t=q:w=1.2:g=4.5,"
        "acompressor=threshold=-20dB:ratio=4:attack=5:release=60:makeup=4,"
        "loudnorm=I=-14:TP=-1.5:LRA=9,"
        f"afade=t=in:st=0:d=0.08,afade=t=out:st={fade_out_start:.2f}:d=0.10"
    )
    if popup_starts and enable_pop_sfx:
        # Mix subtle, clean synthesized pop chime (-16dB) right when each subject card slides in
        sfx_parts = [f"{voice_chain}[v_a];"]
        mix_labels = ["[v_a]"]
        for i, st in enumerate(popup_starts):
            ms = int(round(st * 1000))
            sfx_parts.append(
                f"aevalsrc=exprs='0.18*sin(2*PI*(520+2400*t)*t)*exp(-28*t)':s=48000:d=0.12,"
                f"adelay={ms}|{ms}[sfx_{i}];"
            )
            mix_labels.append(f"[sfx_{i}]")
        sfx_parts.append(
            f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0[outa]"
        )
        audio_chain = "".join(sfx_parts)
    else:
        audio_chain = f"{voice_chain}[outa]"

    filter_complex = f"{bg_chain}{fg_chain}{extra_chain}{current_v}[1:v]overlay=0:{title_y}[outv];{audio_chain}"

    cmd = [
        "ffmpeg",
        "-y",
        "-ss",
        f"{start_sec:.2f}",
        "-t",
        f"{duration:.2f}",
        "-i",
        input_video,
        "-i",
        title_png,
        *extra_inputs,
        "-filter_complex",
        filter_complex,
        "-map",
        "[outv]",
        "-map",
        "[outa]",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "20",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        "-movflags",
        "+faststart",
        output_video,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return output_video
