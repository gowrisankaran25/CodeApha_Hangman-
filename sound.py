"""Non-blocking sound effects helper using Windows built-in audio with safe fallbacks."""

from __future__ import annotations

import threading

try:
    import winsound  # type: ignore
except ImportError:  # pragma: no cover - non-Windows fallback
    winsound = None


class SoundManager:
    """Plays lightweight retro/arcade sound cues without blocking the UI thread."""

    _SEQUENCES: dict[str, tuple[tuple[int, int], ...]] = {
        "click": ((660, 35),),
        "correct": ((587, 65), (880, 95)),
        "wrong": ((240, 120), (170, 140)),
        "hint": ((523, 60), (659, 80)),
        "win": ((523, 90), (659, 90), (784, 110), (1046, 200)),
        "lose": ((392, 140), (349, 140), (294, 240)),
        "achievement": ((784, 80), (988, 80), (1175, 160)),
    }

    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled and (winsound is not None)
        self._lock = threading.Lock()

    def set_enabled(self, enabled: bool) -> None:
        """Enable or mute sound playback."""
        self.enabled = bool(enabled) and (winsound is not None)

    def play(self, event: str) -> None:
        """Trigger a named sound effect asynchronously."""
        if not self.enabled or winsound is None:
            return
        notes = self._SEQUENCES.get(event)
        if not notes:
            return

        def _worker() -> None:
            if not self._lock.acquire(blocking=False):
                return
            try:
                for freq, duration_ms in notes:
                    if not self.enabled:
                        break
                    winsound.Beep(freq, duration_ms)
            except RuntimeError:
                pass
            finally:
                self._lock.release()

        thread = threading.Thread(target=_worker, daemon=True)
        thread.start()
