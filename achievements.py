"""Achievement definitions and unlock evaluation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Achievement:
    """Represents a single unlockable achievement."""

    id: str
    name: str
    description: str
    icon: str
    core: bool = True


ACHIEVEMENTS: tuple[Achievement, ...] = (
    Achievement(
        id="first_victory",
        name="First Victory",
        description="Win your first game.",
        icon="🏆",
        core=True,
    ),
    Achievement(
        id="perfect_player",
        name="Perfect Player",
        description="Win a game without any mistakes.",
        icon="💎",
        core=True,
    ),
    Achievement(
        id="word_master",
        name="Word Master",
        description="Win 10 games total.",
        icon="👑",
        core=True,
    ),
    Achievement(
        id="speed_champion",
        name="Speed Champion",
        description="Guess the full word within 10 seconds.",
        icon="⚡",
        core=True,
    ),
    Achievement(
        id="hint_master",
        name="Hint Master",
        description="Win a round after using at least one hint.",
        icon="💡",
        core=True,
    ),
    Achievement(
        id="challenge_conqueror",
        name="Challenge Conqueror",
        description="Win a round in Challenge mode (20s blitz).",
        icon="🔥",
        core=False,
    ),
    Achievement(
        id="streak_hero",
        name="Streak Hero",
        description="Achieve a winning streak of 3 games in a row.",
        icon="🚀",
        core=False,
    ),
    Achievement(
        id="daily_solver",
        name="Daily Solver",
        description="Complete a Daily Word Challenge.",
        icon="🎁",
        core=False,
    ),
)

ACHIEVEMENT_BY_ID: dict[str, Achievement] = {item.id: item for item in ACHIEVEMENTS}


def evaluate_achievements(
    already_unlocked: list[str] | set[str],
    player_stats: dict[str, Any],
    round_result: dict[str, Any],
) -> list[Achievement]:
    """Evaluate which achievements are newly unlocked after a completed round."""
    unlocked_set = set(already_unlocked)
    won = bool(round_result.get("won", False))
    if not won:
        return []

    wins = int(player_stats.get("games_won", 0))
    streak = int(player_stats.get("current_streak", 0))
    mistakes = int(round_result.get("mistakes", 0))
    elapsed = float(round_result.get("elapsed_seconds", 9999.0))
    hints_used = int(round_result.get("hints_used", 0))
    mode = str(round_result.get("mode", ""))
    is_daily = bool(round_result.get("is_daily", False))

    checks: dict[str, bool] = {
        "first_victory": wins >= 1,
        "perfect_player": mistakes == 0,
        "word_master": wins >= 10,
        "speed_champion": elapsed <= 10.0,
        "hint_master": hints_used >= 1,
        "challenge_conqueror": mode == "Challenge",
        "streak_hero": streak >= 3,
        "daily_solver": is_daily,
    }

    newly_unlocked: list[Achievement] = []
    for achievement in ACHIEVEMENTS:
        if achievement.id not in unlocked_set and checks.get(achievement.id, False):
            newly_unlocked.append(achievement)
    return newly_unlocked


def get_achievements_status(unlocked_ids: list[str] | set[str]) -> list[dict[str, Any]]:
    """Return all achievements annotated with their unlock state."""
    unlocked_set = set(unlocked_ids)
    return [
        {
            "id": item.id,
            "name": item.name,
            "description": item.description,
            "icon": item.icon,
            "core": item.core,
            "unlocked": item.id in unlocked_set,
        }
        for item in ACHIEVEMENTS
    ]
