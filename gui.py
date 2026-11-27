"""Tkinter + Pillow Neon Glassmorphic Desktop GUI for Ultimate Hangman."""

from __future__ import annotations

from datetime import date
import math
import random
import tkinter as tk
from tkinter import messagebox
from typing import Any

from PIL import Image, ImageTk

from assets_generator import ensure_assets
from game import HangmanGame, MODE_CONFIG
import home
from leaderboard import LeaderboardManager
from settings import GameSettings, SettingsManager
from sound import SoundManager
import ui_kit
from words import WordEntry, get_daily_word, select_word, validate_custom_word

THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "bg": "#110A2B",
        "card": "#1D1446",
        "card_alt": "#261B59",
        "border": "#6D54C7",
        "text": "#F8FAFC",
        "muted": "#C4B5FD",
        "accent": "#38BDF8",
        "accent_fg": "#081226",
        "accent2": "#A855F7",
        "pink": "#F472B6",
        "success": "#10B981",
        "warning": "#FBBF24",
        "danger": "#F43F5E",
        "key_bg": "#2B215C",
        "key_hover": "#3D2F80",
        "key_fg": "#F8FAFC",
        "canvas_bg": "#120D32",
        "gallows": "#E2E8F0",
        "figure": "#38BDF8",
        "figure_glow": "#1D4ED8",
    },
    "light": {
        "bg": "#EEF2FF",
        "card": "#F6F8FF",
        "card_alt": "#E8ECFA",
        "border": "#A5B4FC",
        "text": "#0F172A",
        "muted": "#475569",
        "accent": "#0284C7",
        "accent_fg": "#FFFFFF",
        "accent2": "#7C3AED",
        "pink": "#DB2777",
        "success": "#059669",
        "warning": "#D97706",
        "danger": "#DC2626",
        "key_bg": "#E2E8F0",
        "key_hover": "#CBD5E1",
        "key_fg": "#0F172A",
        "canvas_bg": "#F8FAFC",
        "gallows": "#334155",
        "figure": "#0284C7",
        "figure_glow": "#BAE6FD",
    },
}


class HeartsBar(tk.Canvas):
    """Draws crisp glossy vector heart icons for remaining lives."""

    def __init__(self, master: tk.Misc, theme: dict[str, str], max_lives: int = 6) -> None:
        super().__init__(
            master,
            width=192,
            height=30,
            bg=theme["card_alt"],
            highlightthickness=0,
            bd=0,
        )
        self.theme = theme
        self.max_lives = max_lives
        self.set_lives(max_lives)

    def _draw_heart(self, cx: int, cy: int, size: int, filled: bool) -> None:
        pts: list[float] = []
        for deg in range(0, 360, 15):
            t = math.radians(deg)
            x = 16 * (math.sin(t) ** 3)
            y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
            pts.extend([cx + (x / 16.0) * size, cy + (y / 16.0) * size])
        if filled:
            self.create_polygon(pts, fill=self.theme["danger"], outline=self.theme["pink"], width=1.5, smooth=True)
        else:
            self.create_polygon(pts, fill=self.theme["bg"], outline=self.theme["border"], width=1.5, smooth=True)

    def set_lives(self, lives: int) -> None:
        self.delete("all")
        spacing = 30
        start_x = 21
        for idx in range(self.max_lives):
            self._draw_heart(start_x + idx * spacing, 15, size=10, filled=(idx < lives))


class HangmanCanvas(tk.Canvas):
    """Animated neon-glow Hangman gallows and progressive figure drawing canvas."""

    def __init__(self, master: tk.Misc, theme: dict[str, str], animations_enabled: bool = True, **kwargs: Any) -> None:
        super().__init__(
            master,
            width=245,
            height=225,
            bg=theme["canvas_bg"],
            highlightthickness=2,
            highlightbackground=theme["accent2"],
            **kwargs,
        )
        self.theme = theme
        self.animations_enabled = animations_enabled
        self._drawn_parts = 0
        self._anim_jobs: list[str] = []
        self._confetti_items: list[dict[str, Any]] = []
        self._draw_gallows()

    def _cancel_anims(self) -> None:
        for job in self._anim_jobs:
            try:
                self.after_cancel(job)
            except tk.TclError:
                pass
        self._anim_jobs.clear()

    def _draw_gallows(self) -> None:
        self.delete("all")
        # Subtle spotlight halo inside canvas
        self.create_oval(76, 36, 224, 198, fill="", outline=self.theme["card_alt"], width=2)
        g = self.theme["gallows"]
        muted = self.theme["muted"]
        warn = self.theme["pink"]
        self.create_line(28, 202, 212, 202, fill=g, width=4, capstyle=tk.ROUND)
        self.create_line(64, 202, 64, 26, fill=g, width=4, capstyle=tk.ROUND)
        self.create_line(64, 26, 160, 26, fill=g, width=4, capstyle=tk.ROUND)
        self.create_line(64, 60, 98, 26, fill=muted, width=3, capstyle=tk.ROUND)
        self.create_line(160, 26, 160, 48, fill=warn, width=3, capstyle=tk.ROUND)

    def sync_instant(self, mistakes: int, status: str = "playing") -> None:
        """Draw gallows and exact number of body parts without animation."""
        self._cancel_anims()
        self._draw_gallows()
        self._drawn_parts = 0
        for step in range(1, min(6, mistakes) + 1):
            self._draw_part_instant(step)
            self._drawn_parts = step
        self._draw_face(mistakes, status)

    def update_mistakes(self, mistakes: int, status: str = "playing") -> None:
        """Animate newly added mistake body parts smoothly."""
        target = min(6, mistakes)
        if not self.animations_enabled or target < self._drawn_parts:
            self.sync_instant(target, status)
            return
        if target == self._drawn_parts:
            self._draw_face(target, status)
            return
        for step in range(self._drawn_parts + 1, target + 1):
            if step == target:
                self._animate_part(step, status)
            else:
                self._draw_part_instant(step)
        self._drawn_parts = target

    def _draw_part_instant(self, step: int) -> None:
        c = self.theme["danger"] if step == 6 else self.theme["figure"]
        glow = self.theme["figure_glow"]
        if step == 1:
            self.create_oval(140, 48, 180, 88, outline=glow, width=7, tags="figure")
            self.create_oval(140, 48, 180, 88, outline=c, width=3.5, tags="figure")
            return
        coords_map = {
            2: (160, 88, 160, 144),
            3: (160, 102, 130, 128),
            4: (160, 102, 190, 128),
            5: (160, 144, 136, 182),
            6: (160, 144, 184, 182),
        }
        x0, y0, x1, y1 = coords_map[step]
        self.create_line(x0, y0, x1, y1, fill=glow, width=7, capstyle=tk.ROUND, tags="figure")
        self.create_line(x0, y0, x1, y1, fill=c, width=3.5, capstyle=tk.ROUND, tags="figure")

    def _animate_part(self, step: int, status: str) -> None:
        c = self.theme["danger"] if step == 6 else self.theme["figure"]
        glow = self.theme["figure_glow"]
        frames = 10
        delay_ms = 18

        if step == 1:
            arc_id = self.create_arc(
                140, 48, 180, 88, start=90, extent=-1, style=tk.ARC, outline=c, width=3.5, tags="figure",
            )

            def _step_head(frame: int = 1) -> None:
                if not self.winfo_exists():
                    return
                self.itemconfigure(arc_id, extent=-int(359 * (frame / frames)))
                if frame < frames:
                    self._anim_jobs.append(self.after(delay_ms, lambda: _step_head(frame + 1)))
                else:
                    self.delete(arc_id)
                    self.create_oval(140, 48, 180, 88, outline=glow, width=7, tags="figure")
                    self.create_oval(140, 48, 180, 88, outline=c, width=3.5, tags="figure")
                    self._draw_face(step, status)

            _step_head()
            return

        coords_map = {
            2: (160, 88, 160, 144),
            3: (160, 102, 130, 128),
            4: (160, 102, 190, 128),
            5: (160, 144, 136, 182),
            6: (160, 144, 184, 182),
        }
        x0, y0, x1, y1 = coords_map[step]
        glow_id = self.create_line(x0, y0, x0, y0, fill=glow, width=7, capstyle=tk.ROUND, tags="figure")
        line_id = self.create_line(x0, y0, x0, y0, fill=c, width=3.5, capstyle=tk.ROUND, tags="figure")

        def _step_line(frame: int = 1) -> None:
            if not self.winfo_exists():
                return
            t = frame / frames
            cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            self.coords(glow_id, x0, y0, cx, cy)
            self.coords(line_id, x0, y0, cx, cy)
            if frame < frames:
                self._anim_jobs.append(self.after(delay_ms, lambda: _step_line(frame + 1)))
            else:
                self._draw_face(step, status)

        _step_line()

    def _draw_face(self, mistakes: int, status: str) -> None:
        self.delete("face")
        if mistakes < 1:
            return
        eye_color = self.theme["danger"] if status in ("lost_lives", "lost_time") else self.theme["text"]
        if status in ("lost_lives", "lost_time"):
            self.create_line(150, 61, 156, 67, fill=eye_color, width=2, tags="face")
            self.create_line(156, 61, 150, 67, fill=eye_color, width=2, tags="face")
            self.create_line(164, 61, 170, 67, fill=eye_color, width=2, tags="face")
            self.create_line(170, 61, 164, 67, fill=eye_color, width=2, tags="face")
            self.create_arc(153, 73, 167, 83, start=20, extent=140, style=tk.ARC, outline=eye_color, width=2, tags="face")
        elif status == "won":
            self.create_oval(150, 62, 155, 67, fill=self.theme["success"], outline="", tags="face")
            self.create_oval(165, 62, 170, 67, fill=self.theme["success"], outline="", tags="face")
            self.create_arc(152, 68, 168, 79, start=200, extent=140, style=tk.ARC, outline=self.theme["success"], width=2, tags="face")
        else:
            self.create_oval(150, 62, 155, 67, fill=eye_color, outline="", tags="face")
            self.create_oval(165, 62, 170, 67, fill=eye_color, outline="", tags="face")
            if mistakes >= 5:
                self.create_oval(157, 72, 163, 78, outline=self.theme["warning"], width=2, tags="face")
            else:
                self.create_line(154, 75, 166, 75, fill=eye_color, width=2, tags="face")

    def celebrate(self) -> None:
        """Spawn brief celebratory confetti particles on victory."""
        if not self.animations_enabled:
            return
        colors = [self.theme["accent"], self.theme["success"], self.theme["warning"], self.theme["pink"]]
        self._confetti_items = []
        for _ in range(22):
            x = random.randint(20, 225)
            y = random.randint(10, 75)
            size = random.randint(4, 7)
            item = self.create_oval(x, y, x + size, y + size, fill=random.choice(colors), outline="", tags="confetti")
            self._confetti_items.append({"id": item, "dx": random.uniform(-1.6, 1.6), "dy": random.uniform(2.5, 5.0)})

        def _tick(step: int = 0) -> None:
            if not self.winfo_exists() or step >= 28:
                return
            for p in self._confetti_items:
                self.move(p["id"], p["dx"], p["dy"])
            self._anim_jobs.append(self.after(28, lambda: _tick(step + 1)))

        _tick()


class UltimateHangmanApp:
    """Main Tkinter desktop application controller with glassmorphic canvas stage."""

    def __init__(
        self,
        root: tk.Tk,
        leaderboard: LeaderboardManager | None = None,
        settings_manager: SettingsManager | None = None,
    ) -> None:
        self.root = root
        self.root.title("Ultimate Hangman – Desktop Edition")
        self.root.geometry("1160x740")
        self.root.minsize(1020, 680)

        self.assets_dir = ensure_assets()
        self.leaderboard = leaderboard or LeaderboardManager()
        self.settings_manager = settings_manager or SettingsManager()
        cfg = self.settings_manager.settings

        self.sound = SoundManager(enabled=cfg.sound_enabled)
        self.theme_name = cfg.theme
        self.animations_enabled = cfg.animations_enabled
        self.selected_category = cfg.default_category
        self.selected_mode = cfg.default_mode
        self.player_name: str | None = None
        self.current_game: HangmanGame | None = None
        self.current_screen: str = "login"
        self._timer_after_id: str | None = None
        self._finish_after_id: str | None = None
        self._resize_after_id: str | None = None

        self._images: dict[str, Any] = {}
        self._screen_images: dict[str, Any] = {}
        self._scaled_bg_pil: Image.Image | None = None
        self._scaled_bg_size: tuple[int, int] | None = None
        self._bg_item_id: int | None = None
        self.multiplayer_state: dict[str, Any] | None = None

        # Gameplay UI references
        self._hangman_canvas: HangmanCanvas | None = None
        self._hearts_bar: HeartsBar | None = None
        self._key_buttons: dict[str, tk.Button] = {}
        self._timer_label: tk.Label | None = None
        self._timer_bar: tk.Canvas | None = None
        self._lives_text_label: tk.Label | None = None
        self._score_label: tk.Label | None = None
        self._word_frame: tk.Frame | None = None
        self._feedback_label: tk.Label | None = None
        self._hint_box: tk.Label | None = None
        self._correct_label: tk.Label | None = None
        self._wrong_label: tk.Label | None = None
        self._category_badge: tk.Label | None = None
        self._hint1_btn: tk.Button | None = None
        self._hint2_btn: tk.Button | None = None
        self._hint3_btn: tk.Button | None = None

        self._load_images()
        self.stage_canvas = tk.Canvas(self.root, bg=self.theme["bg"], highlightthickness=0, bd=0)
        self.stage_canvas.place(x=0, y=0, relwidth=1, relheight=1)
        self._refresh_background()

        self.root.bind("<Configure>", self._on_resize)
        self.root.bind("<KeyPress>", self._on_key_press)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.show_login()

    @property
    def theme(self) -> dict[str, str]:
        return THEMES[self.theme_name]

    def canvas_size(self) -> tuple[int, int]:
        """Return safe current window dimensions (defaults to 1160x740 if unmapped)."""
        rw = self.root.winfo_width()
        rh = self.root.winfo_height()
        w = max(1020, rw) if rw > 10 else 1160
        h = max(680, rh) if rh > 10 else 740
        return w, h

    def keep_image(self, key: str, photo: Any) -> None:
        """Retain a screen-scoped PhotoImage reference so Tkinter doesn't GC it."""
        self._screen_images[key] = photo

    def get_scaled_bg_pil(self) -> Image.Image:
        """Return a Pillow background image sized to the current window."""
        w, h = self.canvas_size()
        if self._scaled_bg_pil is None or self._scaled_bg_size != (w, h):
            if self.theme_name == "dark":
                self._scaled_bg_pil = self._raw_bg.resize((w, h), Image.Resampling.BILINEAR)
            else:
                self._scaled_bg_pil = Image.new("RGB", (w, h), (238, 242, 255))
            self._scaled_bg_size = (w, h)
        return self._scaled_bg_pil

    def apply_settings(self, cfg: GameSettings) -> None:
        """Apply updated GameSettings across theme, audio, animations, and defaults."""
        self.theme_name = cfg.theme
        self.sound.set_enabled(cfg.sound_enabled)
        self.animations_enabled = cfg.animations_enabled
        self.selected_mode = cfg.default_mode
        self.selected_category = "Random" if cfg.default_mode == "Challenge" else cfg.default_category
        self._scaled_bg_pil = None
        self._refresh_background()

    def _load_images(self) -> None:
        logo_img = Image.open(self.assets_dir / "logo.png")
        self._images["logo_lg"] = ImageTk.PhotoImage(logo_img.resize((88, 88), Image.Resampling.LANCZOS))
        self._images["logo_sm"] = ImageTk.PhotoImage(logo_img.resize((44, 44), Image.Resampling.LANCZOS))
        self._images["logo_icon"] = ImageTk.PhotoImage(logo_img.resize((64, 64), Image.Resampling.LANCZOS))
        self.root.iconphoto(True, self._images["logo_icon"])

        win_img = Image.open(self.assets_dir / "win.png").resize((84, 84), Image.Resampling.LANCZOS)
        go_img = Image.open(self.assets_dir / "gameover.png").resize((84, 84), Image.Resampling.LANCZOS)
        self._images["win"] = ImageTk.PhotoImage(win_img)
        self._images["gameover"] = ImageTk.PhotoImage(go_img)
        self._raw_bg = Image.open(self.assets_dir / "background.png")

    def _refresh_background(self) -> None:
        w, h = self.canvas_size()
        self.stage_canvas.configure(bg=self.theme["bg"])
        if self.theme_name == "dark":
            bg_pil = self.get_scaled_bg_pil()
            photo = ImageTk.PhotoImage(bg_pil)
            self._images["bg_photo"] = photo
            if self._bg_item_id is None:
                self._bg_item_id = self.stage_canvas.create_image(0, 0, anchor="nw", image=photo, tags="bg")
            else:
                self.stage_canvas.itemconfigure(self._bg_item_id, image=photo)
            self.stage_canvas.tag_lower("bg")
        else:
            if self._bg_item_id is not None:
                self.stage_canvas.delete(self._bg_item_id)
                self._bg_item_id = None

    def _on_resize(self, event: tk.Event[Any]) -> None:
        if event.widget is not self.root:
            return
        w, h = self.canvas_size()
        if self._scaled_bg_size == (w, h):
            return
        self._refresh_background()
        if self.current_screen in ("login", "menu", "category", "difficulty", "leaderboard", "achievements", "stats", "settings", "howto"):
            if self._resize_after_id is not None:
                try:
                    self.root.after_cancel(self._resize_after_id)
                except tk.TclError:
                    pass
            self._resize_after_id = self.root.after(120, self._rerender_current_screen)

    def _cancel_timer(self) -> None:
        for attr in ("_timer_after_id", "_finish_after_id"):
            job = getattr(self, attr)
            if job is not None:
                try:
                    self.root.after_cancel(job)
                except tk.TclError:
                    pass
                setattr(self, attr, None)

    def _clear_content(self) -> None:
        self._cancel_timer()
        for child in list(self.stage_canvas.winfo_children()):
            child.destroy()
        for item_id in self.stage_canvas.find_all():
            if item_id != self._bg_item_id:
                self.stage_canvas.delete(item_id)
        self._screen_images.clear()
        self._hangman_canvas = None
        self._hearts_bar = None
        self._key_buttons = {}
        self._refresh_background()

    def _make_button(
        self,
        parent: tk.Misc,
        text: str,
        command: Any,
        variant: str = "secondary",
        font_size: int = 10,
        bold: bool = True,
        pady: int = 7,
        padx: int = 14,
        width: int | None = None,
    ) -> tk.Button:
        t = self.theme
        palette = {
            "primary": (t["accent"], t["accent_fg"], t["accent2"]),
            "secondary": (t["card_alt"], t["text"], t["border"]),
            "success": (t["success"], "#FFFFFF", "#059669"),
            "danger": (t["danger"], "#FFFFFF", "#BE123C"),
            "warning": (t["warning"], "#0F172A", "#D97706"),
            "purple": (t["accent2"], "#FFFFFF", t["pink"]),
        }
        bg, fg, active = palette.get(variant, palette["secondary"])
        weight = "bold" if bold else "normal"
        opts: dict[str, Any] = {
            "text": text,
            "command": lambda: (self.sound.play("click"), command()),
            "bg": bg,
            "fg": fg,
            "activebackground": active,
            "activeforeground": fg,
            "relief": tk.FLAT,
            "bd": 0,
            "cursor": "hand2",
            "font": ("Segoe UI", font_size, weight),
            "padx": padx,
            "pady": pady,
        }
        if width is not None:
            opts["width"] = width
        btn = tk.Button(parent, **opts)
        btn.bind("<Enter>", lambda _e: btn.configure(bg=active) if str(btn["state"]) != "disabled" else None)
        btn.bind("<Leave>", lambda _e: btn.configure(bg=bg) if str(btn["state"]) != "disabled" else None)
        return btn

    def _make_card(self, parent: tk.Misc, pad: int = 16, bg_key: str = "card") -> tk.Frame:
        t = self.theme
        return tk.Frame(
            parent,
            bg=t[bg_key],
            highlightbackground=t["border"],
            highlightthickness=1,
            padx=pad,
            pady=pad,
        )

    def _toggle_theme(self) -> None:
        self.theme_name = "light" if self.theme_name == "dark" else "dark"
        self.settings_manager.settings.theme = self.theme_name
        self.settings_manager.save()
        self._scaled_bg_pil = None
        self._refresh_background()
        self._rerender_current_screen()

    def _toggle_sound(self) -> None:
        self.sound.set_enabled(not self.sound.enabled)
        self.settings_manager.settings.sound_enabled = self.sound.enabled
        self.settings_manager.save()
        self._rerender_current_screen()

    def _rerender_current_screen(self) -> None:
        self._resize_after_id = None
        screen = self.current_screen
        if screen == "login":
            self.show_login()
        elif screen == "menu":
            self.show_main_menu()
        elif screen == "category":
            self.show_category_select()
        elif screen == "difficulty":
            self.show_difficulty_select()
        elif screen == "leaderboard":
            self.show_leaderboard()
        elif screen == "achievements":
            self.show_achievements()
        elif screen == "stats":
            self.show_stats()
        elif screen == "settings":
            self.show_settings()
        elif screen == "howto":
            self.show_how_to_play()
        elif screen == "multiplayer_setup":
            self.show_multiplayer_setup()
        elif screen == "game" and self.current_game is not None:
            self._render_game_screen()
        elif screen == "gameover":
            self.show_main_menu()

    def _on_close(self) -> None:
        self._cancel_timer()
        self.root.destroy()

    # =========================================================================
    # DELEGATED NAVIGATION VIEWS (home.py)
    # =========================================================================
    def show_login(self) -> None:
        self.current_screen = "login"
        self._clear_content()
        home.render_login_screen(self)

    def show_main_menu(self) -> None:
        self.current_screen = "menu"
        self.multiplayer_state = None
        self._clear_content()
        home.render_home_screen(self)

    def show_category_select(self) -> None:
        self.current_screen = "category"
        self._clear_content()
        home.render_category_screen(self)

    def show_difficulty_select(self) -> None:
        self.current_screen = "difficulty"
        self._clear_content()
        home.render_difficulty_screen(self)

    def show_leaderboard(self, limit: int | None = 5, sort_by: str = "total_score") -> None:
        self.current_screen = "leaderboard"
        self._clear_content()
        home.render_leaderboard_screen(self, limit=limit, sort_by=sort_by)

    def show_achievements(self) -> None:
        self.current_screen = "achievements"
        self._clear_content()
        home.render_achievements_screen(self)

    def show_stats(self) -> None:
        self.current_screen = "stats"
        self._clear_content()
        home.render_stats_screen(self)

    def show_settings(self) -> None:
        self.current_screen = "settings"
        self._clear_content()
        home.render_settings_screen(self)

    def show_how_to_play(self) -> None:
        self.current_screen = "howto"
        self._clear_content()
        home.render_how_to_play_screen(self)

    # =========================================================================
    # 3-COLUMN GLASSMORPHIC GAMEPLAY SCREEN
    # =========================================================================
    def start_single_player_game(self) -> None:
        pname = self.player_name or "Player"
        self.multiplayer_state = None
        self.current_game = HangmanGame(
            player_name=pname,
            mode=self.selected_mode,
            category=self.selected_category,
        )
        self._render_game_screen()

    def start_daily_challenge(self) -> None:
        pname = self.player_name or "Player"
        self.multiplayer_state = None
        daily_entry = get_daily_word(date.today())
        self.current_game = HangmanGame(
            player_name=pname,
            mode="Medium",
            category=daily_entry.category,
            word_entry=daily_entry,
            is_daily=True,
        )
        self._render_game_screen()

    def resume_saved_game(self, saved_state: dict[str, Any]) -> None:
        self.multiplayer_state = None
        self.current_game = HangmanGame.from_dict(saved_state)
        self.leaderboard.clear_saved_game()
        self._render_game_screen()

    def _render_game_screen(self) -> None:
        assert self.current_game is not None
        self.current_screen = "game"
        self._clear_content()
        t = self.theme
        game = self.current_game
        stats = self.leaderboard.get_player_stats(game.player_name)
        w, h = self.canvas_size()

        # Top Glass HUD Bar
        top_hdr = home._mount_glass_card(self, width=w - 56, height=72, cx=w // 2, cy=44, pad=4)
        th_bg = str(top_hdr.cget("bg"))
        tk.Label(top_hdr, image=self._images["logo_sm"], bg=th_bg).pack(side=tk.LEFT, padx=(4, 8))

        mini_title = ui_kit.make_gradient_text("ULTIMATE HANGMAN", font_size=15, glow_rgb=None)
        self.keep_image("game_mini_title", mini_title)
        tk.Label(top_hdr, image=mini_title, bg=th_bg).pack(side=tk.LEFT, padx=(0, 12))

        tag = "🎁 DAILY CHALLENGE" if game.is_daily else ("⚔️ 2-PLAYER DUEL" if game.is_multiplayer else f"⚡ {game.mode.upper()} MODE")
        cat_text = game.word_entry.category if game.category_revealed else "??? (Use Hint 3)"
        self._category_badge = tk.Label(
            top_hdr,
            text=f"{tag}   •   Category: {cat_text}",
            font=("Segoe UI", 10, "bold"),
            fg=t["accent"],
            bg=t["card_alt"],
            highlightthickness=1,
            highlightbackground=t["border"],
            padx=10,
            pady=4,
        )
        self._category_badge.pack(side=tk.LEFT)

        if not game.is_multiplayer:
            home._make_btn(self, top_hdr, "💾 Save & Pause", self._save_and_exit_game, variant="warning", width=128, height=34, font_size=9).pack(side=tk.RIGHT, padx=4)
        home._make_btn(self, top_hdr, "↩ Quit", self._confirm_quit_round, variant="danger", width=84, height=34, font_size=9).pack(side=tk.RIGHT, padx=4)
        home._make_btn(self, top_hdr, "🔊" if self.sound.enabled else "🔇", self._toggle_sound, variant="secondary", width=46, height=34, font_size=10).pack(side=tk.RIGHT, padx=4)

        # 3 Frosted-Glass Column Cards separated so background glows cleanly between them
        stage_cy = 412
        col_h = h - 114
        margin = 26
        gap = 12
        usable_w = w - margin * 2 - gap * 2
        left_w = int(usable_w * 0.275)
        center_w = int(usable_w * 0.475)
        right_w = usable_w - left_w - center_w

        left_cx = margin + left_w // 2
        center_cx = margin + left_w + gap + center_w // 2
        right_cx = margin + left_w + gap + center_w + gap + right_w // 2

        # ---------- LEFT COLUMN: Animated Hangman + Vector Hearts + Timer ----------
        left_col = home._mount_glass_card(self, width=left_w, height=col_h, cx=left_cx, cy=stage_cy, pad=8)
        l_bg = str(left_col.cget("bg"))
        tk.Label(left_col, text="GALLOWS ARENA", font=("Segoe UI", 10, "bold"), fg=t["muted"], bg=l_bg).pack(pady=(0, 6))
        self._hangman_canvas = HangmanCanvas(left_col, t, animations_enabled=self.animations_enabled)
        self._hangman_canvas.pack(pady=(0, 10))
        self._hangman_canvas.sync_instant(game.mistakes, game.status)

        lives_box = self._make_card(left_col, pad=8, bg_key="card_alt")
        lives_box.pack(fill=tk.X, pady=(0, 10))
        tk.Label(lives_box, text="REMAINING LIVES", font=("Segoe UI", 9, "bold"), fg=t["muted"], bg=t["card_alt"]).pack()
        self._hearts_bar = HeartsBar(lives_box, t, max_lives=game.max_lives)
        self._hearts_bar.pack(pady=(4, 2))
        self._lives_text_label = tk.Label(lives_box, text="", font=("Segoe UI", 10, "bold"), fg=t["text"], bg=t["card_alt"])
        self._lives_text_label.pack()

        timer_box = self._make_card(left_col, pad=8, bg_key="card_alt")
        timer_box.pack(fill=tk.X)
        tk.Label(timer_box, text="COUNTDOWN TIMER", font=("Segoe UI", 9, "bold"), fg=t["muted"], bg=t["card_alt"]).pack()
        self._timer_label = tk.Label(timer_box, text="", font=("Segoe UI", 17, "bold"), fg=t["warning"], bg=t["card_alt"])
        self._timer_label.pack(pady=(2, 6))
        self._timer_bar = tk.Canvas(timer_box, width=200, height=11, bg=t["bg"], highlightthickness=1, highlightbackground=t["border"])
        self._timer_bar.pack()

        # ---------- CENTER COLUMN: Word Blanks + Hints + Hover QWERTY Keyboard ----------
        center_col = home._mount_glass_card(
            self,
            width=center_w,
            height=col_h,
            cx=center_cx,
            cy=stage_cy,
            border_rgba=(56, 189, 248, 175),
            pad=8,
        )
        c_bg = str(center_col.cget("bg"))
        tk.Label(center_col, text="GUESS THE SECRET WORD", font=("Segoe UI", 10, "bold"), fg=t["muted"], bg=c_bg).pack(pady=(2, 8))
        self._word_frame = tk.Frame(center_col, bg=c_bg)
        self._word_frame.pack(pady=(8, 12))

        self._hint_box = tk.Label(
            center_col,
            text="",
            font=("Segoe UI", 10, "italic"),
            fg=t["accent"],
            bg=t["card_alt"],
            highlightthickness=1,
            highlightbackground=t["border"],
            wraplength=center_w - 48,
            padx=12,
            pady=9,
        )
        self._hint_box.pack(fill=tk.X, pady=(0, 10))

        self._feedback_label = tk.Label(
            center_col,
            text="Type on your keyboard or click letters below!",
            font=("Segoe UI", 10, "bold"),
            fg=t["muted"],
            bg=c_bg,
        )
        self._feedback_label.pack(pady=(2, 10))

        hint_row = tk.Frame(center_col, bg=c_bg)
        hint_row.pack(fill=tk.X, pady=(0, 12))
        for col in range(3):
            hint_row.columnconfigure(col, weight=1)

        self._hint1_btn = home._make_btn(self, hint_row, "💡 Clue (-20)", lambda: self._handle_hint(1), variant="secondary", width=130, height=34, font_size=9)
        self._hint1_btn.grid(row=0, column=0, padx=3)
        self._hint2_btn = home._make_btn(self, hint_row, "🔤 Letter (-20)", lambda: self._handle_hint(2), variant="secondary", width=130, height=34, font_size=9)
        self._hint2_btn.grid(row=0, column=1, padx=3)
        self._hint3_btn = home._make_btn(self, hint_row, "🏷 Category (-20)", lambda: self._handle_hint(3), variant="secondary", width=136, height=34, font_size=9)
        self._hint3_btn.grid(row=0, column=2, padx=3)

        # Hover-Reactive Rounded Keycap QWERTY Keyboard
        kbd_frame = tk.Frame(center_col, bg=c_bg)
        kbd_frame.pack(pady=(6, 0))
        self._key_buttons = {}
        for row_letters in ("QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM"):
            row_fr = tk.Frame(kbd_frame, bg=c_bg)
            row_fr.pack(pady=4)
            for ch in row_letters:
                btn = tk.Button(
                    row_fr,
                    text=ch,
                    width=3,
                    font=("Segoe UI", 10, "bold"),
                    bg=t["key_bg"],
                    fg=t["key_fg"],
                    activebackground=t["accent"],
                    activeforeground=t["accent_fg"],
                    highlightthickness=1,
                    highlightbackground=t["border"],
                    relief=tk.FLAT,
                    bd=0,
                    pady=8,
                    cursor="hand2",
                    command=lambda letter=ch: self._handle_guess(letter),
                )
                btn.bind("<Enter>", lambda _e, b=btn: b.configure(bg=t["key_hover"]) if str(b["state"]) == "normal" else None)
                btn.bind("<Leave>", lambda _e, b=btn: b.configure(bg=t["key_bg"]) if str(b["state"]) == "normal" else None)
                btn.pack(side=tk.LEFT, padx=2)
                self._key_buttons[ch] = btn

        # ---------- RIGHT COLUMN: Player Info + Guesses + Progress Stats ----------
        right_col = home._mount_glass_card(self, width=right_w, height=col_h, cx=right_cx, cy=stage_cy, pad=10)
        r_bg = str(right_col.cget("bg"))
        tk.Label(right_col, text="PLAYER & ROUND INFO", font=("Segoe UI", 10, "bold"), fg=t["accent"], bg=r_bg).pack(anchor="w", pady=(0, 8))

        for k_lbl, v_lbl, v_col in (
            ("Player:", game.player_name, t["text"]),
            ("Difficulty:", MODE_CONFIG[game.mode]["label"], t["accent2"]),
        ):
            r = tk.Frame(right_col, bg=r_bg)
            r.pack(fill=tk.X, pady=2)
            tk.Label(r, text=k_lbl, font=("Segoe UI", 10), fg=t["muted"], bg=r_bg).pack(side=tk.LEFT)
            tk.Label(r, text=v_lbl, font=("Segoe UI", 10, "bold"), fg=v_col, bg=r_bg).pack(side=tk.RIGHT)

        score_row = tk.Frame(right_col, bg=r_bg)
        score_row.pack(fill=tk.X, pady=(4, 8))
        tk.Label(score_row, text="Current Score:", font=("Segoe UI", 10), fg=t["muted"], bg=r_bg).pack(side=tk.LEFT)
        self._score_label = tk.Label(score_row, text="", font=("Segoe UI", 14, "bold"), fg=t["success"], bg=r_bg)
        self._score_label.pack(side=tk.RIGHT)

        guess_box = self._make_card(right_col, pad=10, bg_key="card_alt")
        guess_box.pack(fill=tk.X, pady=(0, 12))
        self._correct_label = tk.Label(
            guess_box, text="Correct Guesses:\nNone yet", font=("Segoe UI", 9, "bold"),
            fg=t["success"], bg=t["card_alt"], wraplength=right_w - 60, justify=tk.LEFT,
        )
        self._correct_label.pack(anchor="w", pady=(0, 6))
        self._wrong_label = tk.Label(
            guess_box, text="Incorrect Guesses:\nNone yet", font=("Segoe UI", 9, "bold"),
            fg=t["danger"], bg=t["card_alt"], wraplength=right_w - 60, justify=tk.LEFT,
        )
        self._wrong_label.pack(anchor="w")

        stats_box = self._make_card(right_col, pad=10, bg_key="card_alt")
        stats_box.pack(fill=tk.BOTH, expand=True)
        tk.Label(stats_box, text="PROGRESS STATISTICS", font=("Segoe UI", 10, "bold"), fg=t["accent2"], bg=t["card_alt"]).pack(anchor="w", pady=(0, 6))
        for s_lbl, s_val in (
            ("Games Played", str(stats["games_played"])),
            ("Win Rate", f"{stats['win_rate']}%"),
            ("Your Wins", str(stats["games_won"])),
            ("Best Round Score", str(stats["best_score"])),
            ("Total Score", str(stats["total_score"])),
            ("Current Streak", str(stats["current_streak"])),
        ):
            sr = tk.Frame(stats_box, bg=t["card_alt"])
            sr.pack(fill=tk.X, pady=3)
            tk.Label(sr, text=s_lbl, font=("Segoe UI", 9), fg=t["muted"], bg=t["card_alt"]).pack(side=tk.LEFT)
            tk.Label(sr, text=s_val, font=("Segoe UI", 10, "bold"), fg=t["text"], bg=t["card_alt"]).pack(side=tk.RIGHT)

        self._sync_game_widgets()
        self._schedule_timer_tick()

    def _sync_game_widgets(self) -> None:
        game = self.current_game
        if game is None:
            return
        t = self.theme

        if self._hearts_bar:
            self._hearts_bar.set_lives(game.lives)
        if self._lives_text_label:
            self._lives_text_label.configure(text=f"{game.lives} / {game.max_lives} Remaining")
        if self._score_label:
            self._score_label.configure(text=f"⭐ {game.score}")
        if self._category_badge:
            tag = "🎁 DAILY CHALLENGE" if game.is_daily else ("⚔️ 2-PLAYER DUEL" if game.is_multiplayer else f"⚡ {game.mode.upper()} MODE")
            cat_text = game.word_entry.category if game.category_revealed else "??? (Use Hint 3)"
            self._category_badge.configure(text=f"{tag}   •   Category: {cat_text}")

        if self._word_frame:
            for w in self._word_frame.winfo_children():
                w.destroy()
            revealed = game.all_revealed_letters
            word_len = len(game.word)
            tile_font = 18 if word_len <= 9 else (14 if word_len <= 12 else 12)
            tile_w = 2 if word_len <= 10 else 1
            for ch in game.word:
                shown = ch in revealed or game.is_finished
                missed = game.is_finished and ch not in revealed
                tile_bg = t["danger"] if missed else (t["card_alt"] if shown else t["bg"])
                tile_fg = "#FFFFFF" if missed else (t["success"] if game.won else (t["accent"] if shown else t["muted"]))
                lbl = tk.Label(
                    self._word_frame,
                    text=ch if shown else "_",
                    width=tile_w,
                    font=("Consolas", tile_font, "bold"),
                    fg=tile_fg,
                    bg=tile_bg,
                    highlightthickness=2,
                    highlightbackground=t["success"] if game.won else (t["accent"] if shown else t["border"]),
                    padx=4 if word_len <= 10 else 2,
                    pady=6,
                )
                lbl.pack(side=tk.LEFT, padx=3 if word_len <= 10 else 1)

        if self._correct_label:
            corr = ", ".join(game.correct_letters) if game.correct_letters else "None yet"
            self._correct_label.configure(text=f"Correct Guesses:\n{corr}")
        if self._wrong_label:
            wrong = ", ".join(game.wrong_letters) if game.wrong_letters else "None yet"
            self._wrong_label.configure(text=f"Incorrect Guesses:\n{wrong}")

        if self._hint_box:
            hints_text: list[str] = []
            if game.description_revealed:
                hints_text.append(f"💡 Clue: {game.word_entry.description}")
            if game.category_revealed and (game.selected_category == "Random" or game.mode == "Challenge" or game.is_daily or game.is_multiplayer):
                hints_text.append(f"🏷 Category: {game.word_entry.category}")
            if not hints_text:
                self._hint_box.configure(text="Need a hand? Use Hint 1 (Clue), Hint 2 (Letter), or Hint 3 (Category) for -20 pts.", fg=t["muted"])
            else:
                self._hint_box.configure(text="   |   ".join(hints_text), fg=t["accent"])

        if self._hint1_btn:
            if game.description_revealed:
                self._hint1_btn.configure(state=tk.DISABLED, text="💡 Clue Shown")
            else:
                self._hint1_btn.configure(state=tk.NORMAL)
        if self._hint2_btn:
            if not game.hidden_letters_remaining() or game.is_finished:
                self._hint2_btn.configure(state=tk.DISABLED)
            else:
                self._hint2_btn.configure(state=tk.NORMAL)
        if self._hint3_btn:
            if game.category_revealed:
                self._hint3_btn.configure(state=tk.DISABLED, text=f"🏷 {game.word_entry.category}")
            else:
                self._hint3_btn.configure(state=tk.NORMAL)

        for ch, btn in self._key_buttons.items():
            if ch in game.all_revealed_letters:
                btn.configure(state=tk.DISABLED, bg=t["success"], fg="#FFFFFF", disabledforeground="#FFFFFF", highlightbackground=t["success"])
            elif ch in game.wrong_letters:
                btn.configure(state=tk.DISABLED, bg=t["danger"], fg="#FFFFFF", disabledforeground="#FFFFFF", highlightbackground=t["danger"])
            elif game.is_finished:
                btn.configure(state=tk.DISABLED)
            else:
                btn.configure(state=tk.NORMAL, bg=t["key_bg"], fg=t["key_fg"], highlightbackground=t["border"])

        self._update_timer_display()

    def _update_timer_display(self) -> None:
        game = self.current_game
        if game is None or self._timer_label is None or self._timer_bar is None:
            return
        t = self.theme
        rem = game.remaining_time
        secs = math.ceil(rem)
        frac = rem / max(1, game.time_limit)
        color = t["success"] if frac > 0.45 else (t["warning"] if frac > 0.2 else t["danger"])
        self._timer_label.configure(text=f"⏱ {secs}s", fg=color)
        self._timer_bar.delete("all")
        self._timer_bar.create_rectangle(0, 0, int(200 * frac), 11, fill=color, outline="")

    def _schedule_timer_tick(self) -> None:
        self._cancel_timer()
        if self.current_screen != "game" or self.current_game is None:
            return
        game = self.current_game
        game.tick()
        self._update_timer_display()
        if game.status == "lost_time":
            self._finish_round(game)
            return
        if not game.is_finished:
            self._timer_after_id = self.root.after(200, self._schedule_timer_tick)

    def _on_key_press(self, event: tk.Event[Any]) -> None:
        if self.current_screen != "game" or self.current_game is None or self.current_game.is_finished:
            return
        ch = (event.char or "").upper()
        if len(ch) == 1 and ch.isalpha() and ch.isascii():
            self._handle_guess(ch)

    def _handle_guess(self, letter: str) -> None:
        game = self.current_game
        if game is None or game.is_finished:
            return
        result = game.guess_letter(letter)
        if result.status == "lost_time":
            self._finish_round(game)
            return
        if not result.accepted:
            if self._feedback_label:
                self._feedback_label.configure(text=result.message, fg=self.theme["warning"])
            return

        if result.correct:
            self.sound.play("win" if game.won else "correct")
            if self._feedback_label:
                self._feedback_label.configure(text=result.message, fg=self.theme["success"])
        else:
            self.sound.play("lose" if game.status == "lost_lives" else "wrong")
            if self._feedback_label:
                self._feedback_label.configure(text=result.message, fg=self.theme["danger"])

        if self._hangman_canvas:
            self._hangman_canvas.update_mistakes(game.mistakes, game.status)
            if game.won:
                self._hangman_canvas.celebrate()

        self._sync_game_widgets()
        if game.is_finished:
            self._cancel_timer()
            self._finish_after_id = self.root.after(550, lambda g=game: self._finish_round(g))

    def _handle_hint(self, hint_type: int) -> None:
        game = self.current_game
        if game is None or game.is_finished:
            return
        result = game.use_hint(hint_type)
        if result.status == "lost_time":
            self._finish_round(game)
            return
        if result.success:
            self.sound.play("win" if game.won else "hint")
            if self._feedback_label:
                self._feedback_label.configure(text=result.message, fg=self.theme["accent"])
        else:
            if self._feedback_label:
                self._feedback_label.configure(text=result.message, fg=self.theme["warning"])
        self._sync_game_widgets()
        if game.is_finished:
            self._cancel_timer()
            self._finish_after_id = self.root.after(450, lambda g=game: self._finish_round(g))

    def _save_and_exit_game(self) -> None:
        if self.current_game and not self.current_game.is_finished:
            self.current_game.pause()
            self.leaderboard.save_game_state(self.current_game.to_dict())
            self.current_game = None
            messagebox.showinfo("Game Saved", "Your progress and remaining timer have been saved!")
            self.show_main_menu()

    def _confirm_quit_round(self) -> None:
        if self.current_game and not self.current_game.is_finished:
            self.current_game.pause()
            if not messagebox.askyesno("Quit Round", "Abandon the current round and return to Home Screen?"):
                self.current_game.resume()
                return
        self.current_game = None
        self.show_main_menu()

    # =========================================================================
    # SCI-FI VICTORY / GAME OVER RESULT SCREEN
    # =========================================================================
    def _finish_round(self, expected_game: HangmanGame | None = None) -> None:
        self._cancel_timer()
        game = self.current_game
        if game is None or (expected_game is not None and game is not expected_game):
            return
        if self.current_screen != "game":
            return

        if game.status == "lost_time":
            self.sound.play("lose")

        if game.is_multiplayer and self.multiplayer_state is not None:
            self._handle_multiplayer_round_end(game)
            return

        summary = self.leaderboard.record_game_result(
            player_name=game.player_name,
            round_score=game.final_score,
            won=game.won,
            mistakes=game.mistakes,
            hints_used=game.hints_used,
            correct_count=len(game.correct_letters),
            elapsed_seconds=game.elapsed_seconds,
            category=game.word_entry.category,
            mode=game.mode,
            is_daily=game.is_daily,
        )
        if summary["newly_unlocked"]:
            self.sound.play("achievement")

        self._show_game_over_screen(game, summary)

    def _show_game_over_screen(self, game: HangmanGame, summary: dict[str, Any]) -> None:
        self.current_screen = "gameover"
        self._clear_content()
        t = self.theme
        w, h = self.canvas_size()

        border_rgba = (56, 189, 248, 210) if game.won else (244, 63, 94, 210)
        card = home._mount_glass_card(self, width=820, height=616, cx=w // 2, cy=h // 2, border_rgba=border_rgba, pad=16)
        bg = str(card.cget("bg"))

        earned_stars = 0
        if game.won:
            earned_stars = 3 if game.mistakes == 0 else (2 if game.mistakes <= 2 else 1)
        stars_img = ui_kit.make_star_rating(earned_stars)
        self.keep_image("res_stars", stars_img)
        tk.Label(card, image=stars_img, bg=bg).pack(pady=(0, 2))

        badge_key = "win" if game.won else "gameover"
        tk.Label(card, image=self._images[badge_key], bg=bg).pack(pady=(0, 4))

        banner_title = "VICTORY" if game.won else ("TIME'S UP" if game.status == "lost_time" else "GAME OVER")
        banner_img = ui_kit.make_result_banner(banner_title, is_win=game.won)
        self.keep_image("res_banner", banner_img)
        tk.Label(card, image=banner_img, bg=bg).pack()

        tk.Label(
            card,
            text=f"Correct Word: {game.word}   •   Category: {game.word_entry.category}   •   Mode: {game.mode}",
            font=("Segoe UI", 12, "bold"),
            fg=t["text"],
            bg=bg,
        ).pack(pady=(4, 12))

        stats_panel = self._make_card(card, pad=14, bg_key="card_alt")
        stats_panel.pack(fill=tk.X, pady=(0, 12))
        stats_panel.columnconfigure(0, weight=1)
        stats_panel.columnconfigure(1, weight=1)

        bd = game.scoring.breakdown
        mins = int(game.elapsed_seconds) // 60
        secs = int(round(game.elapsed_seconds)) % 60
        time_str = f"{mins}'{secs:02d}\"" if mins > 0 else f"{game.elapsed_seconds:.1f}s"

        left_stats = tk.Frame(stats_panel, bg=t["card_alt"])
        left_stats.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        for k, v, col in (
            ("★ Final Score:", f"{summary['round_score']} pts", t["warning"]),
            ("⏱ Time Taken:", time_str, t["accent"]),
            ("✔ Correct Letters:", f"+{bd.correct_letter_points} pts", t["success"]),
            ("🏆 Completion + Perfect:", f"+{bd.completion_bonus + bd.perfect_bonus} pts", t["success"]),
        ):
            r = tk.Frame(left_stats, bg=t["card_alt"])
            r.pack(fill=tk.X, pady=2)
            tk.Label(r, text=k, font=("Segoe UI", 10, "bold"), fg=t["muted"], bg=t["card_alt"]).pack(side=tk.LEFT)
            tk.Label(r, text=v, font=("Segoe UI", 10, "bold"), fg=col, bg=t["card_alt"]).pack(side=tk.RIGHT)

        right_stats = tk.Frame(stats_panel, bg=t["card_alt"])
        right_stats.grid(row=0, column=1, sticky="nsew", padx=(14, 0))
        for k, v, col in (
            ("Best Round Score:", f"{summary['best_score']} pts", t["accent"]),
            ("Profile Total Score:", f"{summary['total_score']} pts", t["text"]),
            ("Hint Penalties:", f"{bd.hint_penalty} pts", t["warning"]),
            ("Mistake Penalties:", f"{bd.mistake_penalty} pts", t["danger"]),
        ):
            r = tk.Frame(right_stats, bg=t["card_alt"])
            r.pack(fill=tk.X, pady=2)
            tk.Label(r, text=k, font=("Segoe UI", 10, "bold"), fg=t["muted"], bg=t["card_alt"]).pack(side=tk.LEFT)
            tk.Label(r, text=v, font=("Segoe UI", 10, "bold"), fg=col, bg=t["card_alt"]).pack(side=tk.RIGHT)

        unlocked = summary.get("newly_unlocked", [])
        if unlocked:
            ach_names = ", ".join(f"{a.icon} {a.name}" for a in unlocked)
            tk.Label(
                card,
                text=f"🎉 Achievement Unlocked: {ach_names}",
                font=("Segoe UI", 10, "bold"),
                fg=t["warning"],
                bg=t["card_alt"],
                highlightthickness=1,
                highlightbackground=t["warning"],
                padx=12,
                pady=6,
            ).pack(fill=tk.X, pady=(0, 10))

        actions = tk.Frame(card, bg=bg)
        actions.pack(pady=(4, 0))
        home._make_btn(self, actions, "🔁 PLAY AGAIN", self.start_single_player_game, variant="cyan", width=165, height=42, font_size=11).pack(side=tk.LEFT, padx=6)
        home._make_btn(self, actions, "🏠 MAIN MENU", self.show_main_menu, variant="primary", width=165, height=42, font_size=11).pack(side=tk.LEFT, padx=6)
        home._make_btn(self, actions, "🗂 Category", self.show_category_select, variant="secondary", width=130, height=42, font_size=10).pack(side=tk.LEFT, padx=6)
        home._make_btn(self, actions, "🏆 Leaderboard", self.show_leaderboard, variant="secondary", width=140, height=42, font_size=10).pack(side=tk.LEFT, padx=6)

    # =========================================================================
    # 2-PLAYER MULTIPLAYER MODE
    # =========================================================================
    def show_multiplayer_setup(self) -> None:
        self.current_screen = "multiplayer_setup"
        self._clear_content()
        t = self.theme
        w, h = self.canvas_size()

        card = home._mount_glass_card(self, width=780, height=520, cx=w // 2, cy=h // 2, pad=24)
        bg = str(card.cget("bg"))

        top = tk.Frame(card, bg=bg)
        top.pack(fill=tk.X, pady=(0, 14))
        tk.Label(top, text="⚔️ 2-PLAYER MULTIPLAYER ARENA", font=("Segoe UI", 18, "bold"), fg=t["accent2"], bg=bg).pack(side=tk.LEFT)
        home._make_btn(self, top, "← Back to Home", self.show_main_menu, variant="secondary", width=145, height=34, font_size=10).pack(side=tk.RIGHT)

        p1_var = tk.StringVar(value=self.player_name or "Player 1")
        p2_var = tk.StringVar(value="Player 2")
        style_var = tk.StringVar(value="secret")
        mode_var = tk.StringVar(value="Medium")

        form = tk.Frame(card, bg=bg)
        form.pack(fill=tk.X, pady=8)
        form.columnconfigure(0, weight=1)
        form.columnconfigure(1, weight=1)

        tk.Label(form, text="Player 1 Name", font=("Segoe UI", 10, "bold"), fg=t["text"], bg=bg).grid(row=0, column=0, sticky="w", padx=6)
        tk.Entry(form, textvariable=p1_var, font=("Segoe UI", 11), bg=t["card_alt"], fg=t["text"], relief=tk.FLAT, highlightthickness=1, highlightbackground=t["border"]).grid(row=1, column=0, sticky="ew", padx=6, pady=(4, 12), ipady=7)

        tk.Label(form, text="Player 2 Name", font=("Segoe UI", 10, "bold"), fg=t["text"], bg=bg).grid(row=0, column=1, sticky="w", padx=6)
        tk.Entry(form, textvariable=p2_var, font=("Segoe UI", 11), bg=t["card_alt"], fg=t["text"], relief=tk.FLAT, highlightthickness=1, highlightbackground=t["border"]).grid(row=1, column=1, sticky="ew", padx=6, pady=(4, 12), ipady=7)

        tk.Label(card, text="Match Format:", font=("Segoe UI", 10, "bold"), fg=t["text"], bg=bg).pack(anchor="w", padx=6)
        radio_row = tk.Frame(card, bg=bg)
        radio_row.pack(anchor="w", padx=6, pady=(4, 12))
        tk.Radiobutton(
            radio_row, text="Secret Word Duel (Each player sets a hidden word for the opponent)",
            variable=style_var, value="secret", bg=bg, fg=t["text"], selectcolor=t["card_alt"], activebackground=bg, font=("Segoe UI", 10),
        ).pack(anchor="w")
        tk.Radiobutton(
            radio_row, text="Random Word Duel (2 rounds each with random bank words)",
            variable=style_var, value="random", bg=bg, fg=t["text"], selectcolor=t["card_alt"], activebackground=bg, font=("Segoe UI", 10),
        ).pack(anchor="w")

        tk.Label(card, text="Timer Difficulty:", font=("Segoe UI", 10, "bold"), fg=t["text"], bg=bg).pack(anchor="w", padx=6)
        diff_row = tk.Frame(card, bg=bg)
        diff_row.pack(anchor="w", padx=6, pady=(4, 18))
        for m in ("Easy", "Medium", "Hard"):
            tk.Radiobutton(
                diff_row, text=MODE_CONFIG[m]["label"], variable=mode_var, value=m,
                bg=bg, fg=t["text"], selectcolor=t["card_alt"], activebackground=bg, font=("Segoe UI", 10),
            ).pack(side=tk.LEFT, padx=(0, 14))

        def _launch_2p() -> None:
            p1 = " ".join(p1_var.get().strip().split()) or "Player 1"
            p2 = " ".join(p2_var.get().strip().split()) or "Player 2"
            if p1.lower() == p2.lower():
                messagebox.showwarning("Unique Names", "Please enter two different names for Player 1 and Player 2.")
                return
            self.multiplayer_state = {
                "players": [p1, p2],
                "scores": {p1: 0, p2: 0},
                "wins": {p1: 0, p2: 0},
                "style": style_var.get(),
                "mode": mode_var.get(),
                "turn_index": 0,
                "total_turns": 2 if style_var.get() == "secret" else 4,
            }
            self._prepare_next_multiplayer_turn()

        home._make_btn(self, card, "START 2-PLAYER MATCH  →", _launch_2p, variant="primary", width=280, height=44, font_size=12).pack(pady=(4, 0))

    def _prepare_next_multiplayer_turn(self) -> None:
        state = self.multiplayer_state
        assert state is not None
        idx = state["turn_index"]
        if idx >= state["total_turns"]:
            self._show_multiplayer_final_results()
            return

        guesser = state["players"][idx % 2]
        setter = state["players"][(idx + 1) % 2]
        self.current_screen = "multiplayer_handoff"
        self._clear_content()
        t = self.theme
        w, h = self.canvas_size()

        card = home._mount_glass_card(self, width=680, height=420, cx=w // 2, cy=h // 2, pad=26)
        bg = str(card.cget("bg"))
        tk.Label(card, text=f"ROUND {idx + 1} OF {state['total_turns']}", font=("Segoe UI", 12, "bold"), fg=t["muted"], bg=bg).pack()

        if state["style"] == "secret":
            tk.Label(card, text=f"{setter}, enter a secret word for {guesser}!", font=("Segoe UI", 16, "bold"), fg=t["accent2"], bg=bg).pack(pady=(6, 14))
            word_var = tk.StringVar()
            clue_var = tk.StringVar()
            tk.Label(card, text="Secret Word (3-16 letters, hidden):", font=("Segoe UI", 10, "bold"), fg=t["text"], bg=bg).pack(anchor="w")
            tk.Entry(card, textvariable=word_var, show="*", font=("Segoe UI", 12), bg=t["card_alt"], fg=t["text"], relief=tk.FLAT).pack(fill=tk.X, ipady=7, pady=(4, 10))
            tk.Label(card, text="Optional Clue (for Hint 1):", font=("Segoe UI", 10, "bold"), fg=t["text"], bg=bg).pack(anchor="w")
            tk.Entry(card, textvariable=clue_var, font=("Segoe UI", 11), bg=t["card_alt"], fg=t["text"], relief=tk.FLAT).pack(fill=tk.X, ipady=7, pady=(4, 18))

            def _start_secret_turn() -> None:
                try:
                    clean_word = validate_custom_word(word_var.get())
                except ValueError as exc:
                    messagebox.showwarning("Invalid Secret Word", str(exc))
                    return
                clue = clue_var.get().strip() or f"Custom secret word chosen by {setter}."
                entry = WordEntry(clean_word, "Custom Duel", state["mode"], clue)
                self.current_game = HangmanGame(
                    player_name=guesser, mode=state["mode"], category="Custom Duel", word_entry=entry, is_multiplayer=True,
                )
                self._render_game_screen()

            home._make_btn(self, card, f"HAND TO {guesser.upper()} & START  →", _start_secret_turn, variant="cyan", width=310, height=44, font_size=11).pack()
        else:
            tk.Label(card, text=f"Up Next: {guesser.upper()}", font=("Segoe UI", 20, "bold"), fg=t["accent"], bg=bg).pack(pady=(16, 12))
            tk.Label(card, text=f"Mode: {MODE_CONFIG[state['mode']]['label']}\nClick below when {guesser} is ready!", font=("Segoe UI", 11), fg=t["text"], bg=bg).pack(pady=(0, 24))

            def _start_random_turn() -> None:
                entry = select_word("Random", state["mode"])
                self.current_game = HangmanGame(
                    player_name=guesser, mode=state["mode"], category="Random", word_entry=entry, is_multiplayer=True,
                )
                self._render_game_screen()

            home._make_btn(self, card, f"START {guesser.upper()}'S TURN  →", _start_random_turn, variant="cyan", width=280, height=44, font_size=12).pack()

    def _handle_multiplayer_round_end(self, game: HangmanGame) -> None:
        state = self.multiplayer_state
        assert state is not None
        guesser = game.player_name
        state["scores"][guesser] += game.final_score
        if game.won:
            state["wins"][guesser] += 1
        state["turn_index"] += 1

        self.current_screen = "multiplayer_turn_summary"
        self._clear_content()
        t = self.theme
        w, h = self.canvas_size()

        card = home._mount_glass_card(self, width=680, height=440, cx=w // 2, cy=h // 2, pad=24)
        bg = str(card.cget("bg"))
        badge_key = "win" if game.won else "gameover"
        tk.Label(card, image=self._images[badge_key], bg=bg).pack(pady=(0, 8))
        res_txt = f"{guesser} SOLVED IT!" if game.won else f"{guesser} MISSED!"
        tk.Label(card, text=res_txt, font=("Segoe UI", 20, "bold"), fg=t["success"] if game.won else t["danger"], bg=bg).pack()
        tk.Label(card, text=f"Word: {game.word}   •   Round Score: {game.final_score} pts", font=("Segoe UI", 12, "bold"), fg=t["text"], bg=bg).pack(pady=(6, 14))

        p1, p2 = state["players"]
        board = self._make_card(card, pad=12, bg_key="card_alt")
        board.pack(fill=tk.X, pady=(0, 16))
        tk.Label(
            board,
            text=f"Match Scoreboard:   {p1}: {state['scores'][p1]} pts ({state['wins'][p1]}W)   |   {p2}: {state['scores'][p2]} pts ({state['wins'][p2]}W)",
            font=("Segoe UI", 11, "bold"), fg=t["accent"], bg=t["card_alt"],
        ).pack()

        btn_lbl = "NEXT TURN  →" if state["turn_index"] < state["total_turns"] else "VIEW FINAL WINNER  →"
        home._make_btn(self, card, btn_lbl, self._prepare_next_multiplayer_turn, variant="primary", width=260, height=42, font_size=11).pack()

    def _show_multiplayer_final_results(self) -> None:
        state = self.multiplayer_state
        assert state is not None
        self.current_screen = "multiplayer_final"
        self._clear_content()
        t = self.theme
        w, h = self.canvas_size()

        p1, p2 = state["players"]
        s1, s2 = state["scores"][p1], state["scores"][p2]
        if s1 > s2:
            winner_txt = f"🏆 {p1.upper()} WINS THE MATCH!"
        elif s2 > s1:
            winner_txt = f"🏆 {p2.upper()} WINS THE MATCH!"
        else:
            winner_txt = "🤝 IT'S A TIE MATCH!"

        card = home._mount_glass_card(self, width=680, height=450, cx=w // 2, cy=h // 2, pad=26)
        bg = str(card.cget("bg"))
        tk.Label(card, image=self._images["win"], bg=bg).pack(pady=(0, 10))
        tk.Label(card, text=winner_txt, font=("Segoe UI", 22, "bold"), fg=t["warning"], bg=bg).pack(pady=(0, 14))

        for pname in (p1, p2):
            row = self._make_card(card, pad=12, bg_key="card_alt")
            row.pack(fill=tk.X, pady=4)
            tk.Label(row, text=pname, font=("Segoe UI", 13, "bold"), fg=t["text"], bg=t["card_alt"]).pack(side=tk.LEFT)
            tk.Label(row, text=f"{state['scores'][pname]} pts  ({state['wins'][pname]} wins)", font=("Segoe UI", 13, "bold"), fg=t["success"], bg=t["card_alt"]).pack(side=tk.RIGHT)

        btns = tk.Frame(card, bg=bg)
        btns.pack(pady=(18, 0))
        home._make_btn(self, btns, "Rematch", self.show_multiplayer_setup, variant="purple", width=150, height=40, font_size=11).pack(side=tk.LEFT, padx=8)
        home._make_btn(self, btns, "Main Menu", self.show_main_menu, variant="cyan", width=150, height=40, font_size=11).pack(side=tk.LEFT, padx=8)


def launch_gui() -> None:
    """Create the Tk root window, center it on screen, and run the desktop GUI."""
    root = tk.Tk()
    UltimateHangmanApp(root)
    root.update_idletasks()
    w, h = 1160, 740
    x = max(0, (root.winfo_screenwidth() - w) // 2)
    y = max(0, (root.winfo_screenheight() - h) // 2)
    root.geometry(f"{w}x{h}+{x}+{y}")
    root.lift()
    root.attributes("-topmost", True)
    root.after(200, lambda: root.attributes("-topmost", False))
    root.focus_force()
    root.mainloop()
