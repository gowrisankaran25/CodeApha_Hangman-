"""Scoring engine matching the Ultimate Hangman point system."""

from __future__ import annotations

from dataclasses import dataclass

POINTS_CORRECT_LETTER = 10
POINTS_WORD_COMPLETE = 50
POINTS_NO_MISTAKE_BONUS = 100
PENALTY_HINT = -20
PENALTY_INCORRECT_GUESS = -5


@dataclass
class ScoreBreakdown:
    """Detailed breakdown of points earned and penalties incurred in a round."""

    correct_letter_points: int = 0
    completion_bonus: int = 0
    perfect_bonus: int = 0
    hint_penalty: int = 0
    mistake_penalty: int = 0

    @property
    def total(self) -> int:
        """Return the exact net score for the round."""
        return (
            self.correct_letter_points
            + self.completion_bonus
            + self.perfect_bonus
            + self.hint_penalty
            + self.mistake_penalty
        )

    @property
    def leaderboard_score(self) -> int:
        """Return non-negative score eligible for leaderboard accumulation."""
        return max(0, self.total)


class ScoringEngine:
    """Tracks round score events and produces transparent score breakdowns."""

    def __init__(self, breakdown: ScoreBreakdown | None = None) -> None:
        self.breakdown = breakdown or ScoreBreakdown()

    @property
    def current_score(self) -> int:
        """Return the current running round score."""
        return self.breakdown.total

    @property
    def final_score(self) -> int:
        """Return the non-negative final score for display on completion/leaderboard."""
        return self.breakdown.leaderboard_score

    def record_correct_letter(self) -> int:
        """Award points for a correct letter guess and return the delta."""
        self.breakdown.correct_letter_points += POINTS_CORRECT_LETTER
        return POINTS_CORRECT_LETTER

    def record_incorrect_guess(self) -> int:
        """Apply penalty for an incorrect guess and return the delta."""
        self.breakdown.mistake_penalty += PENALTY_INCORRECT_GUESS
        return PENALTY_INCORRECT_GUESS

    def record_hint(self) -> int:
        """Apply penalty for using a hint and return the delta."""
        self.breakdown.hint_penalty += PENALTY_HINT
        return PENALTY_HINT

    def record_completion(self, mistakes: int) -> int:
        """Award completion bonus and perfect bonus if there were zero mistakes."""
        delta = POINTS_WORD_COMPLETE
        self.breakdown.completion_bonus += POINTS_WORD_COMPLETE
        if mistakes == 0:
            self.breakdown.perfect_bonus += POINTS_NO_MISTAKE_BONUS
            delta += POINTS_NO_MISTAKE_BONUS
        return delta

    def to_dict(self) -> dict[str, int]:
        """Serialize score breakdown to a JSON-compatible dictionary."""
        return {
            "correct_letter_points": self.breakdown.correct_letter_points,
            "completion_bonus": self.breakdown.completion_bonus,
            "perfect_bonus": self.breakdown.perfect_bonus,
            "hint_penalty": self.breakdown.hint_penalty,
            "mistake_penalty": self.breakdown.mistake_penalty,
        }

    @classmethod
    def from_dict(cls, data: dict[str, int]) -> "ScoringEngine":
        """Restore a ScoringEngine instance from serialized data."""
        return cls(
            ScoreBreakdown(
                correct_letter_points=int(data.get("correct_letter_points", 0)),
                completion_bonus=int(data.get("completion_bonus", 0)),
                perfect_bonus=int(data.get("perfect_bonus", 0)),
                hint_penalty=int(data.get("hint_penalty", 0)),
                mistake_penalty=int(data.get("mistake_penalty", 0)),
            )
        )
