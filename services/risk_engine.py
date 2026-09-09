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

import time
import uuid
from enum import Enum
from typing import Any, Dict, List, Optional

from services.config import config


class RiskTier(str, Enum):
    SAFE = "safe"
    CAUTIOUS = "cautious"
    BLOCKED = "blocked"


class RiskTierEngine:
    """3-tier safety gate for all system-control actions."""

    def __init__(self):
        self._pending: Dict[str, Dict[str, Any]] = {}
        self._pending_ttl = 120  # seconds a confirmation stays valid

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
        return "confirm"

    def confirmation_question(self, tool_name: str, args: Dict[str, Any]) -> str:
        """Generate the warm Stonic-style confirmation question."""
        name = tool_name.lower()
        args = args or {}

        if "delete_folder" in name:
            return f"Jaan, {args.get('path', 'ye folder')} aur uski SAARI files delete karun? Ye wapas nahi aayegi!"
        if "delete_file" in name:
            return f"Jaan, {args.get('path', 'ye file')} delete karun?"
        if "run_shell_command" in name:
            cmd = args.get("cmd", args.get("payload", {}).get("cmd", "ye command") if isinstance(args.get("payload"), dict) else "ye command")
            return f"Jaan, ye shell command chalaun? `{cmd}`"
        if "kill_process" in name:
            target = args.get("name") or args.get("pid") or "ye process"
            return f"Jaan, {target} process band karun?"
        if "send_whatsapp" in name or "send_email" in name:
            return "Jaan, ye message bhej du?"
        if "write_file" in name:
            return f"Jaan, {args.get('path', 'ye file')} mein likh du?"
        if "set_volume" in name:
            return f"Volume {args.get('percent', '')} percent kar du?"
        if "unlock_phone" in name:
            return "Jaan, phone unlock karun?"
        return f"Jaan, main ye karun: {tool_name}?"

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

        # Cancel phrases win — safety first
        for phrase in cancel_phrases:
            if phrase in text:
                self._pending.pop(pending["id"], None)
                return {"approved": False, **{k: pending[k] for k in ("tool", "args")}}

        for phrase in confirm_phrases:
            if phrase in text:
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
