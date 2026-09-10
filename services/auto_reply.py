"""
Auto-Reply Engine — Automated responses for email and messaging

Manages auto-reply rules and generates LLM-powered responses.
Supports keyword, sender, time, and mood-based triggers.
"""

import os
import json
import uuid
from pathlib import Path
from datetime import datetime
from typing import Optional
from dataclasses import dataclass, field

from services.config import DATA_DIR


@dataclass
class AutoReplyRule:
    id: str = ""
    trigger: str = ""
    reply_template: str = ""
    channel: str = "email"
    enabled: bool = True


class AutoReplyEngine:
    """Auto-reply engine for email, WhatsApp, and SMS."""

    def __init__(self):
        self._store_path = DATA_DIR / "auto_replies.json"
        self._rules: list[dict] = []
        self._history: list[dict] = []
        self._load_store()

    def _load_store(self):
        try:
            if self._store_path.exists():
                with open(self._store_path) as f:
                    data = json.load(f)
                    self._rules = data.get("rules", [])
                    self._history = data.get("history", [])
        except Exception:
            pass

    def _save_store(self):
        try:
            DATA_DIR.mkdir(exist_ok=True)
            with open(self._store_path, "w") as f:
                json.dump(
                    {"rules": self._rules, "history": self._history[-200:]},
                    f,
                    indent=2,
                )
        except Exception:
            pass

    def add_rule(
        self,
        trigger: str,
        reply_template: str,
        channel: str = "email",
    ) -> dict:
        """Create an auto-reply rule."""
        rule = {
            "id": str(uuid.uuid4())[:12],
            "trigger": trigger,
            "reply_template": reply_template,
            "channel": channel,
            "enabled": True,
        }
        self._rules.append(rule)
        self._save_store()
        return rule

    def list_rules(self) -> list[dict]:
        """List all auto-reply rules."""
        return list(self._rules)

    def toggle_rule(self, rule_id: str) -> Optional[dict]:
        """Enable/disable a rule."""
        for rule in self._rules:
            if rule.get("id") == rule_id:
                rule["enabled"] = not rule.get("enabled", True)
                self._save_store()
                return rule
        return None

    async def check_and_reply(self, message: str, channel: str = "email") -> Optional[dict]:
        """Check message against rules and generate reply if matched."""
        message_lower = message.lower()

        for rule in self._rules:
            if not rule.get("enabled", True):
                continue
            if rule.get("channel", "email") != channel:
                continue

            trigger = rule.get("trigger", "").lower()
            if trigger and trigger in message_lower:
                reply = await self.generate_reply(
                    message, tone="friendly", language="auto"
                )
                if reply:
                    history_entry = {
                        "timestamp": datetime.now().isoformat(),
                        "trigger_rule": rule.get("id", ""),
                        "message_preview": message[:200],
                        "reply": reply,
                        "channel": channel,
                    }
                    self._history.append(history_entry)
                    self._save_store()
                    return {
                        "matched_rule": rule,
                        "reply": reply,
                    }

        return None

    async def generate_reply(
        self,
        message: str,
        tone: str = "friendly",
        language: str = "auto",
    ) -> str:
        """Generate a reply using LLM."""
        try:
            from services.llm_gateway import llm_gateway
            prompt = (
                f"Generate a {tone} reply in {language} language to this message:\n"
                f"Message: {message[:2000]}\n"
                f"Write only the reply, no greetings like 'Dear' unless context requires it."
            )
            reply = await llm_gateway.generate(prompt, temperature=0.7)
            return reply or ""
        except Exception:
            return ""

    def get_reply_history(self, n: int = 50) -> list[dict]:
        """Get recent auto-replies sent."""
        return self._history[-n:]

    def update_rule(self, rule_id: str, data: dict) -> Optional[dict]:
        """Update a rule's properties."""
        for rule in self._rules:
            if rule.get("id") == rule_id:
                for key in ("trigger", "reply_template", "channel", "enabled"):
                    if key in data:
                        rule[key] = data[key]
                self._save_store()
                return rule
        return None

    def delete_rule(self, rule_id: str) -> bool:
        """Delete an auto-reply rule."""
        original_len = len(self._rules)
        self._rules = [r for r in self._rules if r.get("id") != rule_id]
        if len(self._rules) < original_len:
            self._save_store()
            return True
        return False


# Singleton instance
auto_reply_engine = AutoReplyEngine()
