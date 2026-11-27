"""Entry point for Ultimate Hangman – Word Challenge."""

from __future__ import annotations

import argparse
from typing import Sequence

from assets_generator import ensure_assets
from leaderboard import LeaderboardManager
from settings import SettingsManager


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse command-line options for GUI or CLI launch."""
    parser = argparse.ArgumentParser(description="Ultimate Hangman – Word Challenge")
    parser.add_argument(
        "--cli",
        action="store_true",
        help="Launch the dark gaming-style console interface instead of the desktop GUI.",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> None:
    """Initialize required assets/data and launch the requested interface."""
    args = parse_args(argv)
    ensure_assets()
    LeaderboardManager()  # Ensures data/leaderboard.json and data/players.json are initialized safely.
    SettingsManager()     # Ensures data/settings.json is initialized safely.

    if args.cli:
        from cli import launch_cli

        launch_cli()
    else:
        from gui import launch_gui

        launch_gui()


if __name__ == "__main__":
    main()
