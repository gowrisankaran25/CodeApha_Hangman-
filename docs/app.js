(() => {
  "use strict";

  const DATA = window.HANGMAN_DATA;
  const STORAGE_PLAYERS = "uh_players_v1";
  const STORAGE_SETTINGS = "uh_settings_v1";
  const STORAGE_SAVE = "uh_saved_game_v1";

  const CATEGORY_ICONS = {
    Random: "🎲",
    Animals: "🐾",
    Technology: "💻",
    Sports: "⚽",
    Countries: "🌍",
    Science: "🔬",
    Movies: "🎬",
  };

  const memoryStorage = new Map();

  function safeGet(key, fallback = null) {
    try {
      const val = window.localStorage.getItem(key);
      return val !== null ? val : memoryStorage.has(key) ? memoryStorage.get(key) : fallback;
    } catch {
      return memoryStorage.has(key) ? memoryStorage.get(key) : fallback;
    }
  }

  function safeSet(key, value) {
    const str = String(value);
    memoryStorage.set(key, str);
    try {
      window.localStorage.setItem(key, str);
    } catch {
      // Fall back to in-memory storage when localStorage is blocked or full.
    }
  }

  function safeRemove(key) {
    memoryStorage.delete(key);
    try {
      window.localStorage.removeItem(key);
    } catch {
      // Ignore storage removal errors under strict privacy settings.
    }
  }

  function escapeHtml(text) {
    return String(text)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#39;");
  }

  function loadSettings() {
    try {
      const parsed = JSON.parse(safeGet(STORAGE_SETTINGS, "{}") || "{}");
      return {
        theme: parsed && parsed.theme === "light" ? "light" : "dark",
        soundEnabled: !parsed || parsed.soundEnabled !== false,
        defaultMode: parsed && DATA.modeConfig[parsed.defaultMode] ? parsed.defaultMode : "Easy",
        defaultCategory:
          parsed && (parsed.defaultCategory === "Random" || DATA.categories.includes(parsed.defaultCategory))
            ? parsed.defaultCategory
            : "Random",
      };
    } catch {
      return { theme: "dark", soundEnabled: true, defaultMode: "Easy", defaultCategory: "Random" };
    }
  }

  function saveSettings(cfg) {
    safeSet(STORAGE_SETTINGS, JSON.stringify(cfg));
  }

  function loadPlayers() {
    try {
      const parsed = JSON.parse(safeGet(STORAGE_PLAYERS, "{}") || "{}");
      return parsed && typeof parsed === "object" && !Array.isArray(parsed) ? parsed : {};
    } catch {
      return {};
    }
  }

  function savePlayers(map) {
    safeSet(STORAGE_PLAYERS, JSON.stringify(map));
  }

  function emptyProfile(name) {
    return {
      name,
      total_score: 0,
      best_score: 0,
      games_played: 0,
      games_won: 0,
      current_streak: 0,
      best_streak: 0,
      fastest_win: null,
      perfect_wins: 0,
      total_hints_used: 0,
      total_correct_guesses: 0,
      total_wrong_guesses: 0,
      achievements: [],
      daily_completed_dates: [],
    };
  }

  function normalizeProfile(raw, fallbackName) {
    const base = emptyProfile(fallbackName);
    if (!raw || typeof raw !== "object") return base;
    const cleanName = typeof raw.name === "string" && raw.name.trim() ? raw.name.trim() : fallbackName;
    return {
      ...base,
      ...raw,
      name: cleanName,
      total_score: Number.isFinite(Number(raw.total_score)) ? Number(raw.total_score) : 0,
      best_score: Number.isFinite(Number(raw.best_score)) ? Number(raw.best_score) : 0,
      games_played: Number.isFinite(Number(raw.games_played)) ? Number(raw.games_played) : 0,
      games_won: Number.isFinite(Number(raw.games_won)) ? Number(raw.games_won) : 0,
      current_streak: Number.isFinite(Number(raw.current_streak)) ? Number(raw.current_streak) : 0,
      best_streak: Number.isFinite(Number(raw.best_streak)) ? Number(raw.best_streak) : 0,
      fastest_win: raw.fastest_win !== null && Number.isFinite(Number(raw.fastest_win)) ? Number(raw.fastest_win) : null,
      perfect_wins: Number.isFinite(Number(raw.perfect_wins)) ? Number(raw.perfect_wins) : 0,
      total_hints_used: Number.isFinite(Number(raw.total_hints_used)) ? Number(raw.total_hints_used) : 0,
      total_correct_guesses: Number.isFinite(Number(raw.total_correct_guesses)) ? Number(raw.total_correct_guesses) : 0,
      total_wrong_guesses: Number.isFinite(Number(raw.total_wrong_guesses)) ? Number(raw.total_wrong_guesses) : 0,
      achievements: Array.isArray(raw.achievements) ? [...raw.achievements] : [],
      daily_completed_dates: Array.isArray(raw.daily_completed_dates) ? [...raw.daily_completed_dates] : [],
    };
  }

  function getOrCreatePlayer(rawName) {
    const clean = String(rawName || "").trim().replace(/\s+/g, " ") || "Player";
    const players = loadPlayers();
    const matchKey = Object.keys(players).find((k) => k.toLowerCase() === clean.toLowerCase());
    if (matchKey) {
      return normalizeProfile(players[matchKey], matchKey);
    }
    const created = emptyProfile(clean);
    players[clean] = created;
    savePlayers(players);
    return created;
  }

  function enrichStats(p) {
    const winRate = p.games_played > 0 ? ((p.games_won / p.games_played) * 100).toFixed(1) : "0.0";
    const totalG = p.total_correct_guesses + p.total_wrong_guesses;
    const accuracy = totalG > 0 ? ((p.total_correct_guesses / totalG) * 100).toFixed(1) : "0.0";
    return { ...p, win_rate: winRate, accuracy };
  }

  function todayIso() {
    const d = new Date();
    const m = String(d.getMonth() + 1).padStart(2, "0");
    const day = String(d.getDate()).padStart(2, "0");
    return `${d.getFullYear()}-${m}-${day}`;
  }

  function getDailyWord() {
    const str = todayIso();
    let hash = 0;
    for (let i = 0; i < str.length; i += 1) {
      hash = (hash * 31 + str.charCodeAt(i)) >>> 0;
    }
    return DATA.words[hash % DATA.words.length];
  }

  function pickWord(category, mode) {
    let pool = DATA.words;
    if (mode === "Challenge") {
      pool = DATA.words.filter((w) => w.difficulty === "Medium" || w.difficulty === "Hard");
    } else {
      if (category && category !== "Random") {
        pool = pool.filter((w) => w.category === category);
      }
      const byDiff = pool.filter((w) => w.difficulty === mode);
      if (byDiff.length) pool = byDiff;
    }
    return pool[Math.floor(Math.random() * pool.length)];
  }

  // Web Audio API Arcade Synthesizer
  let audioCtx = null;
  function playCue(type) {
    try {
      if (!state.settings.soundEnabled) return;
      const AudioCtor = window.AudioContext || window.webkitAudioContext;
      if (!AudioCtor) return;
      if (!audioCtx) audioCtx = new AudioCtor();
      if (audioCtx.state === "suspended" && typeof audioCtx.resume === "function") {
        audioCtx.resume().catch(() => {});
      }
      const seq = {
        click: [[640, 0.03]],
        correct: [[587, 0.06], [880, 0.09]],
        wrong: [[240, 0.11], [170, 0.13]],
        hint: [[523, 0.06], [659, 0.08]],
        win: [[523, 0.08], [659, 0.08], [784, 0.1], [1046, 0.18]],
        lose: [[392, 0.13], [349, 0.13], [294, 0.22]],
      }[type];
      if (!seq) return;
      let at = audioCtx.currentTime;
      for (const [freq, dur] of seq) {
        const osc = audioCtx.createOscillator();
        const gain = audioCtx.createGain();
        osc.type = "triangle";
        osc.frequency.setValueAtTime(freq, at);
        gain.gain.setValueAtTime(0.08, at);
        gain.gain.exponentialRampToValueAtTime(0.001, at + dur);
        osc.connect(gain);
        gain.connect(audioCtx.destination);
        osc.start(at);
        osc.stop(at + dur);
        at += dur * 0.9;
      }
    } catch {
      // Ignore audio hardware or browser autoplay errors so UI never stalls.
    }
  }

  const state = {
    settings: loadSettings(),
    playerName: null,
    loginError: "",
    selectedCategory: "Random",
    selectedMode: "Easy",
    screen: "login",
    game: null,
    lastResult: null,
    multiplayer: null,
    lbLimit: 5,
    lbSort: "total_score",
    timerId: null,
  };

  state.selectedCategory = state.settings.defaultCategory;
  state.selectedMode = state.settings.defaultMode;
  document.documentElement.setAttribute("data-theme", state.settings.theme);

  function stopTimer() {
    if (state.timerId !== null) {
      clearInterval(state.timerId);
      state.timerId = null;
    }
  }

  function createGame({ playerName, mode, category, wordEntry, isDaily = false, isMultiplayer = false }) {
    const cfg = DATA.modeConfig[mode] || DATA.modeConfig.Easy;
    const effCat = mode === "Challenge" ? "Random" : category;
    const entry = wordEntry || pickWord(effCat, mode);
    return {
      playerName,
      mode,
      selectedCategory: effCat,
      wordEntry: entry,
      word: entry.word.toUpperCase(),
      maxLives: 6,
      lives: 6,
      timeLimit: cfg.time_limit,
      elapsedSeconds: 0,
      lastTickMs: performance.now(),
      correctLetters: [],
      wrongLetters: [],
      hintLetters: [],
      hintsUsed: 0,
      descriptionRevealed: false,
      categoryRevealed: effCat !== "Random" && mode !== "Challenge" && !isDaily && !isMultiplayer,
      breakdown: { correct: 0, complete: 0, perfect: 0, hints: 0, mistakes: 0 },
      status: "playing",
      feedback: "Type on your keyboard or click letters below!",
      feedbackType: "muted",
      isDaily,
      isMultiplayer,
    };
  }

  function roundScore(g) {
    return g.breakdown.correct + g.breakdown.complete + g.breakdown.perfect + g.breakdown.hints + g.breakdown.mistakes;
  }

  function revealedSet(g) {
    return new Set([...g.correctLetters, ...g.hintLetters]);
  }

  function isSolved(g) {
    const rev = revealedSet(g);
    return [...new Set(g.word)].every((ch) => rev.has(ch));
  }

  function recordRoundResult(g) {
    const players = loadPlayers();
    const prof = getOrCreatePlayer(g.playerName);
    const won = g.status === "won";
    const finalScore = Math.max(0, roundScore(g));
    const mistakes = g.wrongLetters.length;

    prof.games_played += 1;
    prof.total_score += finalScore;
    prof.best_score = Math.max(prof.best_score, finalScore);
    prof.total_hints_used += g.hintsUsed;
    prof.total_correct_guesses += g.correctLetters.length;
    prof.total_wrong_guesses += mistakes;

    if (won) {
      prof.games_won += 1;
      prof.current_streak += 1;
      prof.best_streak = Math.max(prof.best_streak, prof.current_streak);
      if (mistakes === 0) prof.perfect_wins += 1;
      const rounded = Number(g.elapsedSeconds.toFixed(2));
      if (prof.fastest_win === null || rounded < prof.fastest_win) prof.fastest_win = rounded;
      if (g.isDaily) {
        const d = todayIso();
        if (!prof.daily_completed_dates.includes(d)) prof.daily_completed_dates.push(d);
      }
    } else {
      prof.current_streak = 0;
    }

    const newlyUnlocked = [];
    if (won) {
      const checks = {
        first_victory: prof.games_won >= 1,
        perfect_player: mistakes === 0,
        word_master: prof.games_won >= 10,
        speed_champion: g.elapsedSeconds <= 10,
        hint_master: g.hintsUsed >= 1,
        challenge_conqueror: g.mode === "Challenge",
        streak_hero: prof.current_streak >= 3,
        daily_solver: g.isDaily,
      };
      for (const ach of DATA.achievements) {
        if (!prof.achievements.includes(ach.id) && checks[ach.id]) {
          prof.achievements.push(ach.id);
          newlyUnlocked.push(ach);
        }
      }
    }

    players[prof.name] = prof;
    savePlayers(players);
    return { finalScore, totalScore: prof.total_score, bestScore: prof.best_score, newlyUnlocked };
  }

  function finishGame() {
    stopTimer();
    const g = state.game;
    if (!g) return;
    if (g.status === "lost_time") playCue("lose");

    if (g.isMultiplayer && state.multiplayer) {
      const mp = state.multiplayer;
      const pts = Math.max(0, roundScore(g));
      mp.scores[g.playerName] += pts;
      if (g.status === "won") mp.wins[g.playerName] += 1;
      mp.turnIndex += 1;
      state.lastResult = { game: g, roundScore: pts };
      state.screen = "mp_turn_end";
      render();
      return;
    }

    const summary = recordRoundResult(g);
    state.lastResult = { game: g, summary };
    state.screen = "result";
    render();
  }

  function tickGame() {
    const g = state.game;
    if (!g || g.status !== "playing") return;
    const now = performance.now();
    const dt = Math.max(0, (now - g.lastTickMs) / 1000);
    g.lastTickMs = now;
    g.elapsedSeconds += dt;
    if (g.elapsedSeconds >= g.timeLimit) {
      g.elapsedSeconds = g.timeLimit;
      g.status = "lost_time";
      finishGame();
      return;
    }
    const timerEl = document.getElementById("timer-text");
    const barEl = document.getElementById("timer-fill");
    if (timerEl && barEl) {
      const rem = Math.max(0, g.timeLimit - g.elapsedSeconds);
      const frac = rem / g.timeLimit;
      const color = frac > 0.45 ? "var(--success)" : frac > 0.2 ? "var(--warning)" : "var(--danger)";
      timerEl.textContent = `⏱ ${Math.ceil(rem)}s`;
      timerEl.style.color = color;
      barEl.style.width = `${Math.max(0, frac * 100)}%`;
      barEl.style.backgroundColor = color;
    }
  }

  function guessLetter(raw) {
    const g = state.game;
    if (!g || g.status !== "playing") return;
    tickGame();
    if (g.status !== "playing") return;

    const ch = String(raw || "").trim().toUpperCase();
    if (!/^[A-Z]$/.test(ch)) return;
    if (g.correctLetters.includes(ch) || g.wrongLetters.includes(ch) || g.hintLetters.includes(ch)) {
      g.feedback = `Letter '${ch}' was already guessed.`;
      g.feedbackType = "warning";
      render();
      return;
    }

    if (g.word.includes(ch)) {
      g.correctLetters.push(ch);
      g.breakdown.correct += 10;
      if (isSolved(g)) {
        g.breakdown.complete += 50;
        if (g.wrongLetters.length === 0) g.breakdown.perfect += 100;
        g.status = "won";
        g.feedback = `Correct! '${ch}' completes the word!`;
        g.feedbackType = "success";
        playCue("win");
        render();
        setTimeout(finishGame, 500);
        return;
      }
      g.feedback = `Correct! '${ch}' is in the word. (+10 pts)`;
      g.feedbackType = "success";
      playCue("correct");
    } else {
      g.wrongLetters.push(ch);
      g.lives = Math.max(0, g.lives - 1);
      g.breakdown.mistakes -= 5;
      if (g.lives === 0) {
        g.status = "lost_lives";
        g.feedback = `Wrong guess '${ch}' (-5 pts). Out of lives!`;
        g.feedbackType = "danger";
        playCue("lose");
        render();
        setTimeout(finishGame, 550);
        return;
      }
      g.feedback = `Wrong guess '${ch}' (-5 pts). ${g.lives} lives left.`;
      g.feedbackType = "danger";
      playCue("wrong");
    }
    render();
  }

  function useHint(type) {
    const g = state.game;
    if (!g || g.status !== "playing") return;
    if (type === 1 && !g.descriptionRevealed) {
      g.descriptionRevealed = true;
      g.hintsUsed += 1;
      g.breakdown.hints -= 20;
      g.feedback = `Hint 1 (-20 pts): ${g.wordEntry.description}`;
      g.feedbackType = "accent";
      playCue("hint");
    } else if (type === 2) {
      const rev = revealedSet(g);
      const hidden = [...new Set(g.word)].filter((c) => !rev.has(c));
      if (!hidden.length) return;
      const pick = hidden[Math.floor(Math.random() * hidden.length)];
      g.hintLetters.push(pick);
      g.hintsUsed += 1;
      g.breakdown.hints -= 20;
      if (isSolved(g)) {
        g.breakdown.complete += 50;
        if (g.wrongLetters.length === 0) g.breakdown.perfect += 100;
        g.status = "won";
        g.feedback = `Hint 2 revealed '${pick}' and completed the word!`;
        playCue("win");
        render();
        setTimeout(finishGame, 450);
        return;
      }
      g.feedback = `Hint 2 (-20 pts): Revealed letter '${pick}'.`;
      g.feedbackType = "accent";
      playCue("hint");
    } else if (type === 3 && !g.categoryRevealed) {
      g.categoryRevealed = true;
      g.hintsUsed += 1;
      g.breakdown.hints -= 20;
      g.feedback = `Hint 3 (-20 pts): Category is ${g.wordEntry.category}.`;
      g.feedbackType = "accent";
      playCue("hint");
    }
    render();
  }

  function renderGallowsSvg(mistakes, status) {
    const figColor = status === "lost_lives" || status === "lost_time" ? "var(--danger)" : "var(--accent)";
    const parts = [
      mistakes >= 1 ? `<circle cx="155" cy="64" r="19" stroke="${figColor}" stroke-width="4" fill="none" />` : "",
      mistakes >= 2 ? `<line x1="155" y1="83" x2="155" y2="138" stroke="${figColor}" stroke-width="4" stroke-linecap="round" />` : "",
      mistakes >= 3 ? `<line x1="155" y1="96" x2="127" y2="122" stroke="${figColor}" stroke-width="4" stroke-linecap="round" />` : "",
      mistakes >= 4 ? `<line x1="155" y1="96" x2="183" y2="122" stroke="${figColor}" stroke-width="4" stroke-linecap="round" />` : "",
      mistakes >= 5 ? `<line x1="155" y1="138" x2="133" y2="174" stroke="${figColor}" stroke-width="4" stroke-linecap="round" />` : "",
      mistakes >= 6 ? `<line x1="155" y1="138" x2="177" y2="174" stroke="${figColor}" stroke-width="4" stroke-linecap="round" />` : "",
    ].join("");

    let face = "";
    if (mistakes >= 1) {
      if (status === "lost_lives" || status === "lost_time") {
        face = `<line x1="146" y1="58" x2="152" y2="64" stroke="var(--danger)" stroke-width="2"/><line x1="152" y1="58" x2="146" y2="64" stroke="var(--danger)" stroke-width="2"/><line x1="158" y1="58" x2="164" y2="64" stroke="var(--danger)" stroke-width="2"/><line x1="164" y1="58" x2="158" y2="64" stroke="var(--danger)" stroke-width="2"/>`;
      } else if (status === "won") {
        face = `<circle cx="148" cy="61" r="2.2" fill="var(--success)"/><circle cx="162" cy="61" r="2.2" fill="var(--success)"/><path d="M148 70 Q155 76 162 70" stroke="var(--success)" stroke-width="2" fill="none"/>`;
      } else {
        face = `<circle cx="148" cy="61" r="2.2" fill="#f8fafc"/><circle cx="162" cy="61" r="2.2" fill="#f8fafc"/><line x1="149" y1="71" x2="161" y2="71" stroke="#f8fafc" stroke-width="2"/>`;
      }
    }

    return `
      <svg width="220" height="205" viewBox="0 0 220 205" aria-label="Hangman Gallows">
        <line x1="26" y1="190" x2="196" y2="190" stroke="#e2e8f0" stroke-width="4" stroke-linecap="round" />
        <line x1="60" y1="190" x2="60" y2="24" stroke="#e2e8f0" stroke-width="4" stroke-linecap="round" />
        <line x1="60" y1="24" x2="155" y2="24" stroke="#e2e8f0" stroke-width="4" stroke-linecap="round" />
        <line x1="60" y1="56" x2="92" y2="24" stroke="#94a3b8" stroke-width="3" stroke-linecap="round" />
        <line x1="155" y1="24" x2="155" y2="45" stroke="#ec4899" stroke-width="3" stroke-linecap="round" />
        ${parts}
        ${face}
      </svg>`;
  }

  function renderHeartsSvg(lives, maxLives = 6) {
    let html = "";
    for (let i = 0; i < maxLives; i += 1) {
      const filled = i < lives;
      html += `<svg width="24" height="22" viewBox="0 0 24 22"><path d="M12 20.3l-1.45-1.32C5.4 14.36 2 11.28 2 7.5 2 4.42 4.42 2 7.5 2c1.74 0 3.41.81 4.5 2.09C13.09 2.81 14.76 2 16.5 2 19.58 2 22 4.42 22 7.5c0 3.78-3.4 6.86-8.55 11.48L12 20.3z" fill="${filled ? "#f43f5e" : "transparent"}" stroke="${filled ? "#f472b6" : "var(--border)"}" stroke-width="1.8"/></svg>`;
    }
    return html;
  }

  function render() {
    const root = document.getElementById("app");
    stopTimer();

    if (state.screen === "login") {
      const names = Object.entries(loadPlayers())
        .map(([k, p]) => normalizeProfile(p, k))
        .sort((a, b) => b.total_score - a.total_score)
        .slice(0, 4);
      root.innerHTML = `
        <div class="glass-card login-box">
          <img src="assets/logo.png" class="hero-logo" alt="Logo" />
          <h1 class="gradient-title" style="font-size:2rem;">ULTIMATE HANGMAN</h1>
          <p style="color:var(--muted);font-weight:700;font-size:0.86rem;">JOURNEY THROUGH WORDS • WEB EDITION</p>
          <form id="login-form" class="login-form" novalidate>
            <label for="player-input" class="input-label">PLAYER NAME</label>
            <input
              id="player-input"
              name="playerName"
              type="text"
              class="text-input${state.loginError ? " input-error" : ""}"
              placeholder="Type your name (e.g. Gowri)..."
              value="${escapeHtml(state.playerName || "")}"
              autocomplete="nickname"
              enterkeyhint="go"
              spellcheck="false"
              maxlength="24"
            />
            <div id="login-error" class="form-error" role="alert" aria-live="polite">${escapeHtml(state.loginError || "")}</div>
            <button id="login-btn" type="submit" class="btn btn-primary" style="width:100%;">ENTER ARENA →</button>
            <button id="guest-btn" type="button" class="btn btn-secondary" style="width:100%;">🎮 PLAY AS GUEST</button>
          </form>
          ${names.length ? `<div style="font-size:0.85rem;color:var(--muted);font-weight:700;margin-top:4px;">Returning Players:</div><div class="row-group" style="justify-content:center;">${names.map((p) => `<button type="button" class="btn btn-secondary quick-player" data-name="${escapeHtml(p.name)}">${escapeHtml(p.name)}</button>`).join("")}</div>` : ""}
        </div>`;

      const form = document.getElementById("login-form");
      const input = document.getElementById("player-input");
      const errEl = document.getElementById("login-error");

      const enterAs = (rawName) => {
        const val = String(rawName || "").trim().replace(/\s+/g, " ");
        if (!val) {
          state.loginError = "Please enter your name above, or click Play as Guest.";
          errEl.textContent = state.loginError;
          input.classList.add("input-error");
          input.focus();
          return;
        }
        state.loginError = "";
        state.playerName = getOrCreatePlayer(val).name;
        state.screen = "home";
        render();
        playCue("click");
      };

      form.onsubmit = (e) => {
        e.preventDefault();
        enterAs(input.value);
      };
      input.oninput = () => {
        if (state.loginError) {
          state.loginError = "";
          errEl.textContent = "";
          input.classList.remove("input-error");
        }
      };
      document.getElementById("guest-btn").onclick = () => enterAs("Guest");
      document.querySelectorAll(".quick-player").forEach((b) => {
        b.onclick = () => enterAs(b.dataset.name);
      });
      try {
        input.focus();
        const len = input.value.length;
        input.setSelectionRange(len, len);
      } catch {
        // Ignore selection errors on unsupported environments.
      }
      return;
    }

    const pname = state.playerName || "Player";
    const stats = enrichStats(getOrCreatePlayer(pname));

    if (state.screen === "home") {
      const effCat = state.selectedMode === "Challenge" ? "Random (Challenge)" : state.selectedCategory;
      const modeLabel = (DATA.modeConfig[state.selectedMode] || DATA.modeConfig.Easy).label;
      const dailyDone = stats.daily_completed_dates.includes(todayIso());
      let saved = null;
      try {
        const rawSave = JSON.parse(safeGet(STORAGE_SAVE, "null") || "null");
        if (
          rawSave &&
          typeof rawSave.playerName === "string" &&
          typeof rawSave.word === "string" &&
          rawSave.wordEntry &&
          rawSave.playerName.toLowerCase() === pname.toLowerCase()
        ) {
          saved = rawSave;
        }
      } catch {
        saved = null;
      }
      root.innerHTML = `
        <div class="glass-card top-bar">
          <div class="row-group">
            <button class="btn btn-secondary" id="switch-user">👤 ${escapeHtml(pname)}</button>
            <button class="btn btn-secondary" id="toggle-sound">${state.settings.soundEnabled ? "🔊 Sound On" : "🔇 Muted"}</button>
            <button class="btn btn-secondary" id="toggle-theme">${state.settings.theme === "dark" ? "☀️ Light" : "🌙 Dark"}</button>
          </div>
          <div class="row-group">
            <span class="pill-badge" style="color:var(--warning);">⭐ ${stats.total_score} pts</span>
            <span class="pill-badge" style="color:var(--pink);">❤️ ${stats.games_won} Wins</span>
            <button class="btn btn-purple" id="go-settings">⚙ Settings</button>
          </div>
        </div>

        <div class="hero-section">
          <img src="assets/logo.png" class="hero-logo" alt="Logo" />
          <h1 class="gradient-title" style="font-size:2.55rem;">ULTIMATE HANGMAN</h1>
          <div class="hero-sub">Journey Through Words • ${CATEGORY_ICONS[effCat.split(" ")[0]] || "🎲"} ${escapeHtml(effCat)} • ⚡ ${escapeHtml(modeLabel)}</div>

          <div class="stat-trio">
            <div class="glass-card stat-tile">
              <div style="font-size:1.35rem;">🏆</div>
              <div class="val">${stats.total_score}</div>
              <div class="cap">Total Score</div>
            </div>
            <div class="glass-card stat-tile">
              <div style="font-size:1.35rem;">▶</div>
              <div class="val">${stats.games_won}</div>
              <div class="cap">Games Won</div>
            </div>
            <div class="glass-card stat-tile">
              <div style="font-size:1.35rem;">🎖</div>
              <div class="val">${stats.achievements.length}/${DATA.achievements.length}</div>
              <div class="cap">Achievements</div>
            </div>
          </div>

          <button id="start-game-btn" class="btn btn-primary btn-hero">▶ &nbsp; START GAME</button>

          <div class="glass-card nav-dock">
            <div class="nav-grid">
              <button class="btn btn-cyan" id="go-diff">⚡ Difficulty</button>
              <button class="btn btn-cyan" id="go-cat">🗂 Categories</button>
              <button class="btn btn-secondary" id="go-lb">🏆 Leaderboard</button>
              <button class="btn btn-secondary" id="go-ach">🎖 Achievements</button>
              <button class="btn ${dailyDone ? "btn-secondary" : "btn-success"}" id="go-daily">${dailyDone ? "🎁 Daily Word ✓" : "🎁 Daily Word"}</button>
              <button class="btn btn-purple" id="go-mp">⚔️ 2-Player Duel</button>
              <button class="btn btn-secondary" id="go-stats">📊 Statistics</button>
              <button class="btn btn-secondary" id="go-howto">📖 How To Play</button>
            </div>
            ${saved ? `<button class="btn btn-warning" id="resume-btn">💾 Resume Saved Game (${escapeHtml(saved.mode)})</button>` : ""}
          </div>
        </div>`;

      document.getElementById("switch-user").onclick = () => { playCue("click"); state.screen = "login"; render(); };
      document.getElementById("toggle-sound").onclick = () => {
        state.settings.soundEnabled = !state.settings.soundEnabled;
        saveSettings(state.settings);
        render();
      };
      document.getElementById("toggle-theme").onclick = () => {
        state.settings.theme = state.settings.theme === "dark" ? "light" : "dark";
        document.documentElement.setAttribute("data-theme", state.settings.theme);
        saveSettings(state.settings);
        render();
      };
      document.getElementById("start-game-btn").onclick = () => {
        playCue("click");
        state.multiplayer = null;
        state.game = createGame({ playerName: pname, mode: state.selectedMode, category: state.selectedCategory });
        state.screen = "game";
        render();
      };
      document.getElementById("go-daily").onclick = () => {
        playCue("click");
        state.multiplayer = null;
        const dw = getDailyWord();
        state.game = createGame({ playerName: pname, mode: "Medium", category: dw.category, wordEntry: dw, isDaily: true });
        state.screen = "game";
        render();
      };
      if (saved) {
        document.getElementById("resume-btn").onclick = () => {
          safeRemove(STORAGE_SAVE);
          saved.lastTickMs = performance.now();
          state.game = saved;
          state.screen = "game";
          render();
        };
      }
      const routes = {
        "go-diff": "difficulty",
        "go-cat": "category",
        "go-lb": "leaderboard",
        "go-ach": "achievements",
        "go-stats": "stats",
        "go-howto": "howto",
        "go-settings": "settings",
        "go-mp": "mp_setup",
      };
      Object.entries(routes).forEach(([id, scr]) => {
        document.getElementById(id).onclick = () => { playCue("click"); state.screen = scr; render(); };
      });
      return;
    }

    if (state.screen === "game" && state.game) {
      const g = state.game;
      const rev = revealedSet(g);
      const tag = g.isDaily ? "🎁 DAILY CHALLENGE" : g.isMultiplayer ? "⚔️ 2-PLAYER DUEL" : `⚡ ${g.mode.toUpperCase()} MODE`;
      const catText = g.categoryRevealed ? g.wordEntry.category : "??? (Use Hint 3)";
      const rem = Math.max(0, g.timeLimit - g.elapsedSeconds);
      const frac = rem / g.timeLimit;
      const timerColor = frac > 0.45 ? "var(--success)" : frac > 0.2 ? "var(--warning)" : "var(--danger)";

      const tilesHtml = g.word
        .split("")
        .map((ch) => {
          const shown = rev.has(ch) || g.status !== "playing";
          const missed = g.status !== "playing" && !rev.has(ch);
          const cls = missed ? "letter-tile missed" : g.status === "won" ? "letter-tile won" : shown ? "letter-tile revealed" : "letter-tile";
          return `<span class="${cls}">${shown ? ch : "_"}</span>`;
        })
        .join("");

      const hintsText = [];
      if (g.descriptionRevealed) hintsText.push(`💡 Clue: ${escapeHtml(g.wordEntry.description)}`);
      if (g.categoryRevealed && (g.selectedCategory === "Random" || g.mode === "Challenge" || g.isDaily || g.isMultiplayer)) {
        hintsText.push(`🏷 Category: ${escapeHtml(g.wordEntry.category)}`);
      }

      const kbdRows = ["QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM"]
        .map(
          (row) =>
            `<div class="kbd-row">${row
              .split("")
              .map((ch) => {
                const isRight = rev.has(ch);
                const isWrong = g.wrongLetters.includes(ch);
                const cls = isRight ? "keycap correct" : isWrong ? "keycap wrong" : "keycap";
                const dis = isRight || isWrong || g.status !== "playing" ? "disabled" : "";
                return `<button class="${cls}" data-key="${ch}" ${dis}>${ch}</button>`;
              })
              .join("")}</div>`
        )
        .join("");

      root.innerHTML = `
        <div class="glass-card top-bar">
          <div class="row-group">
            <img src="assets/logo.png" style="width:36px;height:36px;" alt="Logo" />
            <span class="gradient-title" style="font-size:1.25rem;">ULTIMATE HANGMAN</span>
            <span class="pill-badge" style="color:var(--accent);">${tag} • Category: ${escapeHtml(catText)}</span>
          </div>
          <div class="row-group">
            <button class="btn btn-secondary" id="g-sound">${state.settings.soundEnabled ? "🔊" : "🔇"}</button>
            ${!g.isMultiplayer ? `<button class="btn btn-warning" id="g-save">💾 Save & Pause</button>` : ""}
            <button class="btn btn-danger" id="g-quit">↩ Quit</button>
          </div>
        </div>

        <div class="game-grid">
          <div class="glass-card col-card">
            <div class="section-label">Gallows Arena</div>
            <div class="gallows-box">${renderGallowsSvg(g.wrongLetters.length, g.status)}</div>
            <div class="sub-card" style="text-align:center;">
              <div class="section-label">Remaining Lives</div>
              <div class="hearts-row">${renderHeartsSvg(g.lives, g.maxLives)}</div>
              <div style="font-weight:700;">${g.lives} / ${g.maxLives} Remaining</div>
            </div>
            <div class="sub-card" style="text-align:center;">
              <div class="section-label">Countdown Timer</div>
              <div id="timer-text" style="font-size:1.35rem;font-weight:800;color:${timerColor};margin-top:4px;">⏱ ${Math.ceil(rem)}s</div>
              <div class="timer-track"><div id="timer-fill" class="timer-fill" style="width:${frac * 100}%;background:${timerColor};"></div></div>
            </div>
          </div>

          <div class="glass-card col-card" style="border-color:rgba(56,189,248,0.65);">
            <div class="section-label">Guess The Secret Word</div>
            <div class="word-tiles">${tilesHtml}</div>
            <div class="hint-banner">${hintsText.length ? hintsText.join(" &nbsp;|&nbsp; ") : "Need a hand? Use Hint 1 (Clue), Hint 2 (Letter), or Hint 3 (Category) for -20 pts."}</div>
            <div class="feedback-line" style="color:var(--${g.feedbackType});">${escapeHtml(g.feedback)}</div>
            <div class="hint-btns">
              <button class="btn btn-secondary" id="h1" ${g.descriptionRevealed ? "disabled" : ""}>💡 Clue (-20)</button>
              <button class="btn btn-secondary" id="h2" ${g.status !== "playing" ? "disabled" : ""}>🔤 Letter (-20)</button>
              <button class="btn btn-secondary" id="h3" ${g.categoryRevealed ? "disabled" : ""}>🏷 Category (-20)</button>
            </div>
            <div class="kbd">${kbdRows}</div>
          </div>

          <div class="glass-card col-card">
            <div class="section-label" style="text-align:left;color:var(--accent);">Player & Round Info</div>
            <div class="stat-line"><span style="color:var(--muted);">Player</span><strong>${escapeHtml(g.playerName)}</strong></div>
            <div class="stat-line"><span style="color:var(--muted);">Difficulty</span><strong style="color:var(--accent2);">${escapeHtml(DATA.modeConfig[g.mode].label)}</strong></div>
            <div class="stat-line"><span style="color:var(--muted);">Current Score</span><strong style="color:var(--success);font-size:1.15rem;">⭐ ${roundScore(g)}</strong></div>
            <div class="sub-card">
              <div style="color:var(--success);font-weight:700;font-size:0.88rem;margin-bottom:6px;">Correct Guesses:<br>${g.correctLetters.join(", ") || "None yet"}</div>
              <div style="color:var(--danger);font-weight:700;font-size:0.88rem;">Incorrect Guesses:<br>${g.wrongLetters.join(", ") || "None yet"}</div>
            </div>
            <div class="sub-card" style="flex:1;">
              <div class="section-label" style="text-align:left;color:var(--accent2);margin-bottom:6px;">Progress Statistics</div>
              <div class="stat-line"><span style="color:var(--muted);">Games Played</span><strong>${stats.games_played}</strong></div>
              <div class="stat-line"><span style="color:var(--muted);">Win Rate</span><strong>${stats.win_rate}%</strong></div>
              <div class="stat-line"><span style="color:var(--muted);">Your Wins</span><strong>${stats.games_won}</strong></div>
              <div class="stat-line"><span style="color:var(--muted);">Best Round</span><strong>${stats.best_score}</strong></div>
              <div class="stat-line"><span style="color:var(--muted);">Total Score</span><strong>${stats.total_score}</strong></div>
              <div class="stat-line"><span style="color:var(--muted);">Current Streak</span><strong>${stats.current_streak}</strong></div>
            </div>
          </div>
        </div>`;

      document.querySelectorAll(".keycap").forEach((b) => {
        b.onclick = () => guessLetter(b.dataset.key);
      });
      document.getElementById("h1").onclick = () => useHint(1);
      document.getElementById("h2").onclick = () => useHint(2);
      document.getElementById("h3").onclick = () => useHint(3);
      document.getElementById("g-sound").onclick = () => {
        state.settings.soundEnabled = !state.settings.soundEnabled;
        saveSettings(state.settings);
        render();
      };
      const saveBtn = document.getElementById("g-save");
      if (saveBtn) {
        saveBtn.onclick = () => {
          safeSet(STORAGE_SAVE, JSON.stringify(g));
          state.game = null;
          state.screen = "home";
          render();
        };
      }
      document.getElementById("g-quit").onclick = () => {
        state.game = null;
        state.screen = "home";
        render();
      };
      g.lastTickMs = performance.now();
      state.timerId = setInterval(tickGame, 200);
      return;
    }

    if (state.screen === "result" && state.lastResult) {
      const { game: g, summary } = state.lastResult;
      const won = g.status === "won";
      const stars = won ? (g.wrongLetters.length === 0 ? 3 : g.wrongLetters.length <= 2 ? 2 : 1) : 0;
      const starsHtml = [0, 1, 2].map((i) => `<span style="color:${i < stars ? "var(--warning)" : "#64748b"};">★</span>`).join("");
      const unlockedHtml = summary.newlyUnlocked.length
        ? `<div class="sub-card" style="width:100%;border-color:var(--warning);color:var(--warning);font-weight:700;">🎉 Achievement Unlocked: ${summary.newlyUnlocked.map((a) => `${a.icon} ${escapeHtml(a.name)}`).join(", ")}</div>`
        : "";
      root.innerHTML = `
        <div class="glass-card result-card" style="border-color:${won ? "var(--accent)" : "var(--danger)"};">
          <div class="stars-row">${starsHtml}</div>
          <img src="assets/${won ? "win.png" : "gameover.png"}" style="width:82px;height:82px;" alt="Result" />
          <h1 class="gradient-title" style="font-size:2.1rem;">${won ? "VICTORY" : g.status === "lost_time" ? "TIME'S UP" : "GAME OVER"}</h1>
          <div style="font-weight:700;font-size:1.05rem;">Correct Word: ${escapeHtml(g.word)} • Category: ${escapeHtml(g.wordEntry.category)} • Mode: ${escapeHtml(g.mode)}</div>
          <div class="sub-card cards-2" style="width:100%;text-align:left;">
            <div>
              <div class="stat-line"><span style="color:var(--muted);">★ Final Score</span><strong style="color:var(--warning);">${summary.finalScore} pts</strong></div>
              <div class="stat-line"><span style="color:var(--muted);">⏱ Time Taken</span><strong style="color:var(--accent);">${g.elapsedSeconds.toFixed(1)}s</strong></div>
              <div class="stat-line"><span style="color:var(--muted);">✔ Correct Letters</span><strong style="color:var(--success);">+${g.breakdown.correct} pts</strong></div>
              <div class="stat-line"><span style="color:var(--muted);">🏆 Completion + Perfect</span><strong style="color:var(--success);">+${g.breakdown.complete + g.breakdown.perfect} pts</strong></div>
            </div>
            <div>
              <div class="stat-line"><span style="color:var(--muted);">Best Round Score</span><strong style="color:var(--accent);">${summary.bestScore} pts</strong></div>
              <div class="stat-line"><span style="color:var(--muted);">Profile Total Score</span><strong>${summary.totalScore} pts</strong></div>
              <div class="stat-line"><span style="color:var(--muted);">Hint Penalties</span><strong style="color:var(--warning);">${g.breakdown.hints} pts</strong></div>
              <div class="stat-line"><span style="color:var(--muted);">Mistake Penalties</span><strong style="color:var(--danger);">${g.breakdown.mistakes} pts</strong></div>
            </div>
          </div>
          ${unlockedHtml}
          <div class="row-group" style="justify-content:center;margin-top:6px;">
            <button class="btn btn-cyan" id="r-again">🔁 PLAY AGAIN</button>
            <button class="btn btn-primary" id="r-home">🏠 MAIN MENU</button>
            <button class="btn btn-secondary" id="r-cat">🗂 Category</button>
            <button class="btn btn-secondary" id="r-lb">🏆 Leaderboard</button>
          </div>
        </div>`;
      document.getElementById("r-again").onclick = () => {
        state.game = createGame({ playerName: pname, mode: state.selectedMode, category: state.selectedCategory });
        state.screen = "game";
        render();
      };
      document.getElementById("r-home").onclick = () => { state.screen = "home"; render(); };
      document.getElementById("r-cat").onclick = () => { state.screen = "category"; render(); };
      document.getElementById("r-lb").onclick = () => { state.screen = "leaderboard"; render(); };
      return;
    }

    if (state.screen === "category") {
      const cats = ["Random", ...DATA.categories];
      root.innerHTML = `
        <div class="glass-card">
          <div class="top-bar" style="padding:0 0 14px;">
            <h2 style="color:var(--accent);">🗂 SELECT WORD CATEGORY</h2>
            <button class="btn btn-secondary" id="back-home">← Back to Home</button>
          </div>
          <div class="cards-3">
            ${cats
              .map((cat) => {
                const active = state.selectedCategory === cat;
                const count = cat === "Random" ? DATA.words.length : DATA.words.filter((w) => w.category === cat).length;
                return `<div class="sub-card" style="${active ? "border:2px solid var(--accent);" : ""}">
                  <h3>${CATEGORY_ICONS[cat] || "📁"} ${cat}</h3>
                  <p style="color:var(--muted);font-size:0.88rem;margin:6px 0 12px;">${cat === "Random" ? "Draws randomly across all 6 categories" : `${count} curated words across Easy / Medium / Hard`}</p>
                  <button class="btn ${active ? "btn-cyan" : "btn-secondary"} pick-cat" data-cat="${cat}">${active ? "✓ Selected" : `Choose ${cat}`}</button>
                </div>`;
              })
              .join("")}
          </div>
        </div>`;
      document.getElementById("back-home").onclick = () => { state.screen = "home"; render(); };
      document.querySelectorAll(".pick-cat").forEach((b) => {
        b.onclick = () => {
          state.selectedCategory = b.dataset.cat;
          if (state.selectedMode === "Challenge" && state.selectedCategory !== "Random") state.selectedMode = "Medium";
          state.screen = "home";
          render();
        };
      });
      return;
    }

    if (state.screen === "difficulty") {
      root.innerHTML = `
        <div class="glass-card">
          <div class="top-bar" style="padding:0 0 14px;">
            <h2 style="color:var(--accent);">⚡ SELECT DIFFICULTY LEVEL</h2>
            <button class="btn btn-secondary" id="back-home">← Back to Home</button>
          </div>
          <div class="cards-2">
            ${Object.entries(DATA.modeConfig)
              .map(([modeName, cfg]) => {
                const active = state.selectedMode === modeName;
                return `<div class="sub-card" style="${active ? "border:2px solid var(--accent);" : ""}">
                  <h3>${modeName.toUpperCase()} MODE</h3>
                  <p style="color:var(--accent);font-weight:700;margin:6px 0;">${escapeHtml(cfg.label)}</p>
                  <p style="color:var(--muted);font-size:0.9rem;margin-bottom:14px;">${escapeHtml(cfg.description)}</p>
                  <button class="btn ${active ? "btn-primary" : "btn-cyan"} pick-mode" data-mode="${modeName}">${active ? "✓ Active Mode" : `Select ${modeName}`}</button>
                </div>`;
              })
              .join("")}
          </div>
        </div>`;
      document.getElementById("back-home").onclick = () => { state.screen = "home"; render(); };
      document.querySelectorAll(".pick-mode").forEach((b) => {
        b.onclick = () => {
          state.selectedMode = b.dataset.mode;
          if (state.selectedMode === "Challenge") state.selectedCategory = "Random";
          state.screen = "home";
          render();
        };
      });
      return;
    }

    if (state.screen === "leaderboard") {
      const players = Object.entries(loadPlayers()).map(([k, p]) => enrichStats(normalizeProfile(p, k)));
      players.sort((a, b) => b[state.lbSort] - a[state.lbSort] || b.best_score - a.best_score);
      const shown = state.lbLimit ? players.slice(0, state.lbLimit) : players;
      root.innerHTML = `
        <div class="glass-card">
          <div class="top-bar" style="padding:0 0 14px;">
            <h2 style="color:var(--warning);">🏆 ${state.lbLimit === 5 ? "TOP 5" : "ALL PLAYERS"} LEADERBOARD</h2>
            <div class="row-group">
              <button class="btn btn-secondary" id="lb-cap">${state.lbLimit === 5 ? "Show All" : "Show Top 5"}</button>
              <button class="btn btn-cyan" id="lb-sort">${state.lbSort === "total_score" ? "Sort: Best Round" : "Sort: Total Score"}</button>
              <button class="btn btn-secondary" id="back-home">← Back to Home</button>
            </div>
          </div>
          ${shown.length ? `<table class="lb-table"><thead><tr><th>Rank</th><th>Player</th><th>Total Score</th><th>Best Round</th><th>Wins</th><th>Win Rate</th></tr></thead><tbody>
            ${shown.map((p, idx) => `<tr style="${p.name.toLowerCase() === pname.toLowerCase() ? "color:var(--accent);font-weight:700;" : ""}"><td>${idx === 0 ? "🥇 1" : idx === 1 ? "🥈 2" : idx === 2 ? "🥉 3" : idx + 1}</td><td>${escapeHtml(p.name)}</td><td>${p.total_score}</td><td>${p.best_score}</td><td>${p.games_won}/${p.games_played}</td><td>${p.win_rate}%</td></tr>`).join("")}
          </tbody></table>` : `<p style="color:var(--muted);padding:20px 0;">No scores recorded yet. Play a game to claim #1!</p>`}
        </div>`;
      document.getElementById("back-home").onclick = () => { state.screen = "home"; render(); };
      document.getElementById("lb-cap").onclick = () => { state.lbLimit = state.lbLimit === 5 ? null : 5; render(); };
      document.getElementById("lb-sort").onclick = () => { state.lbSort = state.lbSort === "total_score" ? "best_score" : "total_score"; render(); };
      return;
    }

    if (state.screen === "achievements") {
      root.innerHTML = `
        <div class="glass-card">
          <div class="top-bar" style="padding:0 0 14px;">
            <h2 style="color:var(--accent);">🎖 ACHIEVEMENTS (${stats.achievements.length}/${DATA.achievements.length} Unlocked)</h2>
            <button class="btn btn-secondary" id="back-home">← Back to Home</button>
          </div>
          <div class="cards-2">
            ${DATA.achievements
              .map((a) => {
                const ok = stats.achievements.includes(a.id);
                return `<div class="sub-card" style="${ok ? "border:2px solid var(--success);" : "opacity:0.75;"}">
                  <div class="stat-line"><strong>${a.icon} ${escapeHtml(a.name)}</strong><span style="color:${ok ? "var(--success)" : "var(--muted)"};font-weight:700;font-size:0.84rem;">${ok ? "UNLOCKED ✓" : "LOCKED 🔒"}</span></div>
                  <p style="color:var(--muted);font-size:0.9rem;margin-top:4px;">${escapeHtml(a.description)}</p>
                </div>`;
              })
              .join("")}
          </div>
        </div>`;
      document.getElementById("back-home").onclick = () => { state.screen = "home"; render(); };
      return;
    }

    if (state.screen === "stats") {
      const items = [
        ["Total Score", stats.total_score, "var(--success)"],
        ["Best Round", stats.best_score, "var(--accent)"],
        ["Games Played", stats.games_played, "var(--text)"],
        ["Games Won", stats.games_won, "var(--success)"],
        ["Win Rate", `${stats.win_rate}%`, "var(--accent)"],
        ["Letter Accuracy", `${stats.accuracy}%`, "var(--warning)"],
        ["Current Streak", stats.current_streak, "var(--accent2)"],
        ["Best Streak", stats.best_streak, "var(--accent2)"],
        ["Fastest Win", stats.fastest_win !== null ? `${stats.fastest_win}s` : "—", "var(--warning)"],
      ];
      root.innerHTML = `
        <div class="glass-card">
          <div class="top-bar" style="padding:0 0 14px;">
            <h2 style="color:var(--accent);">📊 PERFORMANCE STATS — ${escapeHtml(pname.toUpperCase())}</h2>
            <button class="btn btn-secondary" id="back-home">← Back to Home</button>
          </div>
          <div class="cards-3">
            ${items.map(([k, v, c]) => `<div class="sub-card"><div style="color:var(--muted);font-size:0.86rem;font-weight:700;">${k}</div><div style="font-size:1.65rem;font-weight:800;color:${c};margin-top:4px;">${v}</div></div>`).join("")}
          </div>
        </div>`;
      document.getElementById("back-home").onclick = () => { state.screen = "home"; render(); };
      return;
    }

    if (state.screen === "settings") {
      root.innerHTML = `
        <div class="glass-card" style="width:min(680px,100%);margin:0 auto;">
          <div class="top-bar" style="padding:0 0 14px;">
            <h2 style="color:var(--accent2);">⚙ GAME SETTINGS</h2>
            <button class="btn btn-secondary" id="back-home">← Back to Home</button>
          </div>
          <div class="cards-2">
            <div class="sub-card">
              <h3 style="margin-bottom:10px;">Appearance & Audio</h3>
              <label style="display:block;margin-bottom:8px;"><input type="radio" name="s-theme" value="dark" ${state.settings.theme === "dark" ? "checked" : ""}/> 🌙 Neon Dark Gaming</label>
              <label style="display:block;margin-bottom:14px;"><input type="radio" name="s-theme" value="light" ${state.settings.theme === "light" ? "checked" : ""}/> ☀️ Clean Light Mode</label>
              <label style="display:block;font-weight:700;"><input type="checkbox" id="s-sound" ${state.settings.soundEnabled ? "checked" : ""}/> 🔊 Sound Effects</label>
            </div>
            <div class="sub-card">
              <h3 style="margin-bottom:10px;">Defaults</h3>
              <label style="display:block;margin-bottom:6px;font-size:0.88rem;color:var(--muted);">Difficulty</label>
              <select id="s-mode" class="text-input" style="margin-bottom:12px;">
                ${Object.keys(DATA.modeConfig).map((m) => `<option value="${m}" ${state.selectedMode === m ? "selected" : ""}>${m}</option>`).join("")}
              </select>
              <label style="display:block;margin-bottom:6px;font-size:0.88rem;color:var(--muted);">Category</label>
              <select id="s-cat" class="text-input">
                ${["Random", ...DATA.categories].map((c) => `<option value="${c}" ${state.selectedCategory === c ? "selected" : ""}>${c}</option>`).join("")}
              </select>
            </div>
          </div>
          <div style="text-align:center;margin-top:16px;">
            <button class="btn btn-primary" id="save-cfg">✓ Save Settings</button>
          </div>
        </div>`;
      document.getElementById("back-home").onclick = () => { state.screen = "home"; render(); };
      document.getElementById("save-cfg").onclick = () => {
        state.settings.theme = document.querySelector('input[name="s-theme"]:checked').value;
        state.settings.soundEnabled = document.getElementById("s-sound").checked;
        state.settings.defaultMode = document.getElementById("s-mode").value;
        state.settings.defaultCategory = state.settings.defaultMode === "Challenge" ? "Random" : document.getElementById("s-cat").value;
        state.selectedMode = state.settings.defaultMode;
        state.selectedCategory = state.settings.defaultCategory;
        document.documentElement.setAttribute("data-theme", state.settings.theme);
        saveSettings(state.settings);
        state.screen = "home";
        render();
      };
      return;
    }

    if (state.screen === "howto") {
      root.innerHTML = `
        <div class="glass-card">
          <div class="top-bar" style="padding:0 0 14px;">
            <h2 style="color:var(--accent);">📖 HOW TO PLAY & SCORING RULES</h2>
            <button class="btn btn-secondary" id="back-home">← Back to Home</button>
          </div>
          <div class="cards-2">
            <div class="sub-card">
              <h3 style="color:var(--accent);margin-bottom:8px;">Game Modes & Hints</h3>
              <p style="line-height:1.6;font-size:0.94rem;">
                • Guess the secret word before running out of 6 lives or timer seconds.<br>
                • Easy: 60s | Medium: 45s | Hard: 30s | Challenge: 20s random categories.<br>
                • 3 Hint types (-20 pts each): Clue description, Reveal random letter, Reveal category.
              </p>
            </div>
            <div class="sub-card">
              <h3 style="color:var(--success);margin-bottom:8px;">Scoring System</h3>
              <p style="line-height:1.6;font-size:0.94rem;">
                • Correct letter: +10 pts<br>
                • Complete the word: +50 pts<br>
                • Complete with 0 mistakes: +100 bonus<br>
                • Use a hint: -20 pts | Incorrect guess: -5 pts
              </p>
            </div>
          </div>
        </div>`;
      document.getElementById("back-home").onclick = () => { state.screen = "home"; render(); };
      return;
    }

    if (state.screen === "mp_setup") {
      root.innerHTML = `
        <div class="glass-card" style="width:min(720px,100%);margin:0 auto;">
          <div class="top-bar" style="padding:0 0 14px;">
            <h2 style="color:var(--accent2);">⚔️ 2-PLAYER MULTIPLAYER ARENA</h2>
            <button class="btn btn-secondary" id="back-home">← Back to Home</button>
          </div>
          <form id="mp-setup-form" novalidate>
            <div class="cards-2" style="margin-bottom:14px;">
              <div><label for="mp-p1" style="font-size:0.88rem;color:var(--muted);">Player 1 Name</label><input id="mp-p1" type="text" class="text-input" value="${escapeHtml(pname)}" maxlength="24" /></div>
              <div><label for="mp-p2" style="font-size:0.88rem;color:var(--muted);">Player 2 Name</label><input id="mp-p2" type="text" class="text-input" value="Player 2" maxlength="24" /></div>
            </div>
            <div class="sub-card" style="margin-bottom:10px;">
              <label style="display:block;margin-bottom:6px;"><input type="radio" name="mp-style" value="secret" checked /> Secret Word Duel (2 rounds — set hidden words for each other)</label>
              <label style="display:block;"><input type="radio" name="mp-style" value="random" /> Random Word Duel (4 rounds — alternating random words)</label>
            </div>
            <div id="mp-setup-err" class="form-error" style="margin-bottom:8px;"></div>
            <button type="submit" class="btn btn-primary" id="mp-go" style="width:100%;">START 2-PLAYER MATCH →</button>
          </form>
        </div>`;
      document.getElementById("back-home").onclick = () => { state.screen = "home"; render(); };
      document.getElementById("mp-setup-form").onsubmit = (e) => {
        e.preventDefault();
        const p1 = document.getElementById("mp-p1").value.trim() || "Player 1";
        const p2 = document.getElementById("mp-p2").value.trim() || "Player 2";
        if (p1.toLowerCase() === p2.toLowerCase()) {
          document.getElementById("mp-setup-err").textContent = "Please use two distinct player names.";
          return;
        }
        const style = document.querySelector('input[name="mp-style"]:checked').value;
        state.multiplayer = {
          players: [p1, p2],
          scores: { [p1]: 0, [p2]: 0 },
          wins: { [p1]: 0, [p2]: 0 },
          style,
          turnIndex: 0,
          totalTurns: style === "secret" ? 2 : 4,
        };
        state.screen = "mp_handoff";
        render();
      };
      return;
    }

    if (state.screen === "mp_handoff" && state.multiplayer) {
      const mp = state.multiplayer;
      if (mp.turnIndex >= mp.totalTurns) {
        state.screen = "mp_final";
        render();
        return;
      }
      const guesser = mp.players[mp.turnIndex % 2];
      const setter = mp.players[(mp.turnIndex + 1) % 2];
      root.innerHTML = `
        <div class="glass-card" style="width:min(640px,100%);margin:0 auto;text-align:center;">
          <div class="section-label">Round ${mp.turnIndex + 1} of ${mp.totalTurns}</div>
          <form id="mp-turn-form" novalidate>
          ${mp.style === "secret"
            ? `<h2 style="color:var(--accent2);margin:10px 0 14px;">${escapeHtml(setter)}, set a secret word for ${escapeHtml(guesser)}!</h2>
               <input id="sec-word" type="password" class="text-input" placeholder="Secret word (3-16 English letters)" style="margin-bottom:10px;" maxlength="16" />
               <input id="sec-clue" type="text" class="text-input" placeholder="Optional clue (for Hint 1)" style="margin-bottom:8px;" maxlength="120" />
               <div id="mp-turn-err" class="form-error" style="margin-bottom:8px;"></div>
               <button type="submit" class="btn btn-cyan" id="mp-start-turn">HAND TO ${escapeHtml(guesser.toUpperCase())} & START →</button>`
            : `<h2 style="color:var(--accent);margin:14px 0;">Up Next: ${escapeHtml(guesser.toUpperCase())}</h2>
               <button type="submit" class="btn btn-cyan" id="mp-start-turn">START ${escapeHtml(guesser.toUpperCase())}'S TURN →</button>`}
          </form>
        </div>`;
      document.getElementById("mp-turn-form").onsubmit = (e) => {
        e.preventDefault();
        let entry = null;
        if (mp.style === "secret") {
          const raw = document.getElementById("sec-word").value.trim().toUpperCase();
          if (!/^[A-Z]{3,16}$/.test(raw)) {
            document.getElementById("mp-turn-err").textContent = "Secret word must be 3 to 16 English letters (A-Z).";
            document.getElementById("sec-word").focus();
            return;
          }
          const clue = document.getElementById("sec-clue").value.trim() || `Custom word chosen by ${setter}.`;
          entry = { word: raw, category: "Custom Duel", difficulty: "Medium", description: clue };
        }
        state.game = createGame({ playerName: guesser, mode: "Medium", category: "Random", wordEntry: entry, isMultiplayer: true });
        state.screen = "game";
        render();
      };
      return;
    }

    if (state.screen === "mp_turn_end" && state.multiplayer && state.lastResult) {
      const mp = state.multiplayer;
      const g = state.lastResult.game;
      const [p1, p2] = mp.players;
      root.innerHTML = `
        <div class="glass-card result-card">
          <img src="assets/${g.status === "won" ? "win.png" : "gameover.png"}" style="width:76px;height:76px;" alt="Turn" />
          <h2 style="color:${g.status === "won" ? "var(--success)" : "var(--danger)"};">${escapeHtml(g.playerName)} ${g.status === "won" ? "SOLVED IT!" : "MISSED!"}</h2>
          <p>Word: <strong>${escapeHtml(g.word)}</strong> • Round Score: <strong>${state.lastResult.roundScore} pts</strong></p>
          <div class="sub-card" style="width:100%;font-weight:700;color:var(--accent);">
            ${escapeHtml(p1)}: ${mp.scores[p1]} pts (${mp.wins[p1]}W) &nbsp;|&nbsp; ${escapeHtml(p2)}: ${mp.scores[p2]} pts (${mp.wins[p2]}W)
          </div>
          <button class="btn btn-primary" id="mp-next">${mp.turnIndex < mp.totalTurns ? "NEXT TURN →" : "VIEW FINAL WINNER →"}</button>
        </div>`;
      document.getElementById("mp-next").onclick = () => {
        state.screen = mp.turnIndex < mp.totalTurns ? "mp_handoff" : "mp_final";
        render();
      };
      return;
    }

    if (state.screen === "mp_final" && state.multiplayer) {
      const mp = state.multiplayer;
      const [p1, p2] = mp.players;
      const s1 = mp.scores[p1];
      const s2 = mp.scores[p2];
      const banner = s1 > s2 ? `🏆 ${p1.toUpperCase()} WINS!` : s2 > s1 ? `🏆 ${p2.toUpperCase()} WINS!` : "🤝 IT'S A TIE!";
      root.innerHTML = `
        <div class="glass-card result-card">
          <img src="assets/win.png" style="width:86px;height:86px;" alt="Winner" />
          <h1 class="gradient-title" style="font-size:2rem;">${escapeHtml(banner)}</h1>
          <div class="sub-card" style="width:100%;">
            <div class="stat-line"><strong>${escapeHtml(p1)}</strong><strong style="color:var(--success);">${s1} pts (${mp.wins[p1]} wins)</strong></div>
            <div class="stat-line"><strong>${escapeHtml(p2)}</strong><strong style="color:var(--success);">${s2} pts (${mp.wins[p2]} wins)</strong></div>
          </div>
          <div class="row-group">
            <button class="btn btn-purple" id="mp-rematch">Rematch</button>
            <button class="btn btn-cyan" id="mp-home">Main Menu</button>
          </div>
        </div>`;
      document.getElementById("mp-rematch").onclick = () => { state.screen = "mp_setup"; render(); };
      document.getElementById("mp-home").onclick = () => { state.screen = "home"; render(); };
    }
  }

  window.addEventListener("keydown", (e) => {
    const tag = e.target && e.target.tagName;
    if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
    if (state.screen !== "game" || !state.game || state.game.status !== "playing") return;
    if (/^[a-zA-Z]$/.test(e.key) && !e.ctrlKey && !e.metaKey && !e.altKey) {
      guessLetter(e.key);
    }
  });

  render();
})();
