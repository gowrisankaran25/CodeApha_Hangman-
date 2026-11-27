"""Pillow-powered neon UI graphics, frosted glass panels, gradient text, and hover buttons."""

from __future__ import annotations

import math
from pathlib import Path
import tkinter as tk
from typing import Any, Callable

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageTk

_FONT_CACHE: dict[tuple[int, bool], ImageFont.FreeTypeFont | ImageFont.ImageFont] = {}


def load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Load crisp Windows Segoe UI / Arial TrueType font with safe fallback."""
    key = (size, bold)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    candidates = (
        ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"]
        if bold
        else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"]
    )
    for font_path in candidates:
        if Path(font_path).exists():
            font = ImageFont.truetype(font_path, size)
            _FONT_CACHE[key] = font
            return font
    fallback = ImageFont.load_default()
    _FONT_CACHE[key] = fallback
    return fallback


def _lerp_rgb(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


def _multi_gradient_rgb(stops: tuple[tuple[int, int, int], ...], t: float) -> tuple[int, int, int]:
    if len(stops) == 1:
        return stops[0]
    scaled = max(0.0, min(1.0, t)) * (len(stops) - 1)
    idx = min(len(stops) - 2, int(scaled))
    local_t = scaled - idx
    return _lerp_rgb(stops[idx], stops[idx + 1], local_t)


def make_gradient_text(
    text: str,
    font_size: int = 34,
    stops: tuple[tuple[int, int, int], ...] = ((244, 114, 182), (168, 85, 247), (56, 189, 248)),
    glow_rgb: tuple[int, int, int] | None = (168, 85, 247),
    bold: bool = True,
) -> ImageTk.PhotoImage:
    """Render anti-aliased multi-stop gradient text with optional neon bloom."""
    scale = 2
    font = load_font(font_size * scale, bold=bold)
    probe = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
    pdraw = ImageDraw.Draw(probe)
    bbox = pdraw.textbbox((0, 0), text, font=font)
    tw = max(1, bbox[2] - bbox[0])
    th = max(1, bbox[3] - bbox[1])
    pad = 14 * scale if glow_rgb else 4 * scale
    cw, ch = tw + pad * 2, th + pad * 2

    mask = Image.new("L", (cw, ch), 0)
    mdraw = ImageDraw.Draw(mask)
    mdraw.text((pad - bbox[0], pad - bbox[1]), text, font=font, fill=255)

    canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    if glow_rgb:
        glow = Image.new("RGBA", (cw, ch), (*glow_rgb, 0))
        glow.putalpha(mask.point(lambda a: int(a * 0.52)))
        glow = glow.filter(ImageFilter.GaussianBlur(radius=7 * scale))
        canvas.alpha_composite(glow)

    grad = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(grad)
    for x in range(cw):
        t = (x - pad) / max(1, tw)
        rgb = _multi_gradient_rgb(stops, t)
        gdraw.line([(x, 0), (x, ch)], fill=(*rgb, 255))
    grad.putalpha(mask)
    canvas.alpha_composite(grad)

    return ImageTk.PhotoImage(canvas.resize((cw // scale, ch // scale), Image.Resampling.LANCZOS))


def make_glass_panel(
    width: int,
    height: int,
    bg_source: Image.Image | None = None,
    crop_box: tuple[int, int, int, int] | None = None,
    radius: int = 20,
    tint_rgba: tuple[int, int, int, int] = (24, 16, 56, 175),
    border_rgba: tuple[int, int, int, int] = (167, 139, 250, 155),
    top_glow_rgba: tuple[int, int, int, int] = (56, 189, 248, 95),
) -> ImageTk.PhotoImage:
    """Create a rounded frosted-glass panel composited over a blurred background slice."""
    w, h = max(20, width), max(20, height)
    if bg_source is not None and crop_box is not None:
        bx0, by0, bx1, by1 = crop_box
        bx0 = max(0, min(bg_source.width - 2, bx0))
        by0 = max(0, min(bg_source.height - 2, by0))
        bx1 = max(bx0 + 2, min(bg_source.width, bx1))
        by1 = max(by0 + 2, min(bg_source.height, by1))
        base = bg_source.crop((bx0, by0, bx1, by1)).resize((w, h), Image.Resampling.BILINEAR).convert("RGBA")
        base = base.filter(ImageFilter.GaussianBlur(radius=10))
    else:
        base = Image.new("RGBA", (w, h), (19, 13, 45, 255))

    overlay = Image.new("RGBA", (w, h), tint_rgba)
    base.alpha_composite(overlay)

    # Subtle glossy top highlight band
    sheen = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(sheen)
    for y in range(min(h // 2, 48)):
        alpha = int(top_glow_rgba[3] * (1 - y / 48.0) * 0.35)
        sdraw.line([(0, y), (w, y)], fill=(top_glow_rgba[0], top_glow_rgba[1], top_glow_rgba[2], alpha))
    base.alpha_composite(sheen)

    # Clip to rounded rectangle
    mask = Image.new("L", (w, h), 0)
    mdraw = ImageDraw.Draw(mask)
    mdraw.rounded_rectangle((0, 0, w - 1, h - 1), radius=radius, fill=255)
    rounded = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    rounded.paste(base, (0, 0), mask)

    bdraw = ImageDraw.Draw(rounded)
    bdraw.rounded_rectangle((1, 1, w - 2, h - 2), radius=radius, outline=border_rgba, width=2)
    return ImageTk.PhotoImage(rounded)


def make_pill_button_sprites(
    width: int,
    height: int,
    start_rgb: tuple[int, int, int],
    end_rgb: tuple[int, int, int],
    border_rgb: tuple[int, int, int] | None = None,
    glow_rgb: tuple[int, int, int] | None = None,
    radius: int | None = None,
) -> tuple[ImageTk.PhotoImage, ImageTk.PhotoImage]:
    """Generate (normal, hover) rounded gradient button sprites."""
    pad = 6 if glow_rgb else 2
    rad = radius if radius is not None else height // 2

    def _build(bright_boost: int, glow_alpha: int) -> ImageTk.PhotoImage:
        scale = 2
        sw, sh = (width + pad * 2) * scale, (height + pad * 2) * scale
        canvas = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
        if glow_rgb and glow_alpha > 0:
            glow = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
            gdraw = ImageDraw.Draw(glow)
            gdraw.rounded_rectangle(
                (pad * scale, pad * scale, sw - pad * scale, sh - pad * scale),
                radius=rad * scale,
                fill=(*glow_rgb, glow_alpha),
            )
            glow = glow.filter(ImageFilter.GaussianBlur(radius=8))
            canvas.alpha_composite(glow)

        s_rgb = tuple(min(255, c + bright_boost) for c in start_rgb)
        e_rgb = tuple(min(255, c + bright_boost) for c in end_rgb)
        bw, bh = width * scale, height * scale
        pill = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        pdraw = ImageDraw.Draw(pill)
        for x in range(bw):
            t = x / max(1, bw - 1)
            rgb = _lerp_rgb(s_rgb, e_rgb, t)
            pdraw.line([(x, 0), (x, bh)], fill=(*rgb, 245))

        # Subtle top glass shine
        for y in range(bh // 3):
            a = int(38 * (1 - y / max(1, bh // 3)))
            pdraw.line([(0, y), (bw, y)], fill=(255, 255, 255, a))

        mask = Image.new("L", (bw, bh), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, bw - 1, bh - 1), radius=rad * scale, fill=255)
        pill.putalpha(mask)
        if border_rgb:
            b_col = tuple(min(255, c + bright_boost) for c in border_rgb)
            ImageDraw.Draw(pill).rounded_rectangle(
                (1, 1, bw - 2, bh - 2),
                radius=rad * scale,
                outline=(*b_col, 230),
                width=2 * scale,
            )

        canvas.alpha_composite(pill, (pad * scale, pad * scale))
        return ImageTk.PhotoImage(canvas.resize((width + pad * 2, height + pad * 2), Image.Resampling.LANCZOS))

    return _build(0, 75), _build(24, 145)


def make_result_banner(title: str, is_win: bool) -> ImageTk.PhotoImage:
    """Render a glowing sci-fi winged VICTORY / GAME OVER header matching Image 3."""
    w, h = 480, 62
    scale = 2
    sw, sh = w * scale, h * scale
    img = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    wing_rgb = (56, 189, 248) if is_win else (244, 63, 94)
    cy = sh // 2
    # Winged accent bars left and right
    for side in (-1, 1):
        for idx, offset in enumerate((-12, 0, 12)):
            length = (105 - idx * 18) * scale
            x_start = sw // 2 + side * (135 * scale)
            x_end = x_start + side * length
            y = cy + offset * scale // 2
            draw.line([(x_start, y), (x_end, y)], fill=(*wing_rgb, 210 - idx * 40), width=3 * scale)

    stops = ((125, 211, 252), (56, 189, 248), (168, 85, 247)) if is_win else ((253, 164, 175), (244, 63, 94), (192, 38, 211))
    font = load_font(30 * scale, bold=True)
    bbox = draw.textbbox((0, 0), title, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx, ty = (sw - tw) // 2 - bbox[0], (sh - th) // 2 - bbox[1]

    mask = Image.new("L", (sw, sh), 0)
    ImageDraw.Draw(mask).text((tx, ty), title, font=font, fill=255)

    glow = Image.new("RGBA", (sw, sh), (*wing_rgb, 0))
    glow.putalpha(mask.point(lambda a: int(a * 0.55)))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=8 * scale))
    img.alpha_composite(glow)

    grad = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(grad)
    for x in range(sw):
        t = (x - (sw - tw) / 2) / max(1, tw)
        gdraw.line([(x, 0), (x, sh)], fill=(*_multi_gradient_rgb(stops, t), 255))
    grad.putalpha(mask)
    img.alpha_composite(grad)

    return ImageTk.PhotoImage(img.resize((w, h), Image.Resampling.LANCZOS))


def make_star_rating(earned_stars: int, max_stars: int = 3) -> ImageTk.PhotoImage:
    """Render 3 glowing 3D-styled gold/silver victory stars."""
    w, h = 230, 70
    scale = 2
    img = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
    glow_layer = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow_layer)
    draw = ImageDraw.Draw(img)

    centers = [(55 * scale, 40 * scale, 22 * scale), (115 * scale, 30 * scale, 28 * scale), (175 * scale, 40 * scale, 22 * scale)]
    for idx, (cx, cy, r_out) in enumerate(centers):
        is_gold = idx < earned_stars
        fill = (251, 191, 36, 255) if is_gold else (148, 163, 184, 210)
        outline = (254, 240, 138, 255) if is_gold else (203, 213, 225, 220)
        if is_gold:
            gdraw.ellipse((cx - r_out, cy - r_out, cx + r_out, cy + r_out), fill=(251, 191, 36, 110))
        r_in = r_out * 0.44
        points = []
        for p in range(10):
            angle = -math.pi / 2 + p * (math.pi / 5)
            rad = r_out if p % 2 == 0 else r_in
            points.append((cx + rad * math.cos(angle), cy + rad * math.sin(angle)))
        draw.polygon(points, fill=fill, outline=outline)

    glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(radius=10))
    glow_layer.alpha_composite(img)
    return ImageTk.PhotoImage(glow_layer.resize((w, h), Image.Resampling.LANCZOS))


def create_neon_button(
    parent: tk.Misc,
    text: str,
    command: Callable[[], Any],
    sprite_pair: tuple[ImageTk.PhotoImage, ImageTk.PhotoImage],
    parent_bg: str,
    fg: str = "#FFFFFF",
    font_size: int = 10,
    bold: bool = True,
    on_click_sound: Callable[[], Any] | None = None,
) -> tk.Button:
    """Create a Pillow-sprite neon pill button with smooth hover glow."""
    normal_img, hover_img = sprite_pair
    weight = "bold" if bold else "normal"
    btn = tk.Button(
        parent,
        image=normal_img,
        text=text,
        compound=tk.CENTER,
        font=("Segoe UI", font_size, weight),
        fg=fg,
        activeforeground=fg,
        bg=parent_bg,
        activebackground=parent_bg,
        relief=tk.FLAT,
        bd=0,
        highlightthickness=0,
        cursor="hand2",
        command=lambda: (on_click_sound() if on_click_sound else None, command()),
    )
    btn._sprites = sprite_pair  # type: ignore[attr-defined]
    btn.bind("<Enter>", lambda _e: btn.configure(image=hover_img) if str(btn["state"]) != "disabled" else None)
    btn.bind("<Leave>", lambda _e: btn.configure(image=normal_img))
    return btn
