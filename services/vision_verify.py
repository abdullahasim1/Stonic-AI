"""
Vision Verify Loop — Stonic Checks Her Own Work
===============================================
After executing a system action (open app, click, type, shell), Stonic takes
a screenshot and asks Gemini Vision: "did the action succeed?"

  action executed
    → wait VERIFY_COOLDOWN_SECONDS (UI settle)
    → screenshot
    → Gemini Vision analysis (JSON verdict)
    → success? → Stonic confirms warmly
      fail?   → Stonic notices, suggests/applies a fix

This closes the feedback loop so "open Firefox aur GitHub pe jao" actually
results in Stonic *seeing* GitHub open, not just hoping it worked.
"""

import asyncio
import base64
import json
import re
import time
from typing import Any, Dict, Optional

import httpx

from services.config import config
from services.desktop_automation import DesktopAutomation
from services.reply_engine import reply_engine


class VisionVerifyLoop:
    """Screenshot-based success verification for system actions."""

    def __init__(self):
        self.desktop = DesktopAutomation()
        self._last_verify_time = 0.0
        self._history: list = []
        self._max_history = config.limits.MAX_LOG_ENTRIES if hasattr(config.limits, "MAX_LOG_ENTRIES") else 50

    # ==========================================================================
    # Should this action be verified?
    # ==========================================================================

    def should_verify(self, tool_name: str) -> bool:
        if not config.vision_verify.ENABLED:
            return False
        name = (tool_name or "").lower()
        return any(p.lower() in name for p in config.vision_verify.VERIFY_AFTER_PATTERNS)

    # ==========================================================================
    # Main verify call
    # ==========================================================================

    async def verify_action(
        self,
        command: str,
        tool_name: str,
        tool_result: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Take a screenshot and ask vision model if the action succeeded.

        Returns:
            {"verified": bool, "what_you_see": str, "next_step": str,
             "screenshot_taken": bool, "raw": ...}
        """
        # Respect cooldown (don't screenshot-spam rapid action chains)
        now = time.time()
        elapsed = now - self._last_verify_time
        if elapsed < config.vision_verify.VERIFY_COOLDOWN_SECONDS:
            await asyncio.sleep(config.vision_verify.VERIFY_COOLDOWN_SECONDS - elapsed)

        # Take screenshot
        shot = await asyncio.to_thread(self.desktop.take_screenshot)
        if not shot.get("success") or not shot.get("base64"):
            return {
                "verified": None,
                "what_you_see": "screenshot unavailable",
                "next_step": "",
                "screenshot_taken": False,
                "raw": shot.get("error", ""),
            }
        self._last_verify_time = time.time()

        image_b64 = shot["base64"]

        prompt = config.vision_verify.VISION_PROMPT_TEMPLATE.format(
            command=command[:300],
            action=f"{tool_name}",
        )

        verdict = await self._ask_vision(prompt, image_b64)

        entry = {
            "timestamp": now,
            "command": command[:100],
            "tool": tool_name,
            "verified": (verdict or {}).get("success"),
            "what_you_see": (verdict or {}).get("what_you_see", ""),
        }
        self._history.append(entry)
        if len(self._history) > self._max_history:
            self._history = self._history[-self._max_history:]

        if verdict is None:
            return {
                "verified": None,
                "what_you_see": "vision analysis unavailable",
                "next_step": "",
                "screenshot_taken": True,
                "raw": "",
            }

        return {
            "verified": bool(verdict.get("success")),
            "what_you_see": verdict.get("what_you_see", ""),
            "next_step": verdict.get("next_step", ""),
            "screenshot_taken": True,
            "raw": verdict,
        }

    # ==========================================================================
    # Vision model call (Gemini)
    # ==========================================================================

    async def _ask_vision(self, prompt: str, image_b64: str) -> Optional[Dict[str, Any]]:
        """Ask Gemini Vision; parse JSON verdict from the response."""
        api_key = config.api_keys.GEMINI_API_KEY
        if not api_key:
            return None

        model = config.function_calling.GEMINI_TOOL_MODEL
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

        payload = {
            "contents": [{
                "parts": [
                    {"text": prompt},
                    {
                        "inlineData": {
                            "mimeType": "image/png",
                            "data": image_b64,
                        }
                    },
                ]
            }],
            "generationConfig": {
                "temperature": 0.1,
                "maxOutputTokens": 200,
            },
        }

        try:
            async with httpx.AsyncClient(timeout=config.timeouts.GEMINI_API_TIMEOUT) as client:
                resp = await client.post(url, params={"key": api_key}, json=payload)
                resp.raise_for_status()
                data = resp.json()

            parts = ((data.get("candidates") or [{}])[0].get("content") or {}).get("parts") or []
            text = "".join(p.get("text", "") for p in parts)
            if not text:
                return None

            # Extract JSON from the reply (model may wrap it in markdown)
            cleaned = text.strip()
            if cleaned.startswith("```"):
                cleaned = cleaned.strip("`")
                if cleaned.lower().startswith("json"):
                    cleaned = cleaned[4:]
            json_match = re.search(r"\{.*\}", cleaned, re.DOTALL)
            if json_match:
                try:
                    parsed = json.loads(json_match.group(0))
                    # Normalize values
                    if isinstance(parsed.get("success"), str):
                        parsed["success"] = parsed["success"].strip().lower() in ("true", "yes")
                    return parsed
                except json.JSONDecodeError:
                    pass
            return {"success": "yes" in text.lower(), "what_you_see": text[:200], "next_step": ""}

        except Exception as e:
            print(f"[VisionVerify] Vision call failed: {e}")
            return None

    # ==========================================================================
    # Stonic-style verdict phrasing (for TTS / chat reply)
    # ==========================================================================

    def phrase_verdict(self, verdict: Dict[str, Any], tool_name: str) -> str:
        """
        Turn a verdict into a Stonic-style confirmation line.

        Structure: visual FACT (from vision model) stays verbatim — only the
        framing is generated dynamically via the adaptive/LLM chain.
        """
        if verdict.get("verified") is None:
            return ""
        seen = verdict.get("what_you_see", "").strip()
        next_step = verdict.get("next_step", "").strip()

        situation = "action_verified_success" if verdict.get("verified") else "action_verification_failed"
        context = (
            f"action={tool_name}; screen shows: {seen or 'unknown'}"
            + (f"; suggestion: {next_step}" if next_step else "")
        )

        # Fast path: adaptive (sync, no LLM call in hot loop)
        framing = reply_engine._sync_fast(
            situation=situation,
            context=context,
            emotion="happy" if verdict.get("verified") else "empathetic",
            fallback_static="",  # no hardcoded personality text
        )
        if framing and len(framing.strip()) >= 4:
            return framing.strip()

        # Async chain used by callers that can await — this sync method
        # returns fact-only line so the reply is still honest & dynamic data
        if verdict.get("verified"):
            return f"Verified ✓ {seen}" if seen else "Verified ✓"
        parts = [f"Not verified: {seen or tool_name}"]
        if next_step:
            parts.append(f"Suggestion: {next_step}")
        return " | ".join(parts)

    # ==========================================================================
    # Status
    # ==========================================================================

    def get_status(self) -> Dict[str, Any]:
        return {
            "enabled": config.vision_verify.ENABLED,
            "verifies_after": config.vision_verify.VERIFY_AFTER_PATTERNS,
            "history": self._history[-10:],
            "total_verifications": len(self._history),
        }


# Global singleton
vision_verify = VisionVerifyLoop()
