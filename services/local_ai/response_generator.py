# =========================================================
# HUMAN-LIKE RESPONSE GENERATOR — LLM / ADAPTIVE ONLY
# =========================================================
# Every response comes from:
#   1. Adaptive engine (learned from real LLM conversations)
#   2. Live LLM (via reply_engine)
#   3. Honest marker when both are unavailable
#
# ZERO canned templates. The old RESPONSE_TEMPLATES bank is gone.
# =========================================================

import time
from typing import Dict, Optional


class HumanLikeResponseGenerator:
    """Generates natural responses — LLM/adaptive only, never canned."""

    def __init__(self):
        self.user_name = "Dost"
        self.response_history = []

    def set_user_name(self, name: str):
        """Set user's name for personalization"""
        self.user_name = name

    def generate(self, user_input: str, emotion: str, context: Dict = None) -> str:
        """Generate a human-like response — adaptive or LLM, never canned."""
        if context is None:
            context = {}
        hour = context.get("time_of_day") or time.localtime().tm_hour
        category = self._categorize_input(user_input)

        # 1. Adaptive engine — learned responses (variety, never copies)
        try:
            from services.local_ai.adaptive_engine import adaptive_engine
            adapted = adaptive_engine.get_adaptive_response(
                user_input, emotion, {"hour": hour, "category": category}
            )
            if adapted and len(adapted.strip()) >= 4:
                self._remember(adapted)
                return adapted.strip()
        except Exception:
            pass

        # 2. Live LLM — full persona context
        try:
            from services.reply_engine import reply_engine
            llm_line = reply_engine.generate_sync(
                situation=f"conversational_reply_{category}",
                context=(
                    f"user said: '{user_input[:120]}'; user name: {self.user_name}; "
                    f"emotion: {emotion}; hour: {hour}"
                ),
                emotion=emotion,
            )
            if llm_line and len(llm_line.strip()) >= 4:
                self._remember(llm_line)
                return llm_line.strip()
        except Exception:
            pass

        # 3. Both unavailable — honest marker
        return "[LLM unavailable — no learned response yet]"

    def generate_followup(self, emotion: str, was_helpful: bool = True) -> str:
        """Generate a follow-up nudge — LLM/adaptive only."""
        # 1. Adaptive
        try:
            from services.local_ai.adaptive_engine import adaptive_engine
            adapted = adaptive_engine.get_adaptive_response(
                f"followup {emotion} {'helpful' if was_helpful else 'unhelpful'}",
                emotion, {"hour": time.localtime().tm_hour},
            )
            if adapted and len(adapted.strip()) >= 4:
                return adapted.strip()
        except Exception:
            pass

        # 2. LLM
        try:
            from services.reply_engine import reply_engine
            llm_line = reply_engine.generate_sync(
                situation="followup_nudge",
                context=(
                    f"previous answer was {'helpful' if was_helpful else 'not helpful'}; "
                    f"user emotion: {emotion}"
                ),
                emotion=emotion,
            )
            if llm_line and len(llm_line.strip()) >= 4:
                return llm_line.strip()
        except Exception:
            pass

        return "[LLM unavailable — no learned response yet]"

    def learn_from_conversation(self, user_input: str, ai_response: str, feedback: str = "neutral"):
        """Feed real conversations into the adaptive engine."""
        try:
            from services.local_ai.adaptive_engine import adaptive_engine
            adaptive_engine.store_llm_response(
                user_input=user_input[:200],
                llm_response=ai_response[:400],
                emotion="neutral",
                context={"feedback": feedback, "via": "response_generator"},
            )
        except Exception:
            pass

    # ── Internal helpers ────────────────────────────────────────────────

    def _remember(self, response: str):
        """Track recent outputs for variety checks."""
        self.response_history.append(response[:100])
        if len(self.response_history) > 12:
            self.response_history = self.response_history[-12:]

    def _categorize_input(self, text: str) -> str:
        """Categorize user input (routing only — no canned text)."""
        t = text.lower()
        if any(w in t for w in ["hello", "hi", "hey", "salam", "suno", "good morning", "good night"]):
            return "greeting"
        if any(w in t for w in ["?", "kya", "kaise", "kahan", "kyun", "how", "what", "why"]):
            return "question"
        if any(w in t for w in ["thank", "shukriya", "meherbani"]):
            return "thanks"
        if any(w in t for w in ["bye", "alvida", "allah hafiz", "see you"]):
            return "farewell"
        if any(w in t for w in ["help", "madad", "mushkil", "problem", "bug", "stuck"]):
            return "help"
        if any(w in t for w in ["love", "pyaar", "jaan", "miss", "dil"]):
            return "affection"
        if any(w in t for w in ["tired", "thak", "neend", "exhausted"]):
            return "fatigue"
        if any(w in t for w in ["happy", "khush", "awesome", "great", "nice"]):
            return "positive"
        if any(w in t for w in ["sad", "udaas", "dukhi", "hurt", "cry"]):
            return "negative"
        return "general"


# Singleton instance (imported across the local_ai package)
response_generator = HumanLikeResponseGenerator()
