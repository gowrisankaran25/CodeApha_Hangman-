"""Core Hangman game state machine, timer, lives, hints, and serialization."""

from __future__ import annotations

from dataclasses import dataclass
import random
import time
from typing import Any, Callable

from scoring import ScoringEngine
from words import WordEntry, select_word

MAX_LIVES = 6

MODE_CONFIG: dict[str, dict[str, Any]] = {
    "Easy": {
        "time_limit": 60,
        "max_lives": MAX_LIVES,
        "label": "Easy (60s)",
        "description": "Common words • 6 attempts • 60 seconds",
    },
    "Medium": {
        "time_limit": 45,
        "max_lives": MAX_LIVES,
        "label": "Medium (45s)",
        "description": "Moderate words • 6 attempts • 45 seconds",
    },
    "Hard": {
        "time_limit": 30,
        "max_lives": MAX_LIVES,
        "label": "Hard (30s)",
        "description": "Difficult words • 6 attempts • 30 seconds",
    },
    "Challenge": {
        "time_limit": 20,
        "max_lives": MAX_LIVES,
        "label": "Challenge (20s)",
        "description": "Random categories • 6 attempts • 20s blitz timer",
    },
}


@dataclass(frozen=True)
class GuessResult:
    """Outcome of a player's letter guess."""

    accepted: bool
    correct: bool
    already_guessed: bool
    letter: str
    score_delta: int
    status: str
    message: str


@dataclass(frozen=True)
class HintResult:
    """Outcome of a player's hint request."""

    success: bool
    hint_type: int
    already_used: bool
    revealed_letter: str | None
    content: str
    score_delta: int
    status: str
    message: str


class HangmanGame:
    """Self-contained Hangman session state engine."""

    def __init__(
        self,
        player_name: str,
        mode: str = "Easy",
        category: str = "Random",
        word_entry: WordEntry | None = None,
        is_daily: bool = False,
        is_multiplayer: bool = False,
        time_limit: int | None = None,
        clock: Callable[[], float] = time.monotonic,
        rng: random.Random | None = None,
    ) -> None:
        if mode not in MODE_CONFIG:
            raise ValueError(f"Unsupported game mode: {mode}")

        self.player_name = player_name.strip() or "Player"
        self.mode = mode
        self.selected_category = "Random" if mode == "Challenge" else category
        self.is_daily = is_daily
        self.is_multiplayer = is_multiplayer
        self._clock = clock
        self._rng = rng or random.Random()

        self.word_entry = word_entry or select_word(
            category=self.selected_category,
            mode=self.mode,
            rng=self._rng,
        )
        self.word = self.word_entry.word.upper()

        config = MODE_CONFIG[self.mode]
        self.max_lives: int = int(config["max_lives"])
        self.lives: int = self.max_lives
        self.time_limit: int = int(time_limit if time_limit is not None else config["time_limit"])

        self.correct_letters: list[str] = []
        self.wrong_letters: list[str] = []
        self.hint_revealed_letters: list[str] = []
        self.used_hint_types: list[int] = []
        self.hints_used: int = 0
        self.description_revealed: bool = False
        self.category_revealed: bool = (
            self.selected_category != "Random"
            and self.mode != "Challenge"
            and not self.is_daily
            and not self.is_multiplayer
        )

        self.scoring = ScoringEngine()
        self.status: str = "playing"  # playing | won | lost_lives | lost_time
        self.elapsed_seconds: float = 0.0
        self.paused: bool = False
        self._last_tick: float = self._clock()

    @property
    def mistakes(self) -> int:
        """Number of wrong guesses made so far."""
        return len(self.wrong_letters)

    @property
    def score(self) -> int:
        """Current running score."""
        return self.scoring.current_score

    @property
    def final_score(self) -> int:
        """Non-negative final score for game over display and leaderboard."""
        return self.scoring.final_score

    @property
    def all_revealed_letters(self) -> set[str]:
        """Union of correctly guessed and hint-revealed letters."""
        return set(self.correct_letters) | set(self.hint_revealed_letters)

    @property
    def all_guessed_letters(self) -> set[str]:
        """All letters already guessed or revealed by hints."""
        return self.all_revealed_letters | set(self.wrong_letters)

    @property
    def masked_word(self) -> str:
        """Space-separated masked representation of the word (e.g., 'P Y _ _ _ N')."""
        revealed = self.all_revealed_letters
        return " ".join(ch if ch in revealed else "_" for ch in self.word)

    @property
    def remaining_time(self) -> float:
        """Remaining countdown seconds (clamped >= 0)."""
        return max(0.0, float(self.time_limit) - self.elapsed_seconds)

    @property
    def is_finished(self) -> bool:
        """Return True if the round has concluded."""
        return self.status != "playing"

    @property
    def won(self) -> bool:
        """Return True if the player won the round."""
        return self.status == "won"

    def is_word_solved(self) -> bool:
        """Return True if all unique letters in the word are revealed."""
        return set(self.word).issubset(self.all_revealed_letters)

    def tick(self) -> float:
        """Advance elapsed time and enforce timeout if timer reaches zero."""
        now = self._clock()
        if self.status == "playing" and not self.paused:
            delta = max(0.0, now - self._last_tick)
            self.elapsed_seconds += delta
            if self.elapsed_seconds >= self.time_limit:
                self.elapsed_seconds = float(self.time_limit)
                self.status = "lost_time"
        self._last_tick = now
        return self.remaining_time

    def pause(self) -> None:
        """Pause countdown timer."""
        self.tick()
        self.paused = True

    def resume(self) -> None:
        """Resume countdown timer without counting paused duration."""
        if self.paused:
            self._last_tick = self._clock()
            self.paused = False

    def guess_letter(self, raw_letter: str) -> GuessResult:
        """Process a single-letter guess and update lives, score, and game status."""
        self.tick()
        if self.is_finished:
            return GuessResult(
                accepted=False,
                correct=False,
                already_guessed=False,
                letter="",
                score_delta=0,
                status=self.status,
                message="Time's up! Game has already ended." if self.status == "lost_time" else "Game has already ended.",
            )

        letter = raw_letter.strip().upper()
        if len(letter) != 1 or not letter.isalpha() or not letter.isascii():
            return GuessResult(
                accepted=False,
                correct=False,
                already_guessed=False,
                letter=letter,
                score_delta=0,
                status=self.status,
                message="Please enter a single English letter (A-Z).",
            )

        if letter in self.all_guessed_letters:
            return GuessResult(
                accepted=False,
                correct=letter in self.word,
                already_guessed=True,
                letter=letter,
                score_delta=0,
                status=self.status,
                message=f"Letter '{letter}' was already guessed.",
            )

        if letter in self.word:
            self.correct_letters.append(letter)
            delta = self.scoring.record_correct_letter()
            if self.is_word_solved():
                delta += self.scoring.record_completion(self.mistakes)
                self.status = "won"
                msg = f"Correct! '{letter}' completes the word! (+{delta} pts)"
            else:
                msg = f"Correct! '{letter}' is in the word. (+{delta} pts)"
            return GuessResult(
                accepted=True,
                correct=True,
                already_guessed=False,
                letter=letter,
                score_delta=delta,
                status=self.status,
                message=msg,
            )

        self.wrong_letters.append(letter)
        self.lives = max(0, self.lives - 1)
        delta = self.scoring.record_incorrect_guess()
        if self.lives == 0:
            self.status = "lost_lives"
            msg = f"Wrong guess '{letter}' ({delta} pts). Out of lives!"
        else:
            msg = f"Wrong guess '{letter}' ({delta} pts). {self.lives} lives left."
        return GuessResult(
            accepted=True,
            correct=False,
            already_guessed=False,
            letter=letter,
            score_delta=delta,
            status=self.status,
            message=msg,
        )

    def hidden_letters_remaining(self) -> list[str]:
        """Return sorted unique letters in the target word not yet revealed."""
        revealed = self.all_revealed_letters
        return sorted({ch for ch in self.word if ch not in revealed})

    def use_hint(self, hint_type: int) -> HintResult:
        """Activate Hint 1 (description), Hint 2 (reveal letter), or Hint 3 (category)."""
        self.tick()
        if self.is_finished:
            return HintResult(
                success=False,
                hint_type=hint_type,
                already_used=False,
                revealed_letter=None,
                content="",
                score_delta=0,
                status=self.status,
                message="Cannot use hints after the round ends.",
            )

        if hint_type == 1:
            if self.description_revealed:
                return HintResult(
                    success=False,
                    hint_type=1,
                    already_used=True,
                    revealed_letter=None,
                    content=self.word_entry.description,
                    score_delta=0,
                    status=self.status,
                    message="Description hint has already been revealed.",
                )
            self.description_revealed = True
            self.hints_used += 1
            self.used_hint_types.append(1)
            delta = self.scoring.record_hint()
            return HintResult(
                success=True,
                hint_type=1,
                already_used=False,
                revealed_letter=None,
                content=self.word_entry.description,
                score_delta=delta,
                status=self.status,
                message=f"Hint 1 used ({delta} pts): {self.word_entry.description}",
            )

        if hint_type == 2:
            hidden = self.hidden_letters_remaining()
            if not hidden:
                return HintResult(
                    success=False,
                    hint_type=2,
                    already_used=True,
                    revealed_letter=None,
                    content="",
                    score_delta=0,
                    status=self.status,
                    message="All letters are already revealed.",
                )
            chosen = self._rng.choice(hidden)
            self.hint_revealed_letters.append(chosen)
            self.hints_used += 1
            self.used_hint_types.append(2)
            delta = self.scoring.record_hint()
            if self.is_word_solved():
                delta += self.scoring.record_completion(self.mistakes)
                self.status = "won"
                msg = f"Hint 2 revealed '{chosen}' and completed the word!"
            else:
                msg = f"Hint 2 used (-20 pts): Revealed letter '{chosen}'."
            return HintResult(
                success=True,
                hint_type=2,
                already_used=False,
                revealed_letter=chosen,
                content=chosen,
                score_delta=delta,
                status=self.status,
                message=msg,
            )

        if hint_type == 3:
            if self.category_revealed:
                return HintResult(
                    success=False,
                    hint_type=3,
                    already_used=True,
                    revealed_letter=None,
                    content=self.word_entry.category,
                    score_delta=0,
                    status=self.status,
                    message=f"Category is already known: {self.word_entry.category}.",
                )
            self.category_revealed = True
            self.hints_used += 1
            self.used_hint_types.append(3)
            delta = self.scoring.record_hint()
            return HintResult(
                success=True,
                hint_type=3,
                already_used=False,
                revealed_letter=None,
                content=self.word_entry.category,
                score_delta=delta,
                status=self.status,
                message=f"Hint 3 used ({delta} pts): Category is {self.word_entry.category}.",
            )

        return HintResult(
            success=False,
            hint_type=hint_type,
            already_used=False,
            revealed_letter=None,
            content="",
            score_delta=0,
            status=self.status,
            message="Invalid hint type. Choose 1, 2, or 3.",
        )

    def to_dict(self) -> dict[str, Any]:
        """Serialize active game state for Save & Resume."""
        self.tick()
        return {
            "player_name": self.player_name,
            "mode": self.mode,
            "selected_category": self.selected_category,
            "is_daily": self.is_daily,
            "is_multiplayer": self.is_multiplayer,
            "word_entry": {
                "word": self.word_entry.word,
                "category": self.word_entry.category,
                "difficulty": self.word_entry.difficulty,
                "description": self.word_entry.description,
            },
            "lives": self.lives,
            "max_lives": self.max_lives,
            "time_limit": self.time_limit,
            "elapsed_seconds": round(self.elapsed_seconds, 3),
            "correct_letters": list(self.correct_letters),
            "wrong_letters": list(self.wrong_letters),
            "hint_revealed_letters": list(self.hint_revealed_letters),
            "used_hint_types": list(self.used_hint_types),
            "hints_used": self.hints_used,
            "description_revealed": self.description_revealed,
            "category_revealed": self.category_revealed,
            "status": self.status,
            "scoring": self.scoring.to_dict(),
        }

    @classmethod
    def from_dict(
        cls,
        data: dict[str, Any],
        clock: Callable[[], float] = time.monotonic,
        rng: random.Random | None = None,
    ) -> "HangmanGame":
        """Restore a HangmanGame instance from a serialized save dictionary."""
        entry_raw = data["word_entry"]
        entry = WordEntry(
            word=str(entry_raw["word"]).upper(),
            category=str(entry_raw["category"]),
            difficulty=str(entry_raw["difficulty"]),
            description=str(entry_raw["description"]),
        )
        game = cls(
            player_name=str(data.get("player_name", "Player")),
            mode=str(data.get("mode", "Easy")),
            category=str(data.get("selected_category", "Random")),
            word_entry=entry,
            is_daily=bool(data.get("is_daily", False)),
            is_multiplayer=bool(data.get("is_multiplayer", False)),
            time_limit=int(data.get("time_limit", 60)),
            clock=clock,
            rng=rng,
        )
        game.lives = int(data.get("lives", game.max_lives))
        game.max_lives = int(data.get("max_lives", MAX_LIVES))
        game.elapsed_seconds = float(data.get("elapsed_seconds", 0.0))
        game.correct_letters = [str(ch).upper() for ch in data.get("correct_letters", [])]
        game.wrong_letters = [str(ch).upper() for ch in data.get("wrong_letters", [])]
        game.hint_revealed_letters = [str(ch).upper() for ch in data.get("hint_revealed_letters", [])]
        game.used_hint_types = [int(h) for h in data.get("used_hint_types", [])]
        game.hints_used = int(data.get("hints_used", len(game.used_hint_types)))
        game.description_revealed = bool(data.get("description_revealed", False))
        game.category_revealed = bool(data.get("category_revealed", False))
        game.status = str(data.get("status", "playing"))
        game.scoring = ScoringEngine.from_dict(data.get("scoring", {}))
        game._last_tick = clock()
        return game
