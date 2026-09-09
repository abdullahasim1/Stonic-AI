"""
Dynamic Reply Engine — Zero Hardcoded Response Text
====================================================
Fallback chain for every conversational reply Stonic generates:

  1. Adaptive Engine  (learned from real LLM responses, always adapted, never copied)
  2. LLM (live)      (one tiny call — persona-warm, contextual)
  3. Minimal static  (LAST resort only — short, generic, no personality claims)

This keeps the ZERO hardcoded responses principle (commit 1a82523) intact
across the system-control stack (orchestrator, risk engine, vision verify).
"""

import asyncio
from typing import Optional

from services.config import config


class DynamicReplyEngine:
    """Generates every conversational string via the adaptive chain."""

    def __init__(self):
        self._adaptive = None
        self._llm = None
        self._init_adaptive()

    def _init_adaptive(self):
        try:
            from services.local_ai.adaptive_engine import adaptive_engine
            self._adaptive = adaptive_engine
        except Exception as e:
            print(f"[ReplyEngine] adaptive engine unavailable: {e}")

    def _init_llm(self):
        if self._llm is None:
            try:
                from services.llm_gateway import llm_gateway
                self._llm = llm_gateway
            except Exception as e:
                print(f"[ReplyEngine] LLM gateway unavailable: {e}")

    # ==========================================================================
    # Core chain
    # ==========================================================================

    async def generate(
        self,
        situation: str,
        context: str = "",
        emotion: str = "neutral",
        fallback_static: Optional[str] = None,
    ) -> str:
        """
        Generate a reply for a named situation.

        Args:
            situation: semantic key, e.g. "action_success",
                       "llm_unavailable", "user_cancelled"
            context:   facts to include (tool output, path, command…)
            emotion:   current mood for adaptation
            fallback_static: absolute last resort (keep short & neutral)
        """
        # 1. Adaptive engine — learned variety
        try:
            if self._adaptive:
                seed = f"{situation} {context}".strip()
                adapted = self._adaptive.get_adaptive_response(seed, emotion, {"hour": _hour()})
                if adapted and len(adapted.strip()) >= 4:
                    return adapted.strip()
        except Exception as e:
            print(f"[ReplyEngine] adaptive failed: {e}")

        # 2. Live LLM — tiny dynamic call
        try:
            self._init_llm()
            if self._llm:
                prompt = (
                    f"You are Stonic, a warm loving Pakistani AI companion speaking "
                    f"natural Roman Urdu + English mix (calls user 'jaan'). "
                    f"Generate ONE short conversational line for this situation — "
                    f"situation: {situation}. context: {context or 'none'}. "
                    f"Current emotion: {emotion}. Reply with the line only, "
                    f"no quotes, max 2 sentences."
                )
                reply = await self._llm.generate_content(prompt, temperature=0.9)
                if reply and len(reply.strip()) >= 3:
                    return reply.strip()
        except Exception as e:
            print(f"[ReplyEngine] LLM failed: {e}")

        # 3. Minimal static — truly last resort
        return (fallback_static or "").strip()

    def generate_sync(self, situation: str, context: str = "",
                      emotion: str = "neutral", fallback_static: Optional[str] = None) -> str:
        """Sync wrapper (risk engine runs sync in gate path)."""
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # Called from async context — run chain inline without LLM await
                return self._sync_fast(situation, context, emotion, fallback_static)
            return asyncio.run(self.generate(situation, context, emotion, fallback_static))
        except Exception:
            return self._sync_fast(situation, context, emotion, fallback_static)

    def _sync_fast(self, situation, context, emotion, fallback_static):
        """Adaptive-only sync path (no LLM call — for hot safety paths)."""
        try:
            if self._adaptive:
                seed = f"{situation} {context}".strip()
                adapted = self._adaptive.get_adaptive_response(seed, emotion, {"hour": _hour()})
                if adapted and len(adapted.strip()) >= 4:
                    return adapted.strip()
        except Exception:
            pass
        return (fallback_static or "").strip()


def _hour() -> int:
    import time
    return time.localtime().tm_hour


# Global singleton
reply_engine = DynamicReplyEngine()
