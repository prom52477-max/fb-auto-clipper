"""
Thai Top-Headline PNG Renderer (KaiNoei / ฟอนต์ไก่เนย + HarfBuzz raqm shaping)
==============================================================================
Renders a crisp transparent headline and credit for the lower safe area of a
1080x1920 vertical video, with Thai shaping handled before FFmpeg compositing.
"""

import glob
import os
import textwrap
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FONTS_DIR = os.path.join(BASE_DIR, "fonts")

FALLBACK_THAI_FONTS = [
    os.path.expanduser("~/.local/share/fonts/Kanit-Bold.ttf"),
    os.path.expanduser("~/.local/share/fonts/Prompt-Bold.ttf"),
    "/usr/share/fonts/truetype/noto/NotoLoopedThai-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansThai-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansThai-Regular.ttf",
]


def resolve_font_path() -> tuple[str, bool]:
    """Return (font_path, is_custom_kainoei). Prioritizes fonts/*.ttf|otf in ./fonts/."""
    os.makedirs(FONTS_DIR, exist_ok=True)
    custom_fonts = sorted(
        glob.glob(os.path.join(FONTS_DIR, "*.ttf")) + glob.glob(os.path.join(FONTS_DIR, "*.otf"))
    )
    if custom_fonts:
        return custom_fonts[0], True

    # Also check user's ~/.local/share/fonts for any KaiNoei / ไก่เนย font
    user_fonts = glob.glob(os.path.expanduser("~/.local/share/fonts/*"))
    for path in user_fonts:
        low = os.path.basename(path).lower()
        if any(k in low for k in ("kainoei", "kai_noei", "kai-noei", "ไก่เนย")):
            return path, True

    for path in FALLBACK_THAI_FONTS:
        if os.path.exists(path):
            return path, False

    raise FileNotFoundError(
        f"No Thai font found. Place your KaiNoei (.ttf/.otf) font inside: {FONTS_DIR}"
    )


def wrap_thai_headline(text: str, max_lines: int = 2) -> list[str]:
    """Split headline into at most 2 balanced lines so text stays wide, bold, and full-width."""
    raw_lines = [ln.strip() for ln in text.strip().splitlines() if ln.strip()]
    if 1 <= len(raw_lines) <= max_lines and "\n" in text.strip():
        return raw_lines

    clean = " ".join(text.strip().split())
    if len(clean) <= 18 or max_lines <= 1:
        return [clean]

    # Try splitting cleanly at a space nearest the midpoint for 2 balanced wide lines
    mid = len(clean) // 2
    spaces = [i for i, ch in enumerate(clean) if ch == " "]
    if spaces:
        best_sp = min(spaces, key=lambda idx: abs(idx - mid))
        left = clean[:best_sp].strip()
        right = clean[best_sp + 1 :].strip()
        if left and right:
            return [left, right]

    return [clean[:mid].strip(), clean[mid:].strip()]


PILL_THEMES: dict[str, dict] = {
    # High-drama crimson red pill + crisp white text
    "crimson": {
        "line_bgs": [(220, 38, 38, 242)],
        "line_fgs": [(255, 255, 255, 255)],
        "border": (255, 255, 255, 45),
    },
    # Two-tone signature: Line 1 charcoal/black pill, Line 2 crimson red pill
    "dual": {
        "line_bgs": [(17, 20, 26, 242), (220, 38, 38, 245)],
        "line_fgs": [(255, 255, 255, 255), (255, 255, 255, 255)],
        "border": (255, 255, 255, 45),
    },
    # Clean editorial white pill + bold charcoal text
    "white": {
        "line_bgs": [(255, 255, 255, 248)],
        "line_fgs": [(15, 18, 24, 255)],
        "border": (15, 18, 24, 30),
    },
    # Shocking reveal / quote: warm amber-gold pill + crisp white text
    "amber": {
        "line_bgs": [(217, 119, 6, 245)],
        "line_fgs": [(255, 255, 255, 255)],
        "border": (255, 255, 255, 50),
    },
    # Behind-the-scenes / update: emerald green pill + white text
    "emerald": {
        "line_bgs": [(5, 150, 105, 242)],
        "line_fgs": [(255, 255, 255, 255)],
        "border": (255, 255, 255, 45),
    },
    # Official / police / legal statement: deep sky blue pill + white text
    "sky": {
        "line_bgs": [(2, 132, 199, 242)],
        "line_fgs": [(255, 255, 255, 255)],
        "border": (255, 255, 255, 45),
    },
}


def render_top_headline_png(
    headline: str,
    output_png: str,
    canvas_width: int = 1080,
    canvas_height: int = 440,
    text_color: tuple[int, int, int, int] = (255, 255, 255, 255),
    stroke_color: tuple[int, int, int, int] = (12, 14, 18, 255),
    credit_text: str | None = None,
    style: str = "outline",
    theme: str = "crimson",
    credit_position: str = "center",
) -> str:
    """Render a bold Thai headline (max 2 lines) in 'pill' (rounded badge) or 'outline' style."""
    font_path, is_custom = resolve_font_path()
    if not is_custom:
        print(
            f"[INFO] Custom KaiNoei font not found in {FONTS_DIR} yet; "
            f"using fallback Thai font: {os.path.basename(font_path)}"
        )

    img = Image.new("RGBA", (canvas_width, canvas_height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    lines = wrap_thai_headline(headline, max_lines=2)

    if style == "pill":
        palette = PILL_THEMES.get(theme, PILL_THEMES["crimson"])
        pad_x = 34
        pad_y_top = 18
        pad_y_bot = 20
        radius = 24
        target_w = canvas_width - 96 - (pad_x * 2)

        font_size = 72
        font = ImageFont.truetype(font_path, font_size)
        while font_size > 40:
            max_w = max(draw.textbbox((0, 0), ln, font=font)[2] - draw.textbbox((0, 0), ln, font=font)[0] for ln in lines)
            if max_w <= target_w:
                break
            font_size -= 2
            font = ImageFont.truetype(font_path, font_size)

        # Use consistent Thai ascender/descender metric so pills have uniform height
        ref_bbox = draw.textbbox((0, 0), "กี้ญู", font=font)
        uniform_text_h = ref_bbox[3] - ref_bbox[1]
        pill_h = uniform_text_h + pad_y_top + pad_y_bot
        line_gap = 12

        credit_font = None
        credit_block_h = 0
        credit_gap = 20
        if credit_text:
            credit_font = ImageFont.truetype(font_path, 30)
            cb_ref = draw.textbbox((0, 0), "กี้ญู", font=credit_font)
            credit_block_h = (cb_ref[3] - cb_ref[1]) + 18

        total_h = pill_h * len(lines) + line_gap * max(0, len(lines) - 1)
        if credit_text:
            total_h += credit_gap + credit_block_h

        y = max(16, canvas_height - total_h - 18)
        for idx, ln in enumerate(lines):
            bg_col = palette["line_bgs"][min(idx, len(palette["line_bgs"]) - 1)]
            fg_col = palette["line_fgs"][min(idx, len(palette["line_fgs"]) - 1)]
            border_col = palette["border"]

            bbox = draw.textbbox((0, 0), ln, font=font)
            tw = bbox[2] - bbox[0]
            pill_w = tw + pad_x * 2
            x0 = (canvas_width - pill_w) // 2
            y0 = y
            x1 = x0 + pill_w
            y1 = y0 + pill_h

            # Soft drop shadow behind pill
            draw.rounded_rectangle(
                (x0 + 4, y0 + 7, x1 + 4, y1 + 7),
                radius=radius,
                fill=(0, 0, 0, 140),
            )
            # Main colored rounded pill
            draw.rounded_rectangle(
                (x0, y0, x1, y1),
                radius=radius,
                fill=bg_col,
                outline=border_col,
                width=2,
            )
            # Center Thai text optically using reference ascender top
            tx = x0 + pad_x - bbox[0]
            ty = y0 + pad_y_top - ref_bbox[1]
            draw.text((tx, ty), ln, font=font, fill=fg_col)
            y += pill_h + line_gap

        if credit_text and credit_font:
            cy0 = y - line_gap + credit_gap
            cb = draw.textbbox((0, 0), credit_text, font=credit_font)
            cb_ref = draw.textbbox((0, 0), "กี้ญู", font=credit_font)
            cw = cb[2] - cb[0]
            cpad_x = 18
            cpad_y = 8
            cpill_w = cw + cpad_x * 2
            cpill_h = (cb_ref[3] - cb_ref[1]) + cpad_y * 2
            if credit_position == "bottom_left":
                cx0 = 36
            elif credit_position == "bottom_right":
                cx0 = canvas_width - cpill_w - 36
            else:
                cx0 = (canvas_width - cpill_w) // 2
            draw.rounded_rectangle(
                (cx0, cy0, cx0 + cpill_w, cy0 + cpill_h),
                radius=12,
                fill=(0, 0, 0, 165),
                outline=(255, 255, 255, 45),
                width=1,
            )
            draw.text(
                (cx0 + cpad_x - cb[0], cy0 + cpad_y - cb_ref[1]),
                credit_text,
                font=credit_font,
                fill=(245, 245, 245, 245),
            )

        os.makedirs(os.path.dirname(os.path.abspath(output_png)), exist_ok=True)
        img.save(output_png, "PNG")
        return output_png

    # Legacy 'outline' style (bold white text + thick dark stroke)
    target_w = canvas_width - 84
    font_size = 86
    font = ImageFont.truetype(font_path, font_size)
    while font_size > 44:
        max_w = max(draw.textbbox((0, 0), ln, font=font, stroke_width=7)[2] for ln in lines)
        if max_w <= target_w:
            break
        font_size -= 2
        font = ImageFont.truetype(font_path, font_size)

    line_heights = []
    for ln in lines:
        bbox = draw.textbbox((0, 0), ln, font=font, stroke_width=7)
        line_heights.append(bbox[3] - bbox[1])
    line_gap = int(font_size * 0.24)
    total_h = sum(line_heights) + line_gap * max(0, len(lines) - 1)

    credit_font = None
    credit_h = 0
    credit_gap = 18
    if credit_text:
        credit_font = ImageFont.truetype(font_path, 34)
        cb = draw.textbbox((0, 0), credit_text, font=credit_font, stroke_width=4)
        credit_h = cb[3] - cb[1]
        total_h += credit_gap + credit_h

    # Bottom-align inside the canvas so headline + CR sit cleanly in the lower displayed area
    y = max(24, canvas_height - total_h - 22)
    for ln, lh in zip(lines, line_heights):
        bbox = draw.textbbox((0, 0), ln, font=font, stroke_width=7)
        tw = bbox[2] - bbox[0]
        x = (canvas_width - tw) // 2
        draw.text((x + 4, y + 6), ln, font=font, fill=(0, 0, 0, 190))
        draw.text(
            (x, y),
            ln,
            font=font,
            fill=text_color,
            stroke_width=7,
            stroke_fill=stroke_color,
        )
        y += lh + line_gap

    if credit_text and credit_font:
        y = y - line_gap + credit_gap
        cb = draw.textbbox((0, 0), credit_text, font=credit_font, stroke_width=4)
        cw = cb[2] - cb[0]
        cx = (canvas_width - cw) // 2
        draw.text((cx + 2, y + 3), credit_text, font=credit_font, fill=(0, 0, 0, 180))
        draw.text(
            (cx, y),
            credit_text,
            font=credit_font,
            fill=(255, 255, 255, 255),
            stroke_width=4,
            stroke_fill=(12, 14, 18, 255),
        )

    os.makedirs(os.path.dirname(os.path.abspath(output_png)), exist_ok=True)
    img.save(output_png, "PNG")
    return output_png


def render_popup_card_png(
    image_path: str,
    output_png: str,
    label: str | None = None,
    card_width: int = 420,
    card_height: int = 370,
    border_radius: int = 28,
    accent_color: tuple[int, int, int, int] = (255, 255, 255, 245),
    fit_mode: str = "cover",
    bg_color: tuple[int, int, int, int] = (255, 255, 255, 255),
) -> str:
    """
    Render a large rounded Picture-in-Picture (PiP) subject pop-up card with a soft
    drop shadow, crisp border, and optional bottom label bar (e.g. person/subject name).
    Use fit_mode='contain' for logos/emblems so they never get cropped.
    """
    pad = 18
    canvas_w = card_width + pad * 2
    canvas_h = card_height + pad * 2
    canvas = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))

    # Soft blurred drop shadow
    shadow = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(shadow)
    sdraw.rounded_rectangle(
        (pad + 5, pad + 9, pad + card_width + 5, pad + card_height + 9),
        radius=border_radius,
        fill=(0, 0, 0, 185),
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=10))
    canvas.alpha_composite(shadow)

    # Fit subject image cleanly into rounded rectangle
    src = Image.open(image_path).convert("RGBA")
    bar_h = 68 if label else 0
    if fit_mode == "contain":
        fitted = Image.new("RGBA", (card_width, card_height), bg_color)
        inner_pad = 22
        avail_w = card_width - inner_pad * 2
        avail_h = card_height - bar_h - inner_pad * 2
        contained = ImageOps.contain(src, (avail_w, avail_h), method=Image.Resampling.LANCZOS)
        ox = (card_width - contained.width) // 2
        oy = inner_pad + (avail_h - contained.height) // 2
        fitted.alpha_composite(contained, (ox, oy))
    else:
        fitted = ImageOps.fit(src, (card_width, card_height), method=Image.Resampling.LANCZOS, centering=(0.5, 0.25))

    # Optional dark-glass bottom caption bar inside the card
    if label:
        overlay = Image.new("RGBA", (card_width, card_height), (0, 0, 0, 0))
        odraw = ImageDraw.Draw(overlay)
        odraw.rectangle((0, card_height - bar_h, card_width, card_height), fill=(10, 12, 18, 220))
        font_path, _ = resolve_font_path()
        font_size = 34
        font = ImageFont.truetype(font_path, font_size)
        while font_size > 22:
            bb = odraw.textbbox((0, 0), label, font=font)
            if (bb[2] - bb[0]) <= (card_width - 30):
                break
            font_size -= 2
            font = ImageFont.truetype(font_path, font_size)
        bb = odraw.textbbox((0, 0), label, font=font)
        ref = odraw.textbbox((0, 0), "กี้ญู", font=font)
        tw = bb[2] - bb[0]
        th = ref[3] - ref[1]
        tx = (card_width - tw) // 2 - bb[0]
        ty = (card_height - bar_h) + (bar_h - th) // 2 - ref[1]
        odraw.text((tx, ty), label, font=font, fill=(255, 255, 255, 255))
        fitted = Image.alpha_composite(fitted, overlay)

    mask = Image.new("L", (card_width, card_height), 0)
    mdraw = ImageDraw.Draw(mask)
    mdraw.rounded_rectangle((0, 0, card_width, card_height), radius=border_radius, fill=255)
    rounded = Image.new("RGBA", (card_width, card_height), (0, 0, 0, 0))
    rounded.paste(fitted, (0, 0), mask)

    canvas.alpha_composite(rounded, (pad, pad))

    # Crisp white outer border
    bdraw = ImageDraw.Draw(canvas)
    bdraw.rounded_rectangle(
        (pad, pad, pad + card_width, pad + card_height),
        radius=border_radius,
        outline=accent_color,
        width=4,
    )

    os.makedirs(os.path.dirname(os.path.abspath(output_png)), exist_ok=True)
    canvas.save(output_png, "PNG")
    return output_png
