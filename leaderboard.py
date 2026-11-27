"""Persistent player profiles (players.json), leaderboard rankings (leaderboard.json), and save-state management."""

from __future__ import annotations

from datetime import date, datetime
import json
from pathlib import Path
import sys
from typing import Any

from achievements import Achievement, evaluate_achievements

BASE_DIR = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DEFAULT_LEADERBOARD_PATH = DATA_DIR / "leaderboard.json"
DEFAULT_PLAYERS_PATH = DATA_DIR / "players.json"
DEFAULT_SAVED_GAME_PATH = DATA_DIR / "saved_game.json"


def _empty_player_record(name: str) -> dict[str, Any]:
    """Create a fresh player statistics and progression dictionary."""
    return {
        "name": name,
        "total_score": 0,
        "best_score": 0,
        "games_played": 0,
        "games_won": 0,
        "current_streak": 0,
        "best_streak": 0,
        "fastest_win": None,
        "perfect_wins": 0,
        "total_hints_used": 0,
        "total_correct_guesses": 0,
        "total_wrong_guesses": 0,
        "achievements": [],
        "daily_completed_dates": [],
        "category_wins": {},
        "mode_wins": {},
        "last_played": None,
    }


def _normalize_name(name: str) -> str:
    """Normalize player name for consistent profile lookup."""
    cleaned = " ".join(name.strip().split())
    return cleaned or "Player"


class LeaderboardManager:
    """Manages reading, updating, and querying player scores, profiles, and rankings."""

    def __init__(
        self,
        filepath: Path | str | None = None,
        saved_game_path: Path | str | None = None,
        players_path: Path | str | None = None,
    ) -> None:
        self.filepath = Path(filepath) if filepath else DEFAULT_LEADERBOARD_PATH
        if players_path is not None:
            self.players_path = Path(players_path)
        elif filepath is not None:
            self.players_path = self.filepath.parent / "players.json"
        else:
            self.players_path = DEFAULT_PLAYERS_PATH
        self.saved_game_path = Path(saved_game_path) if saved_game_path else DEFAULT_SAVED_GAME_PATH
        self._data: dict[str, Any] = {"players": {}}
        self.load()

    def load(self) -> None:
        """Load player profile and leaderboard JSON cleanly, recovering safely from missing/corrupt files."""
        self.filepath.parent.mkdir(parents=True, exist_ok=True)
        self.players_path.parent.mkdir(parents=True, exist_ok=True)

        # Verify leaderboard.json is valid JSON if it exists.
        legacy_players: dict[str, Any] | None = None
        if self.filepath.exists():
            try:
                lb_raw = json.loads(self.filepath.read_text(encoding="utf-8"))
                if isinstance(lb_raw, dict) and isinstance(lb_raw.get("players"), dict):
                    legacy_players = lb_raw["players"]
            except (OSError, json.JSONDecodeError):
                self._data = {"players": {}}
                self.save()
                return

        if self.players_path.exists():
            try:
                raw = json.loads(self.players_path.read_text(encoding="utf-8"))
                if isinstance(raw, dict) and isinstance(raw.get("players"), dict):
                    self._data = raw
                else:
                    self._data = {"players": {}}
            except (OSError, json.JSONDecodeError):
                self._data = {"players": {}}
        elif legacy_players is not None:
            self._data = {"players": legacy_players}
        else:
            self._data = {"players": {}}

        if not self.filepath.exists() or not self.players_path.exists():
            self.save()

    def _build_ranked_snapshot(self) -> dict[str, Any]:
        """Build the ranked leaderboard JSON payload from current player profiles."""
        ranked = self.get_top_players(limit=None)
        entries = [
            {
                "rank": row["rank"],
                "name": row["name"],
                "total_score": row["total_score"],
                "best_score": row["best_score"],
                "games_played": row["games_played"],
                "games_won": row["games_won"],
                "win_rate": row["win_rate"],
            }
            for row in ranked
        ]
        return {
            "leaderboard": entries,
            "updated_at": datetime.now().isoformat(timespec="seconds"),
        }

    def save(self) -> None:
        """Persist players.json and ranked leaderboard.json atomically to disk."""
        self.players_path.parent.mkdir(parents=True, exist_ok=True)
        players_tmp = self.players_path.with_suffix(".tmp")
        players_tmp.write_text(json.dumps(self._data, indent=2), encoding="utf-8")
        players_tmp.replace(self.players_path)

        self.filepath.parent.mkdir(parents=True, exist_ok=True)
        lb_tmp = self.filepath.with_suffix(".tmp")
        lb_tmp.write_text(json.dumps(self._build_ranked_snapshot(), indent=2), encoding="utf-8")
        lb_tmp.replace(self.filepath)

    def _find_player_key(self, name: str) -> str | None:
        """Find existing player key case-insensitively."""
        target = _normalize_name(name).lower()
        for key in self._data["players"]:
            if key.lower() == target:
                return key
        return None

    def get_or_create_player(self, name: str) -> dict[str, Any]:
        """Return an existing player profile or register a new one."""
        display_name = _normalize_name(name)
        existing_key = self._find_player_key(display_name)
        if existing_key is not None:
            record = self._data["players"][existing_key]
            template = _empty_player_record(record.get("name", existing_key))
            for field, default_val in template.items():
                record.setdefault(field, default_val)
            return record

        record = _empty_player_record(display_name)
        self._data["players"][display_name] = record
        self.save()
        return record

    def get_player_stats(self, name: str) -> dict[str, Any]:
        """Return a copy of the player's stats including derived metrics."""
        record = self.get_or_create_player(name)
        stats = dict(record)
        played = int(stats.get("games_played", 0))
        won = int(stats.get("games_won", 0))
        correct = int(stats.get("total_correct_guesses", 0))
        wrong = int(stats.get("total_wrong_guesses", 0))
        total_guesses = correct + wrong
        stats["win_rate"] = round((won / played) * 100, 1) if played > 0 else 0.0
        stats["accuracy"] = round((correct / total_guesses) * 100, 1) if total_guesses > 0 else 0.0
        return stats

    def list_player_names(self) -> list[str]:
        """Return all registered player display names sorted by score then name."""
        players = list(self._data["players"].values())
        players.sort(key=lambda item: (-int(item.get("total_score", 0)), item.get("name", "").lower()))
        return [item["name"] for item in players]

    def has_completed_daily(self, name: str, target_date: date | None = None) -> bool:
        """Return True if the player has already solved the daily word for target_date."""
        day_str = (target_date or date.today()).isoformat()
        record = self.get_or_create_player(name)
        return day_str in record.get("daily_completed_dates", [])

    def record_game_result(
        self,
        player_name: str,
        round_score: int,
        won: bool,
        mistakes: int,
        hints_used: int,
        correct_count: int,
        elapsed_seconds: float,
        category: str,
        mode: str,
        is_daily: bool = False,
        target_date: date | None = None,
    ) -> dict[str, Any]:
        """Update player stats, check achievements, persist leaderboard & players, and return summary."""
        record = self.get_or_create_player(player_name)
        safe_score = max(0, int(round_score))

        record["games_played"] = int(record.get("games_played", 0)) + 1
        record["total_score"] = int(record.get("total_score", 0)) + safe_score
        record["best_score"] = max(int(record.get("best_score", 0)), safe_score)
        record["total_hints_used"] = int(record.get("total_hints_used", 0)) + int(hints_used)
        record["total_correct_guesses"] = int(record.get("total_correct_guesses", 0)) + int(correct_count)
        record["total_wrong_guesses"] = int(record.get("total_wrong_guesses", 0)) + int(mistakes)
        record["last_played"] = datetime.now().isoformat(timespec="seconds")

        if won:
            record["games_won"] = int(record.get("games_won", 0)) + 1
            record["current_streak"] = int(record.get("current_streak", 0)) + 1
            record["best_streak"] = max(int(record.get("best_streak", 0)), record["current_streak"])
            if mistakes == 0:
                record["perfect_wins"] = int(record.get("perfect_wins", 0)) + 1

            prev_fastest = record.get("fastest_win")
            rounded_elapsed = round(float(elapsed_seconds), 2)
            if prev_fastest is None or rounded_elapsed < float(prev_fastest):
                record["fastest_win"] = rounded_elapsed

            cat_wins = record.setdefault("category_wins", {})
            cat_wins[category] = int(cat_wins.get(category, 0)) + 1

            mode_wins = record.setdefault("mode_wins", {})
            mode_wins[mode] = int(mode_wins.get(mode, 0)) + 1

            if is_daily:
                day_str = (target_date or date.today()).isoformat()
                daily_dates = record.setdefault("daily_completed_dates", [])
                if day_str not in daily_dates:
                    daily_dates.append(day_str)
        else:
            record["current_streak"] = 0

        round_payload = {
            "won": won,
            "mistakes": mistakes,
            "elapsed_seconds": elapsed_seconds,
            "hints_used": hints_used,
            "mode": mode,
            "is_daily": is_daily,
        }
        newly_unlocked: list[Achievement] = evaluate_achievements(
            record.get("achievements", []),
            record,
            round_payload,
        )
        if newly_unlocked:
            ach_list = record.setdefault("achievements", [])
            for ach in newly_unlocked:
                if ach.id not in ach_list:
                    ach_list.append(ach.id)

        self.save()
        return {
            "player": record["name"],
            "round_score": safe_score,
            "total_score": record["total_score"],
            "best_score": record["best_score"],
            "newly_unlocked": newly_unlocked,
        }

    def get_top_players(self, limit: int | None = 5, sort_by: str = "total_score") -> list[dict[str, Any]]:
        """Return top players sorted by total_score, best_score, or games_won descending."""
        valid_sort = sort_by if sort_by in ("total_score", "best_score", "games_won") else "total_score"
        players = []
        for name in self._data["players"]:
            record = self._data["players"][name]
            played = int(record.get("games_played", 0))
            won = int(record.get("games_won", 0))
            correct = int(record.get("total_correct_guesses", 0))
            wrong = int(record.get("total_wrong_guesses", 0))
            total_guesses = correct + wrong
            stats = dict(record)
            stats["win_rate"] = round((won / played) * 100, 1) if played > 0 else 0.0
            stats["accuracy"] = round((correct / total_guesses) * 100, 1) if total_guesses > 0 else 0.0
            players.append(stats)

        players.sort(
            key=lambda p: (
                -int(p.get(valid_sort, 0)),
                -int(p.get("best_score", 0)),
                -int(p.get("games_won", 0)),
                p.get("name", "").lower(),
            )
        )
        ranked: list[dict[str, Any]] = []
        selected = players[:limit] if limit is not None else players
        for idx, entry in enumerate(selected, start=1):
            row = dict(entry)
            row["rank"] = idx
            ranked.append(row)
        return ranked

    # ---------------- Save / Resume Game State ----------------
    def save_game_state(self, state: dict[str, Any]) -> None:
        """Persist an in-progress single-player game snapshot."""
        self.saved_game_path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = self.saved_game_path.with_suffix(".tmp")
        temp_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
        temp_path.replace(self.saved_game_path)

    def load_saved_game(self, player_name: str | None = None) -> dict[str, Any] | None:
        """Load saved game state if present and optionally matching player_name."""
        if not self.saved_game_path.exists():
            return None
        try:
            raw = json.loads(self.saved_game_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
        if not isinstance(raw, dict):
            return None
        if player_name:
            saved_player = str(raw.get("player_name", "")).strip().lower()
            if saved_player != _normalize_name(player_name).lower():
                return None
        return raw

    def clear_saved_game(self) -> None:
        """Remove any saved in-progress game snapshot."""
        try:
            if self.saved_game_path.exists():
                self.saved_game_path.unlink()
        except OSError:
            pass
