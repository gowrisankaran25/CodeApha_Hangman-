"""Generates high-DPI purple/blue neon gaming assets using Pillow."""

from __future__ import annotations

from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFilter

BASE_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
ASSETS_DIR = BASE_DIR / "assets"


def _draw_radial_glow(
    canvas: Image.Image,
    center: tuple[int, int],
    radius: int,
    rgb: tuple[int, int, int],
    max_alpha: int,
) -> None:
    """Alpha-composite a smooth radial glow onto an RGBA canvas."""
    overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    cx, cy = center
    steps = 30
    for i in range(steps, 0, -1):
        frac = i / steps
        r = int(radius * frac)
        alpha = int(max_alpha * ((1 - frac) ** 1.7))
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(*rgb, alpha))
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=max(6, radius // 7)))
    canvas.alpha_composite(overlay)


def generate_background(path: Path, width: int = 1280, height: int = 800) -> None:
    """Create a deep purple-to-navy neon atmospheric gaming backdrop."""
    img = Image.new("RGBA", (width, height), (14, 10, 34, 255))
    draw = ImageDraw.Draw(img)

    # Smooth diagonal-inspired vertical purple/indigo gradient
    for y in range(height):
        t = y / max(1, height - 1)
        r = int(34 * (1 - t) + 12 * t)
        g = int(14 * (1 - t) + 20 * t)
        b = int(74 * (1 - t) + 52 * t)
        draw.line([(0, y), (width, y)], fill=(r, g, b, 255))

    # Rich violet, magenta, and electric blue atmospheric glows (inspired by reference images)
    _draw_radial_glow(img, (int(width * 0.25), int(height * 0.28)), 430, (139, 92, 246), 72)
    _draw_radial_glow(img, (int(width * 0.78), int(height * 0.72)), 420, (37, 99, 235), 62)
    _draw_radial_glow(img, (int(width * 0.65), int(height * 0.22)), 300, (236, 72, 153), 38)
    _draw_radial_glow(img, (int(width * 0.16), int(height * 0.84)), 280, (56, 189, 248), 32)

    # Subtle cyber grid
    grid = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(grid)
    step = 56
    for x in range(0, width, step):
        gdraw.line([(x, 0), (x, height)], fill=(196, 181, 253, 14), width=1)
    for y in range(0, height, step):
        gdraw.line([(0, y), (width, y)], fill=(147, 197, 253, 14), width=1)
    img.alpha_composite(grid)

    img.convert("RGB").save(path, "PNG")


def generate_logo(path: Path, size: int = 256) -> None:
    """Create a glowing blue-violet neon Hangman emblem."""
    scale = 2
    s = size * scale
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    _draw_radial_glow(img, (s // 2, s // 2), int(s * 0.45), (139, 92, 246), 95)
    _draw_radial_glow(img, (int(s * 0.6), int(s * 0.4)), int(s * 0.34), (56, 189, 248), 65)

    draw = ImageDraw.Draw(img)
    pad = int(s * 0.1)
    draw.rounded_rectangle(
        (pad, pad, s - pad, s - pad),
        radius=int(s * 0.23),
        fill=(22, 17, 56, 245),
        outline=(168, 85, 247, 255),
        width=int(s * 0.028),
    )

    inner_pad = int(s * 0.145)
    draw.rounded_rectangle(
        (inner_pad, inner_pad, s - inner_pad, s - inner_pad),
        radius=int(s * 0.18),
        outline=(56, 189, 248, 210),
        width=int(s * 0.014),
    )

    lw = int(s * 0.032)
    base_y = int(s * 0.76)
    left_x = int(s * 0.28)
    top_y = int(s * 0.25)
    hook_x = int(s * 0.62)

    draw.line([(int(s * 0.22), base_y), (int(s * 0.56), base_y)], fill=(226, 232, 240, 255), width=lw)
    draw.line([(left_x, base_y), (left_x, top_y)], fill=(226, 232, 240, 255), width=lw)
    draw.line([(left_x, top_y), (hook_x, top_y)], fill=(226, 232, 240, 255), width=lw)
    draw.line([(left_x, int(s * 0.38)), (int(s * 0.41), top_y)], fill=(167, 139, 250, 255), width=int(lw * 0.7))
    draw.line([(hook_x, top_y), (hook_x, int(s * 0.35))], fill=(244, 114, 182, 255), width=int(lw * 0.68))

    head_r = int(s * 0.068)
    head_cy = int(s * 0.42)
    cyan = (56, 189, 248, 255)
    draw.ellipse(
        (hook_x - head_r, head_cy - head_r, hook_x + head_r, head_cy + head_r),
        outline=cyan,
        width=int(lw * 0.8),
    )
    body_top = head_cy + head_r
    body_bot = int(s * 0.63)
    draw.line([(hook_x, body_top), (hook_x, body_bot)], fill=cyan, width=int(lw * 0.8))
    draw.line([(hook_x, int(s * 0.52)), (int(s * 0.53), int(s * 0.58))], fill=cyan, width=int(lw * 0.72))
    draw.line([(hook_x, int(s * 0.52)), (int(s * 0.71), int(s * 0.58))], fill=cyan, width=int(lw * 0.72))
    draw.line([(hook_x, body_bot), (int(s * 0.54), int(s * 0.73))], fill=cyan, width=int(lw * 0.72))
    draw.line([(hook_x, body_bot), (int(s * 0.70), int(s * 0.73))], fill=cyan, width=int(lw * 0.72))

    tile_y = int(s * 0.75)
    for idx in range(3):
        tx = int(s * (0.58 + idx * 0.075))
        draw.line([(tx, tile_y), (tx + int(s * 0.05), tile_y)], fill=(52, 211, 153, 255), width=int(lw * 0.65))

    img.resize((size, size), Image.Resampling.LANCZOS).save(path, "PNG")


def generate_win_badge(path: Path, size: int = 200) -> None:
    """Create a sci-fi victory trophy & neon ring badge."""
    scale = 2
    s = size * scale
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    _draw_radial_glow(img, (s // 2, s // 2), int(s * 0.45), (56, 189, 248), 95)
    _draw_radial_glow(img, (s // 2, int(s * 0.44)), int(s * 0.30), (251, 191, 36), 75)

    draw = ImageDraw.Draw(img)
    pad = int(s * 0.11)
    draw.ellipse(
        (pad, pad, s - pad, s - pad),
        fill=(14, 24, 58, 242),
        outline=(56, 189, 248, 255),
        width=int(s * 0.032),
    )

    gold = (251, 191, 36, 255)
    amber = (245, 158, 11, 255)
    cx = s // 2
    cup_top = int(s * 0.28)
    cup_bot = int(s * 0.56)
    cup_w = int(s * 0.16)

    draw.arc(
        (cx - cup_w - int(s * 0.09), cup_top + int(s * 0.03), cx - cup_w + int(s * 0.03), cup_top + int(s * 0.19)),
        start=90,
        end=270,
        fill=amber,
        width=int(s * 0.025),
    )
    draw.arc(
        (cx + cup_w - int(s * 0.03), cup_top + int(s * 0.03), cx + cup_w + int(s * 0.09), cup_top + int(s * 0.19)),
        start=270,
        end=90,
        fill=amber,
        width=int(s * 0.025),
    )
    draw.polygon(
        [
            (cx - cup_w, cup_top),
            (cx + cup_w, cup_top),
            (cx + int(cup_w * 0.68), cup_bot),
            (cx - int(cup_w * 0.68), cup_bot),
        ],
        fill=gold,
    )
    draw.rectangle((cx - int(s * 0.03), cup_bot, cx + int(s * 0.03), int(s * 0.67)), fill=amber)
    draw.rounded_rectangle(
        (cx - int(s * 0.13), int(s * 0.66), cx + int(s * 0.13), int(s * 0.74)),
        radius=int(s * 0.02),
        fill=gold,
    )

    star_y = int(s * 0.41)
    r_out = int(s * 0.055)
    draw.polygon(
        [
            (cx, star_y - r_out),
            (cx + int(r_out * 0.35), star_y - int(r_out * 0.25)),
            (cx + r_out, star_y),
            (cx + int(r_out * 0.35), star_y + int(r_out * 0.25)),
            (cx, star_y + r_out),
            (cx - int(r_out * 0.35), star_y + int(r_out * 0.25)),
            (cx - r_out, star_y),
            (cx - int(r_out * 0.35), star_y - int(r_out * 0.25)),
        ],
        fill=(255, 255, 255, 240),
    )

    img.resize((size, size), Image.Resampling.LANCZOS).save(path, "PNG")


def generate_gameover_badge(path: Path, size: int = 200) -> None:
    """Create a neon crimson/violet game-over emblem badge."""
    scale = 2
    s = size * scale
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    _draw_radial_glow(img, (s // 2, s // 2), int(s * 0.45), (244, 63, 94), 95)

    draw = ImageDraw.Draw(img)
    pad = int(s * 0.11)
    draw.ellipse(
        (pad, pad, s - pad, s - pad),
        fill=(38, 15, 42, 242),
        outline=(244, 63, 94, 255),
        width=int(s * 0.032),
    )

    inner = int(s * 0.17)
    draw.ellipse(
        (inner, inner, s - inner, s - inner),
        outline=(251, 113, 133, 150),
        width=int(s * 0.012),
    )

    cx = s // 2
    cy = s // 2
    arm = int(s * 0.17)
    lw = int(s * 0.048)
    crimson = (251, 113, 133, 255)
    draw.line([(cx - arm, cy - arm), (cx + arm, cy + arm)], fill=crimson, width=lw)
    draw.line([(cx + arm, cy - arm), (cx - arm, cy + arm)], fill=crimson, width=lw)

    img.resize((size, size), Image.Resampling.LANCZOS).save(path, "PNG")


def ensure_assets(assets_dir: Path | None = None, force: bool = False) -> Path:
    """Ensure all required PNG assets exist and return the assets directory."""
    target = assets_dir or ASSETS_DIR
    target.mkdir(parents=True, exist_ok=True)

    bg_path = target / "background.png"
    logo_path = target / "logo.png"
    win_path = target / "win.png"
    go_path = target / "gameover.png"

    if force or not bg_path.exists():
        generate_background(bg_path)
    if force or not logo_path.exists():
        generate_logo(logo_path)
    if force or not win_path.exists():
        generate_win_badge(win_path)
    if force or not go_path.exists():
        generate_gameover_badge(go_path)

    return target


if __name__ == "__main__":
    out_dir = ensure_assets(force=True)
    print(f"Generated neon assets in {out_dir}")
