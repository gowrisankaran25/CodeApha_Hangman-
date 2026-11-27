# Ultimate Hangman – Word Challenge

A desktop and console word-guessing mini-game built with **Python**, **Tkinter**, **Pillow (PIL)**, and **JSON** persistence. Features multiple difficulty modes, 6 themed word categories (90 curated words), a 3-tier hint system, countdown timers, animated Hangman graphics, sound effects, dark/light themes, achievements, a Top 5 leaderboard, player statistics, a Daily Word Challenge, 2-player multiplayer mode, and save/resume progress.

---

## Features

- **Player Profiles & Personalized Welcome**: Register or switch players; scores, statistics, daily completions, and achievements persist in `data/leaderboard.json`.
- **4 Game Modes & Countdown Timers**:
  - **Easy**: Common words, 6 lives, **60s** timer
  - **Medium**: Moderate words, 6 lives, **45s** timer
  - **Hard**: Difficult words, 6 lives, **30s** timer
  - **Challenge**: Random categories (Medium/Hard words), 6 lives, **20s** blitz timer
- **6 Categories + Random**: `Animals`, `Technology`, `Sports`, `Countries`, `Science`, `Movies`, and `Random`.
- **3-Tier Hint System** (`-20` points each):
  - **Hint 1**: Word description clue
  - **Hint 2**: Reveal one random hidden letter
  - **Hint 3**: Reveal the category (when hidden in Random, Challenge, Daily, or Multiplayer modes)
- **Scoring System**:
  - Correct letter: `+10`
  - Complete the word: `+50`
  - Complete without mistakes: `+100` bonus
  - Use a hint: `-20`
  - Incorrect guess: `-5`
- **Achievements**:
  - Core: *First Victory*, *Perfect Player*, *Word Master* (10 wins), *Speed Champion* (win within 10s), *Hint Master* (win using a hint)
  - Bonus: *Challenge Conqueror*, *Streak Hero* (3 wins in a row), *Daily Solver*
- **Extra Features**:
  - Animated Hangman gallows & celebration confetti in Tkinter
  - Dark & Light theme toggle
  - Non-blocking sound effects with mute toggle
  - Daily Word Challenge (deterministic per calendar date)
  - 2-Player Multiplayer Mode (Secret Word Duel & Random Word Duel)
  - Save & Resume in-progress single-player rounds (`data/saved_game.json`)
  - Full dark-style Console Interface via `--cli`

---

## Project Structure

```text
Hangman game/
├── main.py                # Unified entry point (GUI default or --cli)
├── home.py                # Home screen, settings view, and navigation screens
├── gui.py                 # 3-column gameplay GUI, animations, and result screen
├── ui_kit.py              # Pillow glass panels, gradient text, stars & neon pills
├── settings.py            # Persistent theme, audio, animation & default settings
├── cli.py                 # Dark gaming-style console interface
├── game.py                # Core HangmanGame state machine & timer
├── words.py               # 90-word bank, categories, daily word & validation
├── scoring.py             # ScoringEngine & breakdown tracking
├── leaderboard.py         # Player profiles, rankings, stats & save/resume
├── achievements.py        # Core & bonus achievement evaluation
├── sound.py               # Asynchronous sound effects with mute support
├── assets_generator.py    # Pillow PNG asset generator
├── assets/
│   ├── background.png
│   ├── logo.png
│   ├── win.png
│   └── gameover.png
├── data/
│   ├── leaderboard.json
│   ├── players.json
│   └── settings.json
├── docs/                  # Web Edition for GitHub Pages deployment
│   ├── index.html
│   ├── styles.css
│   ├── app.js
│   ├── data.js
│   └── assets/
├── .github/workflows/     # CI test/build (.exe) and Pages workflows
├── requirements.txt
└── tests/
    └── test_hangman.py
```

---

## Requirements & Running

- **Python 3.10+** (tested on Python 3.14.5)
- **Pillow** (`PIL`) and **Tkinter** (bundled with standard Windows Python installations)

```bash
pip install -r requirements.txt
```

### Launch Desktop GUI (Recommended)
```bash
python main.py
```

### Launch Console Mode
```bash
python main.py --cli
```

### Run Automated Tests
```bash
python -m unittest discover -s tests -v
```

### Web Deployment (GitHub Pages) & CI Build
- Every push to `main` triggers `.github/workflows/ci.yml`, which runs the full test suite and builds a downloadable `UltimateHangman.exe` artifact on Windows.
- The playable **Web Edition** lives in `docs/` (`https://gowrisankaran25.github.io/CodeApha_Hangman-/`) — enable **Settings → Pages → Deploy from a branch (`main` / `/docs`)** or run `.github/workflows/pages.yml`.
