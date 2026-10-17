"""
Wake-word listener — the AI's always-on ear.

Runs the desktop mic listener in a background thread. When the wake phrase is
heard, it publishes a `wake_word` event to the trigger bus and stops there —
the DECISION ENGINE decides what to do about it (typically: listen for a
command, then act or deliberately do nothing).

Env-gated for privacy: WAKE_WORD_ENABLED=1 to turn on. Default OFF — the
microphone is never opened unless the human explicitly enables it.
"""

import os
from typing import Any, Dict

WAKE_WORD_ENABLED = os.environ.get("WAKE_WORD_ENABLED", "0") == "1"
WAKE_WORD_PHRASE = os.environ.get("WAKE_WORD_PHRASE", "hey stonic").strip().lower()


class WakeWordListener:
    """Thin wrapper: mic thread in, trigger-bus events out. Decides nothing."""

    def __init__(self) -> None:
        self._bus = None
        self._voice = None
        self._running = False

    def start(self, bus) -> Dict[str, Any]:
        if not WAKE_WORD_ENABLED:
            return {"enabled": False, "reason": "WAKE_WORD_ENABLED != 1"}
        if self._running:
            return {"enabled": True, "already": True}
        try:
            from services.voice_input import VoiceInput
            self._bus = bus
            self._voice = VoiceInput()
            res = self._voice.start_desktop_listener(self._on_heard)
            if not res.get("success"):
                return {"enabled": False, "error": res.get("error")}
            self._running = True
            return {"enabled": True, "phrase": WAKE_WORD_PHRASE}
        except Exception as e:
            return {"enabled": False, "error": str(e)[:200]}

    def stop(self) -> Dict[str, Any]:
        try:
            if self._voice:
                self._voice.stop_desktop_listener()
        except Exception:
            pass
        self._running = False
        return {"enabled": False}

    def status(self) -> Dict[str, Any]:
        return {
            "enabled": WAKE_WORD_ENABLED and self._running,
            "phrase": WAKE_WORD_PHRASE,
            "configured": WAKE_WORD_ENABLED,
        }

    # ── internal ──
    def _on_heard(self, text: str) -> None:
        try:
            heard = (text or "").strip()
            if not heard:
                return
            if WAKE_WORD_PHRASE not in heard.lower():
                return
            if self._bus is not None:
                self._bus.publish({
                    "type": "wake_word",
                    "source": "wake_word",
                    "summary": f"Wake word heard: {heard[:80]}",
                    "data": {"transcript": heard},
                })
        except Exception:
            pass


# Global singleton
wake_word_listener = WakeWordListener()
