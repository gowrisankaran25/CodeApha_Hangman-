"""Comprehensive unit and integration tests for Ultimate Hangman."""

from __future__ import annotations

from datetime import date
from pathlib import Path
import random
import tempfile
import tkinter as tk
import unittest

from achievements import ACHIEVEMENTS
from assets_generator import ensure_assets
from game import HangmanGame, MODE_CONFIG
from gui import UltimateHangmanApp
from leaderboard import LeaderboardManager
from settings import SettingsManager
from words import (
    CATEGORIES,
    DIFFICULTIES,
    WORD_BANK,
    get_daily_word,
    get_words_for,
    select_word,
    validate_custom_word,
)


class FakeClock:
    """Deterministic monotonic clock for timer tests."""

    def __init__(self, start: float = 100.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


class TestWordBank(unittest.TestCase):
    def test_categories_and_example_words_present(self) -> None:
        self.assertEqual(
            list(CATEGORIES),
            ["Animals", "Technology", "Sports", "Countries", "Science", "Movies"],
        )
        words_set = {entry.word for entry in WORD_BANK}
        expected_examples = {
            "ELEPHANT", "TIGER", "DOLPHIN",
            "PYTHON", "COMPUTER", "INTERNET",
            "CRICKET", "FOOTBALL", "TENNIS",
            "INDIA", "JAPAN", "GERMANY",
            "GRAVITY", "PHYSICS", "OXYGEN",
            "AVATAR", "TITANIC", "INCEPTION",
        }
        self.assertTrue(expected_examples.issubset(words_set))

    def test_every_category_has_all_difficulties_and_clean_clues(self) -> None:
        for cat in CATEGORIES:
            for diff in DIFFICULTIES:
                pool = get_words_for(cat, diff)
                self.assertGreaterEqual(len(pool), 5, f"{cat}/{diff} should have >=5 words")

        for entry in WORD_BANK:
            self.assertTrue(entry.word.isalpha() and entry.word.isascii() and entry.word.isupper())
            self.assertNotIn(
                entry.word.lower(),
                entry.description.lower(),
                f"Clue leaks word: {entry.word}",
            )

    def test_daily_word_deterministic_and_custom_validation(self) -> None:
        d1 = date(2026, 11, 26)
        self.assertEqual(get_daily_word(d1), get_daily_word(d1))
        self.assertEqual(validate_custom_word("  galaxy "), "GALAXY")
        with self.assertRaises(ValueError):
            validate_custom_word("AB")
        with self.assertRaises(ValueError):
            validate_custom_word("PY7HON")

    def test_challenge_mode_picks_random_medium_or_hard(self) -> None:
        rng = random.Random(42)
        picked = {select_word("Animals", "Challenge", rng=rng) for _ in range(15)}
        self.assertGreater(len({w.category for w in picked}), 1)
        self.assertTrue(all(w.difficulty in ("Medium", "Hard") for w in picked))


class TestGameEngineAndScoring(unittest.TestCase):
    def _python_entry(self):
        return next(w for w in WORD_BANK if w.word == "PYTHON")

    def test_perfect_win_scoring_and_masked_word(self) -> None:
        clock = FakeClock()
        game = HangmanGame("Gowri", mode="Easy", category="Technology", word_entry=self._python_entry(), clock=clock)
        self.assertEqual(game.time_limit, 60)
        self.assertEqual(game.lives, 6)
        self.assertEqual(game.masked_word, "_ _ _ _ _ _")

        for ch in "PYTHO":
            res = game.guess_letter(ch)
            self.assertTrue(res.accepted and res.correct)
            self.assertEqual(res.score_delta, 10)

        # Duplicate guess has zero impact
        dup = game.guess_letter("p")
        self.assertFalse(dup.accepted)
        self.assertTrue(dup.already_guessed)
        self.assertEqual(dup.score_delta, 0)

        clock.advance(7.5)
        final_res = game.guess_letter("N")
        self.assertTrue(final_res.accepted and final_res.correct)
        self.assertEqual(game.status, "won")
        self.assertEqual(game.masked_word, "P Y T H O N")
        # 6*10 + 50 complete + 100 no mistakes = 210
        self.assertEqual(game.score, 210)
        self.assertAlmostEqual(game.elapsed_seconds, 7.5)

    def test_incorrect_guesses_and_loss_by_lives(self) -> None:
        clock = FakeClock()
        game = HangmanGame("Arun", mode="Hard", category="Technology", word_entry=self._python_entry(), clock=clock)
        self.assertEqual(game.time_limit, 30)

        for idx, wrong in enumerate("ABCDEG", start=1):
            res = game.guess_letter(wrong)
            self.assertTrue(res.accepted and not res.correct)
            self.assertEqual(res.score_delta, -5)
            self.assertEqual(game.lives, 6 - idx)

        self.assertEqual(game.status, "lost_lives")
        self.assertEqual(game.score, -30)
        self.assertEqual(game.final_score, 0)

    def test_hints_behavior_and_penalties(self) -> None:
        clock = FakeClock()
        rng = random.Random(0)
        game = HangmanGame(
            "Kumar",
            mode="Challenge",
            category="Technology",
            word_entry=self._python_entry(),
            clock=clock,
            rng=rng,
        )
        self.assertEqual(game.time_limit, 20)
        self.assertFalse(game.category_revealed)

        h1 = game.use_hint(1)
        self.assertTrue(h1.success)
        self.assertEqual(h1.score_delta, -20)
        self.assertIn("programming language", h1.content.lower())

        # Re-using hint 1 should not double-penalize
        h1_dup = game.use_hint(1)
        self.assertFalse(h1_dup.success)
        self.assertTrue(h1_dup.already_used)
        self.assertEqual(h1_dup.score_delta, 0)

        h2 = game.use_hint(2)
        self.assertTrue(h2.success)
        self.assertEqual(h2.score_delta, -20)
        self.assertIn(h2.revealed_letter, "PYTHON")

        h3 = game.use_hint(3)
        self.assertTrue(h3.success)
        self.assertEqual(h3.content, "Technology")
        self.assertTrue(game.category_revealed)
        self.assertEqual(game.hints_used, 3)
        self.assertEqual(game.score, -60)

    def test_timer_expiry_and_pause_resume(self) -> None:
        clock = FakeClock()
        game = HangmanGame("Priya", mode="Medium", category="Technology", word_entry=self._python_entry(), clock=clock)
        self.assertEqual(game.time_limit, 45)

        clock.advance(20.0)
        game.pause()
        clock.advance(100.0)  # Should not count while paused
        game.resume()
        self.assertAlmostEqual(game.remaining_time, 25.0)

        clock.advance(25.0)
        game.tick()
        self.assertEqual(game.status, "lost_time")
        blocked = game.guess_letter("P")
        self.assertFalse(blocked.accepted)

    def test_serialization_roundtrip(self) -> None:
        clock = FakeClock()
        game = HangmanGame("Ravi", mode="Easy", category="Technology", word_entry=self._python_entry(), clock=clock)
        game.guess_letter("P")
        game.guess_letter("A")
        game.use_hint(1)
        clock.advance(12.0)
        snapshot = game.to_dict()

        restored = HangmanGame.from_dict(snapshot, clock=clock)
        self.assertEqual(restored.player_name, "Ravi")
        self.assertEqual(restored.correct_letters, ["P"])
        self.assertEqual(restored.wrong_letters, ["A"])
        self.assertTrue(restored.description_revealed)
        self.assertEqual(restored.lives, 5)
        self.assertEqual(restored.score, -15)
        self.assertAlmostEqual(restored.elapsed_seconds, 12.0)


class TestLeaderboardAndAchievements(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        tmp_path = Path(self._tmp.name)
        self.lb = LeaderboardManager(
            filepath=tmp_path / "leaderboard.json",
            saved_game_path=tmp_path / "saved.json",
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_top_five_ranking_and_achievements(self) -> None:
        res1 = self.lb.record_game_result(
            player_name="Gowri",
            round_score=250,
            won=True,
            mistakes=0,
            hints_used=1,
            correct_count=6,
            elapsed_seconds=8.5,
            category="Technology",
            mode="Challenge",
            is_daily=True,
        )
        unlocked_ids = {a.id for a in res1["newly_unlocked"]}
        self.assertEqual(
            unlocked_ids,
            {
                "first_victory",
                "perfect_player",
                "speed_champion",
                "hint_master",
                "challenge_conqueror",
                "daily_solver",
            },
        )

        # Record 5 more players to test Top 5 cap & sort order
        for name, score in [("Arun", 850), ("Kumar", 720), ("Priya", 650), ("Ravi", 500), ("Meera", 120)]:
            self.lb.record_game_result(
                player_name=name,
                round_score=score,
                won=True,
                mistakes=1,
                hints_used=0,
                correct_count=5,
                elapsed_seconds=20.0,
                category="Animals",
                mode="Easy",
            )

        top5 = self.lb.get_top_players(limit=5)
        self.assertEqual(len(top5), 5)
        self.assertEqual([r["name"] for r in top5], ["Arun", "Kumar", "Priya", "Ravi", "Gowri"])
        self.assertEqual(top5[0]["rank"], 1)

    def test_word_master_and_streak_hero(self) -> None:
        for i in range(10):
            res = self.lb.record_game_result(
                player_name="Gowri",
                round_score=100,
                won=True,
                mistakes=1,
                hints_used=0,
                correct_count=5,
                elapsed_seconds=15.0,
                category="Sports",
                mode="Easy",
            )
            ids = {a.id for a in res["newly_unlocked"]}
            if i == 2:
                self.assertIn("streak_hero", ids)
            if i == 9:
                self.assertIn("word_master", ids)

        stats = self.lb.get_player_stats("gowri")
        self.assertEqual(stats["games_won"], 10)
        self.assertEqual(stats["total_score"], 1000)
        self.assertIn("word_master", stats["achievements"])
        self.assertLessEqual(len(stats["achievements"]), len(ACHIEVEMENTS))

    def test_corrupted_json_and_save_resume(self) -> None:
        self.lb.filepath.write_text("{bad json", encoding="utf-8")
        self.lb.load()
        self.assertEqual(self.lb.get_top_players(), [])

        self.lb.save_game_state({"player_name": "Gowri", "mode": "Easy"})
        loaded = self.lb.load_saved_game("gowri")
        self.assertIsNotNone(loaded)
        self.assertIsNone(self.lb.load_saved_game("someone_else"))
        self.lb.clear_saved_game()
        self.assertIsNone(self.lb.load_saved_game("Gowri"))


class TestHintCompletionAndCLI(unittest.TestCase):
    def test_hint2_completing_final_letter_triggers_win(self) -> None:
        clock = FakeClock()
        entry = next(w for w in WORD_BANK if w.word == "INDIA")
        game = HangmanGame("Gowri", mode="Easy", category="Countries", word_entry=entry, clock=clock)
        for ch in ("I", "N", "D"):
            game.guess_letter(ch)
        res = game.use_hint(2)
        self.assertTrue(res.success)
        self.assertEqual(res.revealed_letter, "A")
        self.assertEqual(game.status, "won")
        # 3*10 + 50 complete + 100 no mistakes - 20 hint = 160
        self.assertEqual(game.score, 160)

    def test_main_cli_arg_parsing_and_cli_art(self) -> None:
        import cli
        import main

        self.assertFalse(main.parse_args([]).cli)
        self.assertTrue(main.parse_args(["--cli"]).cli)
        self.assertEqual(len(cli.HANGMAN_ASCII), 7)

    def test_settings_persistence_and_players_json_sync(self) -> None:
        import json

        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            sm = SettingsManager(tpath / "settings.json")
            sm.settings.theme = "light"
            sm.settings.sound_enabled = False
            sm.settings.default_mode = "Hard"
            sm.save()

            reloaded = SettingsManager(tpath / "settings.json")
            self.assertEqual(reloaded.settings.theme, "light")
            self.assertFalse(reloaded.settings.sound_enabled)
            self.assertEqual(reloaded.settings.default_mode, "Hard")

            lb = LeaderboardManager(
                filepath=tpath / "leaderboard.json",
                players_path=tpath / "players.json",
                saved_game_path=tpath / "saved.json",
            )
            lb.record_game_result("Gowri", 210, True, 0, 0, 6, 9.0, "Technology", "Easy")
            self.assertTrue((tpath / "players.json").exists())
            self.assertTrue((tpath / "leaderboard.json").exists())
            lb_json = json.loads((tpath / "leaderboard.json").read_text(encoding="utf-8"))
            self.assertEqual(lb_json["leaderboard"][0]["name"], "Gowri")


class TestAssetsAndGUISmoke(unittest.TestCase):
    def test_assets_and_tk_screens(self) -> None:
        assets = ensure_assets()
        for fname in ("background.png", "logo.png", "win.png", "gameover.png"):
            self.assertTrue((assets / fname).exists(), f"Missing asset {fname}")

        with tempfile.TemporaryDirectory() as tmp:
            lb = LeaderboardManager(
                filepath=Path(tmp) / "lb.json",
                saved_game_path=Path(tmp) / "save.json",
            )
            sm = SettingsManager(Path(tmp) / "settings.json")
            root = tk.Tk()
            root.withdraw()
            try:
                app = UltimateHangmanApp(root, leaderboard=lb, settings_manager=sm)
                app.sound.set_enabled(False)
                app.player_name = "Gowri"
                app.show_main_menu()
                app.show_category_select()
                app.show_difficulty_select()
                app.show_leaderboard()
                app.show_achievements()
                app.show_stats()
                app.show_settings()
                app.show_how_to_play()
                app.show_multiplayer_setup()

                # Daily Challenge & full win flow to Game Over screen
                app.start_daily_challenge()
                assert app.current_game is not None
                for ch in sorted(set(app.current_game.word)):
                    app._handle_guess(ch)
                app._finish_round(app.current_game)
                self.assertEqual(app.current_screen, "gameover")

                # Multiplayer match screens
                app.multiplayer_state = {
                    "players": ["Gowri", "Arun"],
                    "scores": {"Gowri": 150, "Arun": 90},
                    "wins": {"Gowri": 1, "Arun": 0},
                    "style": "random",
                    "mode": "Easy",
                    "turn_index": 3,
                    "total_turns": 4,
                }
                app._prepare_next_multiplayer_turn()
                app._show_multiplayer_final_results()
                app._toggle_theme()
                root.update_idletasks()
            finally:
                app._cancel_timer()
                root.destroy()

    def test_web_edition_sync(self) -> None:
        import json

        root_dir = Path(__file__).resolve().parent.parent
        self.assertTrue((root_dir / "index.html").exists(), "Missing root index.html for GitHub Pages")
        self.assertTrue((root_dir / ".nojekyll").exists(), "Missing .nojekyll for GitHub Pages")
        docs_dir = root_dir / "docs"
        for name in ("index.html", "styles.css", "app.js", "data.js"):
            self.assertTrue((docs_dir / name).exists(), f"Missing web file docs/{name}")
        for img in ("background.png", "logo.png", "win.png", "gameover.png"):
            self.assertTrue((docs_dir / "assets" / img).exists(), f"Missing web asset docs/assets/{img}")

        raw_js = (docs_dir / "data.js").read_text(encoding="utf-8")
        prefix = "window.HANGMAN_DATA = "
        self.assertTrue(raw_js.startswith(prefix))
        payload = json.loads(raw_js[len(prefix) :].rstrip(";\n\r "))
        self.assertEqual(len(payload["words"]), len(WORD_BANK))
        self.assertEqual(len(payload["achievements"]), len(ACHIEVEMENTS))
        self.assertEqual(payload["categories"], list(CATEGORIES))


if __name__ == "__main__":
    unittest.main(verbosity=2)


