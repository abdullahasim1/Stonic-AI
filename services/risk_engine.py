"""
Risk Tier Engine — Safe Autonomous System Control
==================================================
Every tool call passes through a 3-tier risk gate before execution:

  🟢 SAFE     → auto-execute (read-only: list, read, screenshot, open app)
  🟡 CAUTIOUS → require confirmation (write, delete, send, shell commands)
  🔴 BLOCKED  → hard-blocked (shutdown, rm -rf, mkfs, dd, fork bombs)

The confirm step is interactive: Stonic ASKS the user ("Jaan, ye file delete
karun?") via text/voice and waits for a yes/no. Pending confirmations can be
approved by voice phrases ("haan", "kar do") or cancelled ("nahi", "ruko").
"""

import re
import time
import uuid
from enum import Enum
from typing import Any, Dict, Optional

from services.config import config


class RiskTier(str, Enum):
    SAFE = "safe"
    CAUTIOUS = "cautious"
    BLOCKED = "blocked"


def _phrase_matches(phrase: str, text: str) -> bool:
    """Whole-word / whole-phrase match (scan finding N6).

    Substring matching let "looking" approve via "ok" and "know"/"not"
    cancel via "no". A phrase only matches when it appears in the text
    bounded by non-word characters (or string edges); multi-word phrases
    ("kar do", "mat karo") must appear as a whole phrase.
    """
    phrase = (phrase or "").strip().lower()
    if not phrase:
        return False
    pattern = r"(?<!\w)" + re.escape(phrase) + r"(?!\w)"
    return re.search(pattern, text) is not None


class RiskTierEngine:
    """3-tier safety gate for all system-control actions."""

    # Risk level presets — user-selectable via API/UI
    RISK_LEVELS = {
        "conservative": {
            "description": "Confirm before ALL write/destructive actions",
            "confirm_safe_writes": True,   # even writes/opens ask
        },
        "balanced": {
            "description": "Auto-execute safe reads/opens; confirm writes",
            "confirm_safe_writes": False,
        },
        "fearless": {
            "description": "Auto-execute everything except hard-blocked",
            "confirm_safe_writes": False,
            "auto_confirm_cautious": True,
        },
    }

    def __init__(self):
        self._pending: Dict[str, Dict[str, Any]] = {}
        self._pending_ttl = 120  # seconds a confirmation stays valid
        self._risk_level = "balanced"
        self._load_risk_level()

    def _load_risk_level(self):
        """Load persisted risk level from data/risk_level.json."""
        import json as _json
        from pathlib import Path as _Path
        try:
            p = _Path(__file__).parent.parent / "data" / "risk_level.json"
            if p.exists():
                lvl = _json.loads(p.read_text()).get("level", "balanced")
                if lvl in self.RISK_LEVELS:
                    self._risk_level = lvl
        except Exception:
            pass

    def _save_risk_level(self):
        import json as _json
        from pathlib import Path as _Path
        try:
            p = _Path(__file__).parent.parent / "data" / "risk_level.json"
            p.parent.mkdir(exist_ok=True)
            p.write_text(_json.dumps({"level": self._risk_level}, indent=2))
        except Exception:
            pass

    def get_risk_level(self) -> Dict[str, Any]:
        """Current risk level + description."""
        return {
            "level": self._risk_level,
            **self.RISK_LEVELS.get(self._risk_level, self.RISK_LEVELS["balanced"]),
        }

    def set_risk_level(self, level: str) -> Dict[str, Any]:
        """Set risk level: conservative | balanced | fearless."""
        level = (level or "").lower().strip()
        if level not in self.RISK_LEVELS:
            return {"success": False, "error": f"Invalid level '{level}'. Use: {list(self.RISK_LEVELS)}"}
        self._risk_level = level
        self._save_risk_level()
        # Fearless clears any pending confirmation
        if level == "fearless":
            self.clear_pending()
        return {"success": True, **self.get_risk_level()}

    # ==========================================================================
    # Classification
    # ==========================================================================

    def classify(self, tool_name: str, args: Optional[Dict[str, Any]] = None) -> RiskTier:
        """Classify a tool call into a risk tier."""
        args = args or {}
        name = (tool_name or "").lower()

        # 1. Hard-blocked — pattern anywhere in name or args (shell commands!)
        blocked = [p.lower() for p in config.risk_tiers.BLOCKED_PATTERNS]
        arg_text = " ".join(str(v) for v in args.values()).lower()
        for pattern in blocked:
            if pattern in name or pattern in arg_text:
                return RiskTier.BLOCKED

        # 2. Cautious — write/destructive/send patterns
        cautious = [p.lower() for p in config.risk_tiers.CAUTIOUS_PATTERNS]
        for pattern in cautious:
            if pattern in name:
                return RiskTier.CAUTIOUS

        # 3. Safe — read-only patterns
        safe = [p.lower() for p in config.risk_tiers.SAFE_PATTERNS]
        for pattern in safe:
            if pattern in name:
                return RiskTier.SAFE

        # Unknown tool → cautious by default (better safe than sorry)
        return RiskTier.CAUTIOUS

    # ==========================================================================
    # Gate decision (used by orchestrator)
    # ==========================================================================

    def gate(self, tool_name: str, args: Optional[Dict[str, Any]] = None) -> str:
        """Return 'allow' | 'confirm' | 'block' for a tool call."""
        tier = self.classify(tool_name, args)
        if tier == RiskTier.BLOCKED:
            return "block"
        if tier == RiskTier.SAFE:
            return "allow"

        # Cautious tier — risk level decides behavior
        preset = self.RISK_LEVELS.get(self._risk_level, self.RISK_LEVELS["balanced"])
        if preset.get("auto_confirm_cautious"):
            return "allow"  # fearless mode
        return "confirm"

    def confirmation_question(self, tool_name: str, args: Dict[str, Any]) -> str:
        """
        Generate the warm Stonic-style confirmation question.

        Safety-critical structure: the DATA (path, command, target) is
        deterministically templated so it can never be softened by any
        generation layer. Only the surrounding warmth may adapt.
        """
        name = tool_name.lower()
        args = args or {}

        # ── Data part: fixed, safety-critical (never generated) ────────────
        if "delete_folder" in name:
            data_part = f"SAARI files ke saath delete: {args.get('path', 'ye folder')} — ye WAPAS NAHI AAYEGI. Confirm?"
        elif "delete_file" in name:
            data_part = f"Delete: {args.get('path', 'ye file')}. Confirm?"
        elif "run_shell_command" in name:
            cmd = args.get("cmd", "ye command")
            data_part = f"Shell command: `{cmd}`. Chalaun?"
        elif "kill_process" in name:
            target = args.get("name") or args.get("pid") or "ye process"
            data_part = f"Process band: {target}. Confirm?"
        elif "send_whatsapp" in name or "send_email" in name:
            data_part = "Ye message bhejna hai. Confirm?"
        elif "write_file" in name:
            data_part = f"File likhna: {args.get('path', 'ye file')}. Confirm?"
        elif "set_volume" in name:
            data_part = f"Volume: {args.get('percent', '')}%. Theek hai?"
        elif "unlock_phone" in name:
            data_part = "Phone unlock karna hai. Confirm?"
        else:
            data_part = f"Action: {tool_name}. Confirm?"

        # ── Warmth part: pure LLM (no static, no adaptive retrieval) ────────
        warmth = ""
        try:
            from services.reply_engine import reply_engine
            warmth = reply_engine.generate_sync(
                situation="confirmation_greeting",
                context=tool_name,
                emotion="calm",
            )
        except Exception:
            pass

        # No warmth generated → plain data question (safe, still fine)
        if not warmth or len(warmth.strip()) < 3:
            return data_part
        return f"{warmth.strip()} {data_part}"

    # ==========================================================================
    # Pending confirmations (voice/text approval flow)
    # ==========================================================================

    def create_pending(self, tool_name: str, args: Dict[str, Any]) -> Dict[str, Any]:
        """Create a pending confirmation and return its details."""
        confirmation_id = str(uuid.uuid4())[:8]
        pending = {
            "id": confirmation_id,
            "tool": tool_name,
            "args": args,
            "question": self.confirmation_question(tool_name, args),
            "created_at": time.time(),
        }
        # Only one pending at a time — new one replaces old
        self._pending = {confirmation_id: pending}
        return pending

    def get_pending(self) -> Optional[Dict[str, Any]]:
        """Get the active pending confirmation (auto-expires after TTL)."""
        now = time.time()
        expired = [
            cid for cid, p in self._pending.items()
            if now - p["created_at"] > self._pending_ttl
        ]
        for cid in expired:
            self._pending.pop(cid, None)
        if not self._pending:
            return None
        return next(iter(self._pending.values()))

    def resolve_pending(self, spoken_text: str) -> Optional[Dict[str, Any]]:
        """
        Resolve the active pending confirmation from user speech/text.
        Returns {"approved": bool, "tool": ..., "args": ...} or None if no pending.
        """
        pending = self.get_pending()
        if not pending:
            return None

        text = (spoken_text or "").strip().lower()
        confirm_phrases = [p.lower() for p in config.risk_tiers.VOICE_CONFIRM_PHRASES]
        cancel_phrases = [p.lower() for p in config.risk_tiers.VOICE_CANCEL_PHRASES]

        # Whole-word/phrase matching (N6): "looking" must not approve via
        # "ok", and "know"/"not"/"another" must not cancel via "no".
        # Cancel phrases win — safety first
        for phrase in cancel_phrases:
            if _phrase_matches(phrase, text):
                self._pending.pop(pending["id"], None)
                return {"approved": False, **{k: pending[k] for k in ("tool", "args")}}

        for phrase in confirm_phrases:
            if _phrase_matches(phrase, text):
                self._pending.pop(pending["id"], None)
                return {"approved": True, **{k: pending[k] for k in ("tool", "args")}}

        return None  # ambiguous — keep waiting

    def clear_pending(self):
        self._pending = {}

    # ==========================================================================
    # Status / stats
    # ==========================================================================

    def get_status(self) -> Dict[str, Any]:
        pending = self.get_pending()
        return {
            "pending": pending,
            "rules": {
                "safe_patterns": len(config.risk_tiers.SAFE_PATTERNS),
                "cautious_patterns": len(config.risk_tiers.CAUTIOUS_PATTERNS),
                "blocked_patterns": len(config.risk_tiers.BLOCKED_PATTERNS),
            },
        }


# Global singleton
risk_engine = RiskTierEngine()
