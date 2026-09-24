"""
Dynamic Reply Engine — Pure LLM (no fallbacks)
===============================================
Every conversational string is generated live by the LLM.

  LLM → reply
  LLM fail → returns "" (caller decides what to do — no canned text)

This is for LLM testing: no adaptive retrieval, no static last-resort.
"""

import asyncio
from typing import Optional


class DynamicReplyEngine:
    """LLM-only reply generation."""

    def __init__(self):
        self._llm = None

    def _init_llm(self):
        if self._llm is None:
            try:
                from services.llm_gateway import llm_gateway
                self._llm = llm_gateway
            except Exception as e:
                print(f"[ReplyEngine] LLM gateway unavailable: {e}")

    # ==========================================================================
    # Core
    # ==========================================================================

    async def generate(
        self,
        situation: str,
        context: str = "",
        emotion: str = "neutral",
        fallback_static: Optional[str] = None,  # ignored — kept for API compat
    ) -> str:
        """
        Generate a reply for a named situation via the LLM.
        Returns "" on any failure — never returns canned text.
        """
        self._init_llm()
        if not self._llm:
            return ""

        if situation == "confirmation_greeting":
            prompt = (
                f"You are Stonic, a warm loving Pakistani AI companion speaking "
                f"natural Roman Urdu + English mix (calls user 'jaan'). "
                f"You are about to ask the user for confirmation before doing: "
                f"'{context}'. Generate ONLY a short warm lead-in phrase "
                f"(4-8 words) that naturally precedes a confirmation question. "
                f"Do NOT assume the action happened. Do NOT ask the question "
                f"yourself. Examples of the FORM: a caring check-in or a soft "
                f"attention phrase. Reply with the phrase only."
            )
        else:
            prompt = (
                f"You are Stonic, a warm loving Pakistani AI companion speaking "
                f"natural Roman Urdu + English mix (calls user 'jaan'). "
                f"Generate ONE short conversational line for this situation — "
                f"situation: {situation}. context: {context or 'none'}. "
                f"Current emotion: {emotion}. Reply with the line only, "
                f"no quotes, max 2 sentences."
            )
        try:
            # Never hang scene/mode handlers on a dead LLM cascade.
            reply = await asyncio.wait_for(
                self._llm.generate_content(prompt, temperature=0.9),
                timeout=12.0,
            )
            if reply and len(reply.strip()) >= 3:
                return reply.strip()
        except Exception as e:
            print(f"[ReplyEngine] LLM failed: {e}")
        return ""

    # Sync variant — safe from any context (event-loop aware)
    def generate_sync(self, situation: str, context: str = "",
                      emotion: str = "neutral", fallback_static=None) -> str:
        self._init_llm()
        if not self._llm:
            return ""
        return self._run_llm_sync(situation, context, emotion)

    def _run_llm_sync(self, situation, context, emotion):
        """Blocking sync LLM call — safe even inside a running event loop."""
        self._init_llm()
        if not self._llm:
            return ""
        try:
            import asyncio as _aio
            if situation == "confirmation_greeting":
                prompt = (
                    f"You are Stonic, a warm loving Pakistani AI companion speaking "
                    f"natural Roman Urdu + English mix (calls user 'jaan'). "
                    f"You are about to ask the user for confirmation before doing: "
                    f"'{context}'. Generate ONLY a short warm lead-in phrase "
                    f"(4-8 words) that naturally precedes a confirmation question. "
                    f"Do NOT assume the action happened. Do NOT ask the question "
                    f"yourself. Reply with the phrase only."
                )
            else:
                prompt = (
                    f"You are Stonic, a warm loving Pakistani AI companion speaking "
                    f"natural Roman Urdu + English mix (calls user 'jaan'). "
                    f"Generate ONE short conversational line for this situation — "
                    f"situation: {situation}. context: {context or 'none'}. "
                    f"Current emotion: {emotion}. Reply with the line only, "
                    f"no quotes, max 2 sentences."
                )
            try:
                loop = _aio.get_running_loop()
            except RuntimeError:
                loop = None
            if loop is not None:
                # Inside a running loop — blocking call in a side thread
                return self._call_llm_blocking(prompt)
            reply = _aio.run(self._llm.generate_content(prompt, temperature=0.9))
            return reply.strip() if reply else ""
        except Exception as e:
            print(f"[ReplyEngine] sync LLM failed: {e}")
            return ""

    # Kept for backward compat (risk_engine calls it) — same as generate_sync
    def _sync_fast(self, situation, context, emotion, fallback_static=None):
        return self.generate_sync(situation, context, emotion)

    def _call_llm_blocking(self, prompt: str) -> str:
        """Blocking LLM call that works inside a running event loop (new thread)."""
        import asyncio as _aio
        import threading

        result = {}

        def _runner():
            try:
                result["reply"] = _aio.run(self._llm.generate_content(prompt, temperature=0.9))
            except Exception as e:
                result["error"] = e

        t = threading.Thread(target=_runner, daemon=True)
        t.start()
        t.join(timeout=30)  # bounded wait
        return (result.get("reply") or "").strip() if result.get("reply") else ""


# Global singleton
reply_engine = DynamicReplyEngine()
