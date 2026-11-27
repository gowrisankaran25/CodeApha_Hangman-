"""Attractive neon glassmorphic Home, Login, Settings, and Navigation views."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox
from typing import TYPE_CHECKING, Any

from achievements import get_achievements_status
from game import MODE_CONFIG
import ui_kit
from words import CATEGORIES, GAME_MODES, get_words_for

if TYPE_CHECKING:
    from gui import UltimateHangmanApp

CATEGORY_ICONS: dict[str, str] = {
    "Random": "🎲",
    "Animals": "🐾",
    "Technology": "💻",
    "Sports": "⚽",
    "Countries": "🌍",
    "Science": "🔬",
    "Movies": "🎬",
}


def _glass_colors(app: UltimateHangmanApp) -> tuple[tuple[int, int, int, int], tuple[int, int, int, int], str]:
    """Return (tint_rgba, border_rgba, inner_bg_hex) matching current theme."""
    if app.theme_name == "dark":
        return (24, 16, 56, 190), (167, 139, 250, 165), "#1D1446"
    return (255, 255, 255, 225), (124, 58, 237, 160), "#F6F8FF"


def _mount_glass_card(
    app: UltimateHangmanApp,
    width: int,
    height: int,
    cx: int,
    cy: int,
    border_rgba: tuple[int, int, int, int] | None = None,
    pad: int = 20,
) -> tk.Frame:
    """Place a frosted-glass rounded card on stage_canvas and return its inner content frame."""
    tint, default_border, inner_bg = _glass_colors(app)
    b_col = border_rgba or default_border
    bg_pil = app.get_scaled_bg_pil()
    crop_box = (cx - width // 2, cy - height // 2, cx + width // 2, cy + height // 2)
    panel_img = ui_kit.make_glass_panel(
        width,
        height,
        bg_source=bg_pil,
        crop_box=crop_box,
        radius=22,
        tint_rgba=tint,
        border_rgba=b_col,
    )
    app.keep_image(f"glass_{cx}_{cy}_{width}_{height}", panel_img)
    app.stage_canvas.create_image(cx, cy, image=panel_img)

    inner = tk.Frame(app.stage_canvas, bg=inner_bg, padx=pad, pady=pad)
    app.stage_canvas.create_window(cx, cy, window=inner, width=width - 14, height=height - 14)
    return inner


def _make_btn(
    app: UltimateHangmanApp,
    parent: tk.Misc,
    text: str,
    command: Any,
    variant: str = "secondary",
    width: int = 165,
    height: int = 38,
    font_size: int = 10,
) -> tk.Button:
    """Create a hover-reactive Pillow neon pill button cached on app."""
    t = app.theme
    dark = app.theme_name == "dark"
    specs: dict[str, tuple[tuple[int, int, int], tuple[int, int, int], tuple[int, int, int] | None, tuple[int, int, int] | None, str]] = {
        "primary": ((147, 51, 234), (236, 72, 153), (244, 114, 182), (192, 38, 211), "#FFFFFF"),
        "cyan": ((14, 165, 233), (99, 102, 241), (125, 211, 252), (56, 189, 248), "#FFFFFF"),
        "success": ((5, 150, 105), (16, 185, 129), (110, 231, 183), (16, 185, 129), "#FFFFFF"),
        "warning": ((217, 119, 6), (245, 158, 11), (253, 224, 71), (245, 158, 11), "#0F172A"),
        "danger": ((190, 18, 60), (244, 63, 94), (253, 164, 175), (244, 63, 94), "#FFFFFF"),
        "purple": ((109, 40, 217), (168, 85, 247), (216, 180, 254), (168, 85, 247), "#FFFFFF"),
        "secondary": (
            ((43, 33, 92), (55, 42, 114), (129, 140, 248), None, "#F8FAFC")
            if dark
            else ((226, 232, 240), (203, 213, 225), (124, 58, 237), None, "#0F172A")
        ),
    }
    s_rgb, e_rgb, b_rgb, g_rgb, fg = specs.get(variant, specs["secondary"])
    cache_key = f"pill_{variant}_{width}_{height}_{app.theme_name}"
    if cache_key not in app._images:
        app._images[cache_key] = ui_kit.make_pill_button_sprites(
            width,
            height,
            s_rgb,
            e_rgb,
            border_rgb=b_rgb,
            glow_rgb=g_rgb,
        )
    parent_bg = str(parent.cget("bg"))
    return ui_kit.create_neon_button(
        parent,
        text=text,
        command=command,
        sprite_pair=app._images[cache_key],
        parent_bg=parent_bg,
        fg=fg,
        font_size=font_size,
        on_click_sound=lambda: app.sound.play("click"),
    )


def render_login_screen(app: UltimateHangmanApp) -> None:
    """Render frosted-glass player registration screen over atmospheric background."""
    w, h = app.canvas_size()
    t = app.theme
    card = _mount_glass_card(app, width=500, height=520, cx=w // 2, cy=h // 2, pad=20)
    bg = str(card.cget("bg"))

    tk.Label(card, image=app._images["logo_lg"], bg=bg).pack(pady=(4, 6))
    title_img = ui_kit.make_gradient_text(
        "ULTIMATE HANGMAN",
        font_size=26,
        stops=((244, 114, 182), (168, 85, 247), (56, 189, 248)),
    )
    app.keep_image("login_title", title_img)
    tk.Label(card, image=title_img, bg=bg).pack()
    tk.Label(
        card,
        text="JOURNEY THROUGH WORDS • DESKTOP EDITION",
        font=("Segoe UI", 9, "bold"),
        fg=t["muted"],
        bg=bg,
    ).pack(pady=(0, 18))

    tk.Label(card, text="ENTER PLAYER NAME", font=("Segoe UI", 10, "bold"), fg=t["accent"], bg=bg).pack(anchor="w", padx=32)
    name_var = tk.StringVar(value=app.player_name or "")
    entry = tk.Entry(
        card,
        textvariable=name_var,
        font=("Segoe UI", 13, "bold"),
        bg=t["card_alt"],
        fg=t["text"],
        insertbackground=t["accent"],
        relief=tk.FLAT,
        highlightthickness=2,
        highlightbackground=t["border"],
        highlightcolor=t["accent"],
        width=28,
        justify="center",
    )
    entry.pack(ipady=9, pady=(6, 16))
    entry.focus_set()

    def _submit(_event: Any = None) -> None:
        raw = " ".join(name_var.get().strip().split())
        if not raw:
            messagebox.showwarning("Name Required", "Please enter your player name to begin.")
            entry.focus_set()
            return
        profile = app.leaderboard.get_or_create_player(raw)
        app.player_name = profile["name"]
        app.show_main_menu()

    entry.bind("<Return>", _submit)
    _make_btn(app, card, "ENTER ARENA  →", _submit, variant="primary", width=260, height=44, font_size=12).pack(pady=(0, 14))

    existing = app.leaderboard.list_player_names()
    if existing:
        tk.Label(card, text="Quick Select Returning Player:", font=("Segoe UI", 9, "bold"), fg=t["muted"], bg=bg).pack(pady=(2, 6))
        pills = tk.Frame(card, bg=bg)
        pills.pack()
        for pname in existing[:4]:
            _make_btn(
                app,
                pills,
                pname,
                lambda p=pname: (name_var.set(p), _submit()),
                variant="secondary",
                width=96,
                height=30,
                font_size=9,
            ).pack(side=tk.LEFT, padx=3)


def render_home_screen(app: UltimateHangmanApp) -> None:
    """Render the atmospheric Home Screen with frosted glass cards and neon pills."""
    w, h = app.canvas_size()
    t = app.theme
    pname = app.player_name or "Player"
    stats = app.leaderboard.get_player_stats(pname)
    bg_pil = app.get_scaled_bg_pil()
    tint, border, inner_bg = _glass_colors(app)

    # Top Header Strip floating cleanly over background
    top_bar = _mount_glass_card(app, width=w - 60, height=74, cx=w // 2, cy=46, pad=4)
    _make_btn(app, top_bar, f"👤 {pname}", app.show_login, variant="secondary", width=150, height=34, font_size=9).pack(side=tk.LEFT, padx=4)
    sound_txt = "🔊 Sound On" if app.sound.enabled else "🔇 Muted"
    _make_btn(app, top_bar, sound_txt, app._toggle_sound, variant="secondary", width=115, height=34, font_size=9).pack(side=tk.LEFT, padx=4)
    theme_txt = "☀️ Light" if app.theme_name == "dark" else "🌙 Dark"
    _make_btn(app, top_bar, theme_txt, app._toggle_theme, variant="secondary", width=95, height=34, font_size=9).pack(side=tk.LEFT, padx=4)

    _make_btn(app, top_bar, "⚙ Settings", app.show_settings, variant="purple", width=110, height=34, font_size=9).pack(side=tk.RIGHT, padx=4)
    for pill_txt, fg_col in (
        (f"❤️ {stats['games_won']} Wins", t["pink"]),
        (f"⭐ {stats['total_score']} pts", t["warning"]),
    ):
        tk.Label(
            top_bar,
            text=pill_txt,
            font=("Segoe UI", 10, "bold"),
            fg=fg_col,
            bg=t["card_alt"],
            highlightthickness=1,
            highlightbackground=t["border"],
            padx=12,
            pady=4,
        ).pack(side=tk.RIGHT, padx=5)

    # Center Hero Logo + Gradient Title floating directly over atmospheric glow
    hero_y = 148
    app.stage_canvas.create_image(w // 2, hero_y - 38, image=app._images["logo_sm"])
    hero_title = ui_kit.make_gradient_text(
        "ULTIMATE HANGMAN",
        font_size=34,
        stops=((244, 114, 182), (168, 85, 247), (56, 189, 248)),
    )
    app.keep_image("home_title", hero_title)
    app.stage_canvas.create_image(w // 2, hero_y + 12, image=hero_title)

    eff_cat = "Random (Challenge)" if app.selected_mode == "Challenge" else app.selected_category
    mode_lbl = MODE_CONFIG[app.selected_mode]["label"]
    sub_stops = ((186, 230, 253), (125, 211, 252)) if app.theme_name == "dark" else ((30, 64, 175), (109, 40, 217))
    sub_img = ui_kit.make_gradient_text(
        f"Journey Through Words   •   {eff_cat}   •   {mode_lbl}",
        font_size=12,
        stops=sub_stops,
        glow_rgb=None,
    )
    app.keep_image("home_subtitle", sub_img)
    app.stage_canvas.create_image(w // 2, hero_y + 48, image=sub_img)

    # 3 True Frosted-Glass Stat Cards (matching Reference Image 1)
    stat_y = 282
    card_w, card_h, gap = 200, 122, 22
    start_x = w // 2 - (card_w + gap)
    stat_defs = [
        ("🏆", str(stats["total_score"]), "Total Score", t["warning"], (251, 191, 36, 175)),
        ("▶", str(stats["games_won"]), "Games Won", t["accent"], (56, 189, 248, 175)),
        ("🎖", f"{len(stats['achievements'])}/8", "Achievements", t["accent2"], (168, 85, 247, 175)),
    ]
    for idx, (icon, val, caption, col, b_rgba) in enumerate(stat_defs):
        cx = start_x + idx * (card_w + gap)
        crop = (cx - card_w // 2, stat_y - card_h // 2, cx + card_w // 2, stat_y + card_h // 2)
        g_img = ui_kit.make_glass_panel(
            card_w,
            card_h,
            bg_source=bg_pil,
            crop_box=crop,
            radius=18,
            tint_rgba=tint,
            border_rgba=b_rgba,
        )
        app.keep_image(f"home_stat_{idx}", g_img)
        app.stage_canvas.create_image(cx, stat_y, image=g_img)

        box = tk.Frame(app.stage_canvas, bg=inner_bg)
        app.stage_canvas.create_window(cx, stat_y, window=box, width=card_w - 14, height=card_h - 14)
        tk.Label(box, text=icon, font=("Segoe UI", 15), fg=col, bg=inner_bg).pack(pady=(2, 0))
        tk.Label(box, text=val, font=("Segoe UI", 20, "bold"), fg=t["text"], bg=inner_bg).pack()
        tk.Label(box, text=caption, font=("Segoe UI", 9, "bold"), fg=t["muted"], bg=inner_bg).pack()

    # Glowing Primary Play Button directly over background
    play_btn = _make_btn(app, app.stage_canvas, "▶   START GAME", app.start_single_player_game, variant="primary", width=310, height=48, font_size=14)
    app.stage_canvas.create_window(w // 2, 386, window=play_btn)

    # Frosted-Glass Navigation Dock (2 rows of 4 neon pills + utility row)
    dock_h = 224
    dock_y = 542
    dock = _mount_glass_card(app, width=850, height=dock_h, cx=w // 2, cy=dock_y, pad=8)
    d_bg = str(dock.cget("bg"))

    nav_grid = tk.Frame(dock, bg=d_bg)
    nav_grid.pack(fill=tk.X)
    for col in range(4):
        nav_grid.columnconfigure(col, weight=1)

    daily_done = app.leaderboard.has_completed_daily(pname)
    nav_buttons = [
        ("⚡ Difficulty", app.show_difficulty_select, "cyan"),
        ("🗂 Categories", app.show_category_select, "cyan"),
        ("🏆 Leaderboard", app.show_leaderboard, "secondary"),
        ("🎖 Achievements", app.show_achievements, "secondary"),
        ("🎁 Daily Word ✓" if daily_done else "🎁 Daily Word", app.start_daily_challenge, "success" if not daily_done else "secondary"),
        ("⚔️ 2-Player Duel", app.show_multiplayer_setup, "purple"),
        ("📊 Statistics", app.show_stats, "secondary"),
        ("📖 How To Play", app.show_how_to_play, "secondary"),
    ]
    for idx, (lbl, cb, var) in enumerate(nav_buttons):
        r, c = divmod(idx, 4)
        _make_btn(app, nav_grid, lbl, cb, variant=var, width=176, height=38, font_size=10).grid(row=r, column=c, padx=4, pady=5)

    bottom_row = tk.Frame(dock, bg=d_bg)
    bottom_row.pack(pady=(8, 0))
    saved = app.leaderboard.load_saved_game(pname)
    if saved:
        _make_btn(
            app,
            bottom_row,
            f"💾 Resume Saved ({saved.get('mode', 'Easy')})",
            lambda s=saved: app.resume_saved_game(s),
            variant="warning",
            width=210,
            height=36,
            font_size=10,
        ).pack(side=tk.LEFT, padx=6)
    _make_btn(app, bottom_row, "⚙ Settings", app.show_settings, variant="secondary", width=130, height=36, font_size=10).pack(side=tk.LEFT, padx=6)
    _make_btn(app, bottom_row, "✖ Exit", app._on_close, variant="danger", width=110, height=36, font_size=10).pack(side=tk.LEFT, padx=6)


def _create_subpage_shell(app: UltimateHangmanApp, title: str, title_color: str | None = None) -> tuple[tk.Frame, str]:
    """Create a large frosted-glass subpage card with title bar and Back button."""
    w, h = app.canvas_size()
    t = app.theme
    card = _mount_glass_card(app, width=w - 72, height=h - 56, cx=w // 2, cy=h // 2, pad=22)
    bg = str(card.cget("bg"))

    top = tk.Frame(card, bg=bg)
    top.pack(fill=tk.X, pady=(0, 14))
    tk.Label(top, text=title, font=("Segoe UI", 19, "bold"), fg=title_color or t["accent"], bg=bg).pack(side=tk.LEFT)
    _make_btn(app, top, "← Back to Home", app.show_main_menu, variant="secondary", width=145, height=34, font_size=10).pack(side=tk.RIGHT)
    return card, bg


def render_category_screen(app: UltimateHangmanApp) -> None:
    """Render the frosted Category Selection grid."""
    t = app.theme
    card, bg = _create_subpage_shell(app, "🗂 SELECT WORD CATEGORY")

    if app.selected_mode == "Challenge":
        tk.Label(
            card,
            text="Challenge mode picks from Random categories automatically. Selecting a specific category switches mode to Medium.",
            font=("Segoe UI", 10, "italic"),
            fg=t["warning"],
            bg=bg,
        ).pack(anchor="w", pady=(0, 8))

    grid = tk.Frame(card, bg=bg)
    grid.pack(fill=tk.BOTH, expand=True)
    options = ["Random", *CATEGORIES]
    for col in range(3):
        grid.columnconfigure(col, weight=1)

    def _pick(cat: str) -> None:
        app.selected_category = cat
        if app.selected_mode == "Challenge" and cat != "Random":
            app.selected_mode = "Medium"
        app.show_main_menu()

    for idx, cat in enumerate(options):
        r, c = divmod(idx, 3)
        active = app.selected_category == cat
        box = app._make_card(grid, pad=14, bg_key="card_alt")
        if active:
            box.configure(highlightbackground=t["accent"], highlightthickness=2)
        box.grid(row=r, column=c, sticky="nsew", padx=8, pady=7)

        icon = CATEGORY_ICONS.get(cat, "📁")
        count = len(get_words_for(cat))
        tk.Label(box, text=f"{icon}  {cat}", font=("Segoe UI", 14, "bold"), fg=t["text"], bg=t["card_alt"]).pack(anchor="w")
        desc = "Draws randomly across all 6 categories" if cat == "Random" else f"{count} curated words (Easy / Medium / Hard)"
        tk.Label(box, text=desc, font=("Segoe UI", 9), fg=t["muted"], bg=t["card_alt"], wraplength=260, justify=tk.LEFT).pack(anchor="w", pady=(4, 10))
        _make_btn(
            app,
            box,
            "✓ Selected" if active else f"Choose {cat}",
            lambda c_name=cat: _pick(c_name),
            variant="cyan" if active else "secondary",
            width=155,
            height=34,
            font_size=10,
        ).pack(anchor="w")


def render_difficulty_screen(app: UltimateHangmanApp) -> None:
    """Render the 4 Difficulty Mode cards."""
    t = app.theme
    card, bg = _create_subpage_shell(app, "⚡ SELECT DIFFICULTY LEVEL")

    grid = tk.Frame(card, bg=bg)
    grid.pack(fill=tk.BOTH, expand=True)
    for col in range(2):
        grid.columnconfigure(col, weight=1)
    for row in range(2):
        grid.rowconfigure(row, weight=1)

    badges = {
        "Easy": ("🌱", "success", "60s Timer  •  6 Lives  •  Common Words"),
        "Medium": ("⚔️", "cyan", "45s Timer  •  6 Lives  •  Moderate Words"),
        "Hard": ("🔥", "warning", "30s Timer  •  6 Lives  •  Difficult Words"),
        "Challenge": ("⚡", "purple", "20s Blitz  •  6 Lives  •  Random Categories"),
    }

    def _pick_mode(mode_name: str) -> None:
        app.selected_mode = mode_name
        if mode_name == "Challenge":
            app.selected_category = "Random"
        app.show_main_menu()

    for idx, (mode_name, cfg) in enumerate(MODE_CONFIG.items()):
        r, c = divmod(idx, 2)
        active = app.selected_mode == mode_name
        emoji, variant, sub = badges[mode_name]
        box = app._make_card(grid, pad=18, bg_key="card_alt")
        if active:
            box.configure(highlightbackground=t["accent"], highlightthickness=2)
        box.grid(row=r, column=c, sticky="nsew", padx=10, pady=10)

        tk.Label(box, text=f"{emoji}  {mode_name.upper()} MODE", font=("Segoe UI", 16, "bold"), fg=t["text"], bg=t["card_alt"]).pack(anchor="w")
        tk.Label(box, text=sub, font=("Segoe UI", 11, "bold"), fg=t["accent"], bg=t["card_alt"]).pack(anchor="w", pady=(6, 4))
        tk.Label(box, text=cfg["description"], font=("Segoe UI", 10), fg=t["muted"], bg=t["card_alt"]).pack(anchor="w", pady=(0, 14))
        _make_btn(
            app,
            box,
            "✓ Active Mode" if active else f"Select {mode_name}",
            lambda m=mode_name: _pick_mode(m),
            variant="primary" if active else variant,
            width=185,
            height=38,
            font_size=10,
        ).pack(anchor="w")


def render_leaderboard_screen(app: UltimateHangmanApp, limit: int | None = 5, sort_by: str = "total_score") -> None:
    """Render Top 5 or All Players leaderboard view."""
    t = app.theme
    title_txt = "🏆 TOP 5 LEADERBOARD" if limit == 5 else "🏆 ALL PLAYERS LEADERBOARD"
    card, bg = _create_subpage_shell(app, title_txt, title_color=t["warning"])

    controls = tk.Frame(card, bg=bg)
    controls.pack(fill=tk.X, pady=(0, 12))
    next_limit = None if limit == 5 else 5
    _make_btn(
        app,
        controls,
        "Show All Players" if limit == 5 else "Show Top 5",
        lambda: app.show_leaderboard(limit=next_limit, sort_by=sort_by),
        variant="secondary",
        width=155,
        height=34,
        font_size=9,
    ).pack(side=tk.LEFT, padx=(0, 8))
    next_sort = "best_score" if sort_by == "total_score" else "total_score"
    _make_btn(
        app,
        controls,
        "Sort: Best Round" if sort_by == "total_score" else "Sort: Total Score",
        lambda: app.show_leaderboard(limit=limit, sort_by=next_sort),
        variant="cyan",
        width=165,
        height=34,
        font_size=9,
    ).pack(side=tk.LEFT)

    rows = app.leaderboard.get_top_players(limit=limit, sort_by=sort_by)
    if not rows:
        tk.Label(card, text="No player scores recorded yet. Win a round to claim #1!", font=("Segoe UI", 12), fg=t["muted"], bg=bg).pack(pady=40)
        return

    table = app._make_card(card, pad=12, bg_key="card_alt")
    table.pack(fill=tk.BOTH, expand=True)
    headers = ("Rank", "Player", "Total Score", "Best Round", "Wins", "Win Rate")
    hdr_row = tk.Frame(table, bg=t["card_alt"])
    hdr_row.pack(fill=tk.X, pady=(0, 8))
    widths = (8, 22, 14, 14, 10, 12)
    for h_text, w_col in zip(headers, widths):
        tk.Label(hdr_row, text=h_text, width=w_col, anchor="w", font=("Segoe UI", 11, "bold"), fg=t["accent"], bg=t["card_alt"]).pack(side=tk.LEFT, padx=4)

    pname = (app.player_name or "").lower()
    for entry in rows:
        r_fr = tk.Frame(table, bg=t["card"], padx=8, pady=9)
        r_fr.pack(fill=tk.X, pady=3)
        medal = {1: "🥇 1", 2: "🥈 2", 3: "🥉 3"}.get(entry["rank"], f"   {entry['rank']}")
        is_me = entry["name"].lower() == pname
        fg = t["accent"] if is_me else t["text"]
        vals = (
            medal,
            entry["name"] + (" (You)" if is_me else ""),
            str(entry["total_score"]),
            str(entry["best_score"]),
            f"{entry['games_won']}/{entry['games_played']}",
            f"{entry['win_rate']}%",
        )
        for val, w_col in zip(vals, widths):
            tk.Label(r_fr, text=val, width=w_col, anchor="w", font=("Segoe UI", 11, "bold" if is_me else "normal"), fg=fg, bg=t["card"]).pack(side=tk.LEFT, padx=4)


def render_achievements_screen(app: UltimateHangmanApp) -> None:
    """Render Achievements grid showing unlocked and locked badges."""
    t = app.theme
    pname = app.player_name or "Player"
    stats = app.leaderboard.get_player_stats(pname)
    items = get_achievements_status(stats.get("achievements", []))
    unlocked_count = sum(1 for item in items if item["unlocked"])

    card, bg = _create_subpage_shell(app, f"🎖 ACHIEVEMENTS  ({unlocked_count}/{len(items)} Unlocked)")

    grid = tk.Frame(card, bg=bg)
    grid.pack(fill=tk.BOTH, expand=True)
    grid.columnconfigure(0, weight=1)
    grid.columnconfigure(1, weight=1)

    for idx, item in enumerate(items):
        r, c = divmod(idx, 2)
        unlocked = item["unlocked"]
        box = app._make_card(grid, pad=14, bg_key="card_alt")
        if unlocked:
            box.configure(highlightbackground=t["success"], highlightthickness=2)
        box.grid(row=r, column=c, sticky="nsew", padx=8, pady=7)

        badge = "UNLOCKED ✓" if unlocked else "LOCKED 🔒"
        badge_fg = t["success"] if unlocked else t["muted"]
        top_row = tk.Frame(box, bg=t["card_alt"])
        top_row.pack(fill=tk.X)
        tk.Label(top_row, text=f"{item['icon']}  {item['name']}", font=("Segoe UI", 12, "bold"), fg=t["text"] if unlocked else t["muted"], bg=t["card_alt"]).pack(side=tk.LEFT)
        tk.Label(top_row, text=badge, font=("Segoe UI", 9, "bold"), fg=badge_fg, bg=t["card_alt"]).pack(side=tk.RIGHT)
        tk.Label(box, text=item["description"], font=("Segoe UI", 10), fg=t["text"] if unlocked else t["muted"], bg=t["card_alt"], anchor="w").pack(anchor="w", pady=(6, 0))


def render_stats_screen(app: UltimateHangmanApp) -> None:
    """Render player performance statistics grid."""
    t = app.theme
    pname = app.player_name or "Player"
    stats = app.leaderboard.get_player_stats(pname)

    card, bg = _create_subpage_shell(app, f"📊 PERFORMANCE STATS — {pname.upper()}")

    grid = tk.Frame(card, bg=bg)
    grid.pack(fill=tk.BOTH, expand=True)
    for col in range(3):
        grid.columnconfigure(col, weight=1)

    fastest = f"{stats['fastest_win']}s" if stats.get("fastest_win") is not None else "—"
    metrics = [
        ("Total Score", str(stats["total_score"]), t["success"]),
        ("Best Round Score", str(stats["best_score"]), t["accent"]),
        ("Games Played", str(stats["games_played"]), t["text"]),
        ("Games Won", str(stats["games_won"]), t["success"]),
        ("Win Rate", f"{stats['win_rate']}%", t["accent"]),
        ("Letter Accuracy", f"{stats['accuracy']}%", t["warning"]),
        ("Current Win Streak", str(stats["current_streak"]), t["accent2"]),
        ("Best Win Streak", str(stats["best_streak"]), t["accent2"]),
        ("Fastest Win Time", fastest, t["warning"]),
        ("Perfect Wins (0 Mistakes)", str(stats["perfect_wins"]), t["success"]),
        ("Total Hints Used", str(stats["total_hints_used"]), t["muted"]),
        ("Daily Challenges Solved", str(len(stats.get("daily_completed_dates", []))), t["accent"]),
    ]
    for idx, (label, value, color) in enumerate(metrics):
        r, c = divmod(idx, 3)
        box = app._make_card(grid, pad=14, bg_key="card_alt")
        box.grid(row=r, column=c, sticky="nsew", padx=6, pady=6)
        tk.Label(box, text=label, font=("Segoe UI", 9, "bold"), fg=t["muted"], bg=t["card_alt"]).pack(anchor="w")
        tk.Label(box, text=value, font=("Segoe UI", 20, "bold"), fg=color, bg=t["card_alt"]).pack(anchor="w", pady=(4, 0))


def render_settings_screen(app: UltimateHangmanApp) -> None:
    """Render Settings view backed by SettingsManager."""
    t = app.theme
    cfg = app.settings_manager.settings
    card, bg = _create_subpage_shell(app, "⚙ GAME SETTINGS", title_color=t["accent2"])

    theme_var = tk.StringVar(value=app.theme_name)
    sound_var = tk.BooleanVar(value=app.sound.enabled)
    anim_var = tk.BooleanVar(value=cfg.animations_enabled)
    mode_var = tk.StringVar(value=app.selected_mode)
    cat_var = tk.StringVar(value=app.selected_category)

    grid = tk.Frame(card, bg=bg)
    grid.pack(fill=tk.BOTH, expand=True)
    grid.columnconfigure(0, weight=1)
    grid.columnconfigure(1, weight=1)

    left = app._make_card(grid, pad=18, bg_key="card_alt")
    left.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=6)
    tk.Label(left, text="APPEARANCE & AUDIO", font=("Segoe UI", 12, "bold"), fg=t["accent"], bg=t["card_alt"]).pack(anchor="w", pady=(0, 10))
    tk.Label(left, text="Color Theme:", font=("Segoe UI", 10, "bold"), fg=t["text"], bg=t["card_alt"]).pack(anchor="w")
    for val, txt in (("dark", "🌙 Neon Dark Gaming (Recommended)"), ("light", "☀️ Clean Light Mode")):
        tk.Radiobutton(
            left, text=txt, variable=theme_var, value=val,
            bg=t["card_alt"], fg=t["text"], selectcolor=t["card"], activebackground=t["card_alt"], font=("Segoe UI", 10),
        ).pack(anchor="w", pady=2)

    tk.Checkbutton(
        left, text="🔊 Enable Arcade Sound Effects", variable=sound_var,
        bg=t["card_alt"], fg=t["text"], selectcolor=t["card"], activebackground=t["card_alt"], font=("Segoe UI", 10, "bold"),
    ).pack(anchor="w", pady=(14, 4))

    tk.Checkbutton(
        left, text="🎨 Enable Animated Hangman Drawing", variable=anim_var,
        bg=t["card_alt"], fg=t["text"], selectcolor=t["card"], activebackground=t["card_alt"], font=("Segoe UI", 10, "bold"),
    ).pack(anchor="w", pady=4)

    right = app._make_card(grid, pad=18, bg_key="card_alt")
    right.grid(row=0, column=1, sticky="nsew", padx=(8, 0), pady=6)
    tk.Label(right, text="DEFAULT GAME SETUP", font=("Segoe UI", 12, "bold"), fg=t["accent2"], bg=t["card_alt"]).pack(anchor="w", pady=(0, 10))
    tk.Label(right, text="Default Difficulty:", font=("Segoe UI", 10, "bold"), fg=t["text"], bg=t["card_alt"]).pack(anchor="w")
    m_row = tk.Frame(right, bg=t["card_alt"])
    m_row.pack(anchor="w", pady=(2, 10))
    for m in GAME_MODES:
        tk.Radiobutton(
            m_row, text=m, variable=mode_var, value=m,
            bg=t["card_alt"], fg=t["text"], selectcolor=t["card"], activebackground=t["card_alt"], font=("Segoe UI", 9),
        ).pack(side=tk.LEFT, padx=(0, 8))

    tk.Label(right, text="Default Category:", font=("Segoe UI", 10, "bold"), fg=t["text"], bg=t["card_alt"]).pack(anchor="w")
    c_grid = tk.Frame(right, bg=t["card_alt"])
    c_grid.pack(anchor="w", pady=(2, 8))
    for idx, cat in enumerate(["Random", *CATEGORIES]):
        r, c = divmod(idx, 3)
        tk.Radiobutton(
            c_grid, text=cat, variable=cat_var, value=cat,
            bg=t["card_alt"], fg=t["text"], selectcolor=t["card"], activebackground=t["card_alt"], font=("Segoe UI", 9),
        ).grid(row=r, column=c, sticky="w", padx=(0, 10))

    def _save_settings() -> None:
        cfg.theme = theme_var.get()
        cfg.sound_enabled = sound_var.get()
        cfg.animations_enabled = anim_var.get()
        cfg.default_mode = mode_var.get()
        cfg.default_category = "Random" if cfg.default_mode == "Challenge" else cat_var.get()
        app.settings_manager.save()
        app.apply_settings(cfg)
        app.show_main_menu()

    def _reset_settings() -> None:
        defaults = app.settings_manager.reset_defaults()
        app.apply_settings(defaults)
        app.show_settings()

    footer = tk.Frame(card, bg=bg)
    footer.pack(pady=(12, 0))
    _make_btn(app, footer, "✓ Save Settings", _save_settings, variant="primary", width=165, height=38, font_size=10).pack(side=tk.LEFT, padx=8)
    _make_btn(app, footer, "↺ Reset Defaults", _reset_settings, variant="secondary", width=165, height=38, font_size=10).pack(side=tk.LEFT, padx=8)


def render_how_to_play_screen(app: UltimateHangmanApp) -> None:
    """Render rules, scoring, and controls overview."""
    t = app.theme
    card, bg = _create_subpage_shell(app, "📖 HOW TO PLAY & SCORING RULES")

    cols = tk.Frame(card, bg=bg)
    cols.pack(fill=tk.BOTH, expand=True)
    cols.columnconfigure(0, weight=1)
    cols.columnconfigure(1, weight=1)

    left = app._make_card(cols, pad=18, bg_key="card_alt")
    left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
    tk.Label(left, text="RULES & GAME MODES", font=("Segoe UI", 13, "bold"), fg=t["accent"], bg=t["card_alt"]).pack(anchor="w", pady=(0, 8))
    rules_text = (
        "• Guess the hidden word one letter at a time using your keyboard or on-screen keys.\n"
        "• You start every round with 6 lives (❤️ 6/6). Each wrong guess costs 1 life.\n"
        "• Beat the countdown timer before it hits 0 seconds:\n"
        "   - Easy Mode: 60s  |  Common words\n"
        "   - Medium Mode: 45s  |  Moderate words\n"
        "   - Hard Mode: 30s  |  Difficult words\n"
        "   - Challenge Mode: 20s  |  Random categories\n\n"
        "• Three Strategic Hints (-20 pts each):\n"
        "   - Hint 1: Show word description clue\n"
        "   - Hint 2: Reveal one random hidden letter\n"
        "   - Hint 3: Reveal the hidden category (Random/Challenge)"
    )
    tk.Label(left, text=rules_text, font=("Segoe UI", 10), fg=t["text"], bg=t["card_alt"], justify=tk.LEFT, wraplength=440).pack(anchor="w")

    right = app._make_card(cols, pad=18, bg_key="card_alt")
    right.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
    tk.Label(right, text="SCORING & ACHIEVEMENTS", font=("Segoe UI", 13, "bold"), fg=t["success"], bg=t["card_alt"]).pack(anchor="w", pady=(0, 8))
    scoring_text = (
        "Scoring Table:\n"
        "   • Correct letter guessed:      +10 pts\n"
        "   • Complete the word:           +50 pts\n"
        "   • Complete with 0 mistakes:   +100 bonus\n"
        "   • Use any hint:                -20 pts\n"
        "   • Incorrect guess:              -5 pts\n\n"
        "Core Achievements:\n"
        "   🏆 First Victory — Win your first game\n"
        "   💎 Perfect Player — Win with 0 mistakes\n"
        "   👑 Word Master — Win 10 games\n"
        "   ⚡ Speed Champion — Win within 10 seconds\n"
        "   💡 Hint Master — Win using at least one hint"
    )
    tk.Label(right, text=scoring_text, font=("Segoe UI", 10), fg=t["text"], bg=t["card_alt"], justify=tk.LEFT, wraplength=440).pack(anchor="w")
