"""Dark gaming-style Console Interface for Ultimate Hangman (--cli mode)."""

from __future__ import annotations

import math
import os
import sys

from achievements import get_achievements_status
from game import HangmanGame, MODE_CONFIG
from leaderboard import LeaderboardManager
from words import CATEGORIES, get_daily_word

HANGMAN_ASCII: tuple[str, ...] = (
    "  +---+\n  |   |\n      |\n      |\n      |\n      |\n=========",
    "  +---+\n  |   |\n  O   |\n      |\n      |\n      |\n=========",
    "  +---+\n  |   |\n  O   |\n  |   |\n      |\n      |\n=========",
    "  +---+\n  |   |\n  O   |\n /|   |\n      |\n      |\n=========",
    "  +---+\n  |   |\n  O   |\n /|\\  |\n      |\n      |\n=========",
    "  +---+\n  |   |\n  O   |\n /|\\  |\n /    |\n      |\n=========",
    "  +---+\n  |   |\n  O   |\n /|\\  |\n / \\  |\n      |\n=========",
)

CYAN = "\033[96m"
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
MAGENTA = "\033[95m"
BOLD = "\033[1m"
RESET = "\033[0m"


def _enable_ansi() -> None:
    if os.name == "nt":
        os.system("")


def _clear() -> None:
    os.system("cls" if os.name == "nt" else "clear")


def _print_banner(title: str) -> None:
    print(f"{CYAN}{BOLD}========================================")
    print(f"       {title}")
    print(f"========================================{RESET}")


def _prompt(text: str) -> str:
    try:
        return input(text).strip()
    except (EOFError, KeyboardInterrupt):
        print("\nExiting Ultimate Hangman. Goodbye!")
        sys.exit(0)


def _select_category(current: str) -> str:
    _clear()
    _print_banner("SELECT CATEGORY")
    options = ["Random", *CATEGORIES]
    for idx, cat in enumerate(options, start=1):
        mark = " (Current)" if cat == current else ""
        print(f"  {idx}. {cat}{mark}")
    choice = _prompt("\nChoose category number (or Enter to keep current): ")
    if choice.isdigit() and 1 <= int(choice) <= len(options):
        return options[int(choice) - 1]
    return current


def _select_difficulty(current: str) -> str:
    _clear()
    _print_banner("DIFFICULTY LEVEL")
    modes = list(MODE_CONFIG.keys())
    for idx, m in enumerate(modes, start=1):
        mark = " (Current)" if m == current else ""
        print(f"  {idx}. {m} - {MODE_CONFIG[m]['description']}{mark}")
    choice = _prompt("\nChoose mode number (or Enter to keep current): ")
    if choice.isdigit() and 1 <= int(choice) <= len(modes):
        return modes[int(choice) - 1]
    return current


def _show_leaderboard(lb: LeaderboardManager) -> None:
    _clear()
    print(f"{YELLOW}{BOLD}======= LEADERBOARD ======={RESET}\n")
    top = lb.get_top_players(limit=5)
    if not top:
        print("No scores recorded yet. Play a game to claim Rank 1!")
    else:
        print(f"{'Rank':<7} {'Player':<14} {'Score':<8} {'Wins':<6}")
        print("-" * 38)
        for row in top:
            print(f"{row['rank']:<7} {row['name']:<14} {row['total_score']:<8} {row['games_won']:<6}")
    _prompt("\nPress Enter to continue...")


def _show_achievements(lb: LeaderboardManager, player_name: str) -> None:
    _clear()
    _print_banner("ACHIEVEMENTS")
    stats = lb.get_player_stats(player_name)
    for item in get_achievements_status(stats.get("achievements", [])):
        status = f"{GREEN}[UNLOCKED]{RESET}" if item["unlocked"] else f"{RED}[LOCKED]{RESET}"
        print(f"{status} {item['icon']} {item['name']} — {item['description']}")
    _prompt("\nPress Enter to continue...")


def _show_how_to_play() -> None:
    _clear()
    _print_banner("HOW TO PLAY")
    print(
        "- Guess the secret word one letter at a time (6 lives).\n"
        "- Beat the countdown timer: Easy 60s | Medium 45s | Hard 30s | Challenge 20s.\n"
        "- Type '1', '2', or '3' during gameplay to use hints (-20 pts each):\n"
        "    1 = Word description | 2 = Reveal random letter | 3 = Category\n"
        "- Type 'save' during a round to save your progress and exit to menu.\n"
        "- Scoring: +10 correct letter, +50 complete word, +100 no mistakes, -20 hint, -5 miss."
    )
    _prompt("\nPress Enter to continue...")


def _play_round(
    lb: LeaderboardManager,
    player_name: str,
    category: str,
    mode: str,
    is_daily: bool = False,
    saved_state: dict | None = None,
) -> tuple[str, str]:
    """Run one interactive CLI round and return next action + updated category."""
    while True:
        if saved_state:
            game = HangmanGame.from_dict(saved_state)
            lb.clear_saved_game()
            saved_state = None
        elif is_daily:
            entry = get_daily_word()
            game = HangmanGame(player_name, mode="Medium", category=entry.category, word_entry=entry, is_daily=True)
        else:
            game = HangmanGame(player_name, mode=mode, category=category)

        feedback = ""
        while not game.is_finished:
            game.tick()
            if game.is_finished:
                break

            _clear()
            print(HANGMAN_ASCII[min(6, game.mistakes)])
            print(f"\nPlayer: {CYAN}{game.player_name}{RESET}   |   Mode: {game.mode}   |   Time Left: {YELLOW}{math.ceil(game.remaining_time)}s{RESET}")
            cat_label = game.word_entry.category if game.category_revealed else "??? (Use Hint 3)"
            print(f"Category: {cat_label}")
            print(f"❤️ Lives: {game.lives}/{game.max_lives}")
            print(f"Correct Letters: {', '.join(game.correct_letters) or '-'}")
            print(f"Wrong Letters: {', '.join(game.wrong_letters) or '-'}")
            print(f"\nWord: {BOLD}{game.masked_word}{RESET}")
            print(f"Score: {GREEN}{game.score}{RESET}")
            if game.description_revealed:
                print(f"{MAGENTA}Hint: {game.word_entry.description}{RESET}")
            if feedback:
                print(f"\n{feedback}")

            raw = _prompt("\nYour Guess (A-Z, or 1/2/3 for Hint, 'save' to pause): ").strip()
            if raw.lower() == "save":
                game.pause()
                lb.save_game_state(game.to_dict())
                print(f"{YELLOW}Game saved! Returning to Main Menu.{RESET}")
                _prompt("Press Enter to continue...")
                return "menu", category

            if raw in ("1", "2", "3"):
                h_res = game.use_hint(int(raw))
                feedback = h_res.message
                continue

            g_res = game.guess_letter(raw)
            feedback = g_res.message

        summary = lb.record_game_result(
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

        _clear()
        print("================================")
        print("          GAME OVER")
        print("================================\n")
        print(f"Player: {game.player_name}")
        print(f"Correct Word: {game.word}")
        print(f"Final Score: {summary['round_score']} (Profile Total: {summary['total_score']})")
        if game.won:
            print(f"Result: {GREEN}YOU WON!{RESET}")
        elif game.status == "lost_time":
            print(f"Result: {YELLOW}TIME'S UP!{RESET}")
        else:
            print(f"Result: {RED}OUT OF LIVES!{RESET}")

        if summary["newly_unlocked"]:
            names = ", ".join(a.name for a in summary["newly_unlocked"])
            print(f"{YELLOW}New Achievements: {names}{RESET}")

        print("\n1. Play Again\n2. Change Category\n3. View Leaderboard\n4. Main Menu\n5. Exit")
        nxt = _prompt("\nSelect Option: ")
        if nxt == "1":
            is_daily = False
            continue
        if nxt == "2":
            category = _select_category(category)
            is_daily = False
            continue
        if nxt == "3":
            _show_leaderboard(lb)
            return "menu", category
        if nxt == "5":
            return "exit", category
        return "menu", category


def launch_cli() -> None:
    """Launch the dark gaming-style console interface."""
    _enable_ansi()
    lb = LeaderboardManager()
    _clear()
    _print_banner("ULTIMATE HANGMAN GAME")
    raw_name = _prompt("Enter your player name: ")
    profile = lb.get_or_create_player(raw_name or "Player")
    player_name = profile["name"]
    category = "Random"
    mode = "Easy"

    while True:
        _clear()
        _print_banner("ULTIMATE HANGMAN GAME")
        print(f"\n          WELCOME, {CYAN}{player_name.upper()}!{RESET}\n")
        print(f"  [Category: {category} | Difficulty: {mode}]\n")
        print("          1. START GAME")
        print("          2. SELECT CATEGORY")
        print("          3. DIFFICULTY LEVEL")
        print("          4. LEADERBOARD")
        print("          5. ACHIEVEMENTS")
        print("          6. HOW TO PLAY")
        print("          7. EXIT")
        print("          8. DAILY WORD CHALLENGE")
        saved = lb.load_saved_game(player_name)
        if saved:
            print("          9. RESUME SAVED GAME")
        print("\n========================================")
        option = _prompt("Select Your Option: ")

        if option == "1":
            action, category = _play_round(lb, player_name, category, mode)
            if action == "exit":
                break
        elif option == "2":
            category = _select_category(category)
            if mode == "Challenge" and category != "Random":
                mode = "Medium"
        elif option == "3":
            mode = _select_difficulty(mode)
            if mode == "Challenge":
                category = "Random"
        elif option == "4":
            _show_leaderboard(lb)
        elif option == "5":
            _show_achievements(lb, player_name)
        elif option == "6":
            _show_how_to_play()
        elif option == "7":
            print("Thanks for playing Ultimate Hangman!")
            break
        elif option == "8":
            action, category = _play_round(lb, player_name, category, mode, is_daily=True)
            if action == "exit":
                break
        elif option == "9" and saved:
            action, category = _play_round(lb, player_name, category, mode, saved_state=saved)
            if action == "exit":
                break
