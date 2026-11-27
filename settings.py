"""Persistent desktop application settings management."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path
import sys
from typing import Any

from words import CATEGORIES, GAME_MODES

BASE_DIR = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
DEFAULT_SETTINGS_PATH = BASE_DIR / "data" / "settings.json"


@dataclass
class GameSettings:
    """User preferences for theme, audio, animations, and default game setup."""

    theme: str = "dark"
    sound_enabled: bool = True
    animations_enabled: bool = True
    default_mode: str = "Easy"
    default_category: str = "Random"


class SettingsManager:
    """Loads, validates, and persists GameSettings to JSON."""

    def __init__(self, filepath: Path | str | None = None) -> None:
        self.filepath = Path(filepath) if filepath else DEFAULT_SETTINGS_PATH
        self.settings = GameSettings()
        self.load()

    def load(self) -> GameSettings:
        """Load settings from JSON, falling back to safe defaults."""
        self.filepath.parent.mkdir(parents=True, exist_ok=True)
        if not self.filepath.exists():
            self.save()
            return self.settings
        try:
            raw: dict[str, Any] = json.loads(self.filepath.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            self.settings = GameSettings()
            return self.settings

        theme = str(raw.get("theme", "dark")).lower()
        if theme not in ("dark", "light"):
            theme = "dark"
        mode = str(raw.get("default_mode", "Easy"))
        if mode not in GAME_MODES:
            mode = "Easy"
        cat = str(raw.get("default_category", "Random"))
        if cat != "Random" and cat not in CATEGORIES:
            cat = "Random"

        self.settings = GameSettings(
            theme=theme,
            sound_enabled=bool(raw.get("sound_enabled", True)),
            animations_enabled=bool(raw.get("animations_enabled", True)),
            default_mode=mode,
            default_category=cat,
        )
        return self.settings

    def save(self) -> None:
        """Persist current settings atomically to disk."""
        self.filepath.parent.mkdir(parents=True, exist_ok=True)
        temp_path = self.filepath.with_suffix(".tmp")
        temp_path.write_text(json.dumps(asdict(self.settings), indent=2), encoding="utf-8")
        temp_path.replace(self.filepath)

    def reset_defaults(self) -> GameSettings:
        """Restore default settings and save."""
        self.settings = GameSettings()
        self.save()
        return self.settings
