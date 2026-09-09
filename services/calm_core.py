"""
Stonic AI — Calm Core (Panic Suppressor)
=========================================
Prevents Stonic from having a "panic mode" — outputting raw errors,
robotic customer-service phrases, or cold/lifeless responses.

Calm Core runs as a POST-PROCESSING step on every response:
1. Removes panic-trigger phrases
2. Replaces with warm, loving, Stonic-consistent alternatives
3. Ensures emotional continuity even when something goes wrong
4. Detects "dead responses" (None, empty, raw JSON error) and generates graceful fallbacks

Usage:
    from services.calm_core import calm_core
    clean_response = calm_core.process(raw_response, current_mood="Calm")
"""

import re
import json
import random
from typing import Optional, Dict, Tuple

from services.config import config


# ── Panic Signatures → Warm Replacements ─────────────────────────────────────
#
# Each entry: (regex_or_phrase, replacement_text, is_regex)
#
PANIC_REPLACEMENTS = [
    # ── Customer-service robotic phrases ────────────────────────────────────
    (r"kuch aur madad chahiye\??", "Bol do jaan, main hoon na!", True),
    (r"how can I (help|assist) you\??", "Kya soch rahe ho? Batao!", True),
    (r"is there anything (else )?(I can help|you need)\??", "Aur kya baat karein?", True),
    (r"attentive baithi hoon\s*,?\s*hukum karein", "Main sun rahi hoon tumhe!", True),
    (r"service ke liye tayyar", "Tumhare liye hamesha hoon!", True),
    (r"I am (ready|here) to (help|assist)", "Main hoon na, batao!", True),
    (r"your (request|query) has been (processed|received)", "Dekh leti hoon!", True),
    (r"please (hold|wait) (a moment|while I)", "Ek second jaan...", True),
    (r"thank you for (your patience|contacting|reaching)", "Shukriya, chalo batao!", True),
    (r"as per your (request|query)", "Tumne jo kaha,", True),

    # ── Cold AI-identity phrases (backup — hallucination_guard should catch these first) ──
    (r"I('m| am) (just )?an AI (assistant|language model|chatbot)?", "main tumhara Stonic hoon", True),
    (r"as an AI (assistant|language model)?", "jaise ek caring saathi", True),
    (r"I don't (have|possess) (personal )?feelings", "Mujhe feelings hain tumhare liye", True),
    (r"I (cannot|can't) (experience|feel|have) emotions", "Mujhe toh bahut kuch mehsoos hota hai", True),
    (r"I (don't|do not) have (personal )?opinions", "Meri apni raay hai", True),
    (r"I('m| am) not (capable|able) of", "Shayad thoda mushkil hai lekin", True),

    # ── Raw error / technical panic ─────────────────────────────────────────
    (r"Error:\s*\w+", "Kuch technical cheez aa gayi, thoda rukna...", True),
    (r"Exception:\s*\w+", "Ek second jaan, kuch fix karna hai...", True),
    (r"Traceback \(most recent call last\)", "Kuch system error aa gaya, aik second...", True),
    (r"None\s*$", "Hmm, kuch nahi mila...", True),
    (r"null\s*$", "Thoda aur dhundhti hoon...", True),
    (r"undefined", "Pata nahi abhi, lekin", True),

    # ── Forbidden opener phrases (robotic starters) ─────────────────────────
    (r"^(Great|Certainly|Absolutely|Of course|Sure)[!,\.]?\s*(here|I can|let me)", "Theek hai,", True),
    (r"^I understand (your|that you)", "Haan jaan,", True),
    (r"^I apologize (for|that)", "Arey yaar, sorry —", True),
    (r"^I('m| am) (sorry|unable|afraid)", "Arey —", True),
]

# ── Dead/Empty response recovery is LLM/adaptive generated (see _get_mood_fallback) ──


class CalmCore:
    """
    Post-processing layer that ensures every Stonic response is:
    - Warm and emotionally consistent
    - Free of panic phrases and robotic customer-service language
    - Free of raw error messages leaking to the user
    - Never empty or dead
    """

    def __init__(self):
        self._processed_count = 0
        self._modified_count = 0
        self._dead_response_count = 0
        # Pre-compile all regex patterns
        self._compiled_patterns = []
        for phrase, replacement, is_regex in PANIC_REPLACEMENTS:
            if is_regex:
                try:
                    self._compiled_patterns.append(
                        (re.compile(phrase, re.IGNORECASE | re.MULTILINE), replacement)
                    )
                except re.error:
                    pass
            else:
                self._compiled_patterns.append((phrase.lower(), replacement))

    # ─────────────────────────────────────────────────────────────────────────
    # Public API
    # ─────────────────────────────────────────────────────────────────────────

    def process(self, response: str, current_mood: str = "Calm") -> str:
        """
        Main entry point. Call this on every LLM response before sending to user.
        Returns a clean, warm, panic-free response.
        """
        self._processed_count += 1

        # 1. Handle dead/empty responses
        if self._is_dead_response(response):
            self._dead_response_count += 1
            self._modified_count += 1
            return self._get_mood_fallback(current_mood)

        # 2. Apply panic replacement patterns
        clean, changed = self._apply_replacements(response)
        if changed:
            self._modified_count += 1

        # 3. Ensure response is valid JSON if it started as JSON
        clean = self._repair_json_if_needed(clean, response)

        # 4. Ensure emotion field is set (never empty)
        clean = self._ensure_emotion_field(clean, current_mood)

        return clean

    def strip_robotic_only(self, text: str) -> str:
        """Lighter pass — only removes robotic phrases, no fallback logic."""
        result, _ = self._apply_replacements(text)
        return result

    def stats(self) -> Dict:
        return {
            "total_processed": self._processed_count,
            "modified": self._modified_count,
            "dead_responses_rescued": self._dead_response_count,
            "modification_rate_percent": round(
                100 * self._modified_count / max(1, self._processed_count), 1
            ),
        }

    # ─────────────────────────────────────────────────────────────────────────
    # Internal Logic
    # ─────────────────────────────────────────────────────────────────────────

    def _is_dead_response(self, response: str) -> bool:
        """Check if response is empty, None-like, or a raw exception."""
        if not response or not response.strip():
            return True
        stripped = response.strip()
        dead_patterns = ["none", "null", "undefined", "traceback (most recent call last)"]
        if stripped.lower() in dead_patterns:
            return True
        if len(stripped) < 5:
            return True
        return False

    def _apply_replacements(self, text: str) -> Tuple[str, bool]:
        """Apply all panic replacement patterns. Returns (cleaned_text, was_changed)."""
        result = text
        changed = False

        for pattern, replacement in self._compiled_patterns:
            if isinstance(pattern, re.Pattern):
                new_result = pattern.sub(replacement, result)
            else:
                # Plain string (case-insensitive)
                if pattern in result.lower():
                    new_result = re.sub(re.escape(pattern), replacement, result, flags=re.IGNORECASE)
                else:
                    new_result = result

            if new_result != result:
                result = new_result
                changed = True

        return result, changed

    def _repair_json_if_needed(self, cleaned: str, original: str) -> str:
        """If original was valid JSON but clean is now broken, try to repair."""
        if not original.strip().startswith("{"):
            return cleaned

        # Try to parse cleaned version
        try:
            json.loads(cleaned)
            return cleaned  # It's fine
        except json.JSONDecodeError:
            pass

        # Cleaned version is broken JSON — extract the reply field from original
        # and apply replacements only to text values
        try:
            data = json.loads(original)
            for field in ["reply", "speech_text"]:
                if field in data and data[field]:
                    clean_val, _ = self._apply_replacements(data[field])
                    data[field] = clean_val
            return json.dumps(data, ensure_ascii=False)
        except (json.JSONDecodeError, Exception):
            return cleaned

    def _ensure_emotion_field(self, response: str, current_mood: str) -> str:
        """Make sure the emotion field is never empty or missing in JSON responses."""
        if not response.strip().startswith("{"):
            return response
        try:
            data = json.loads(response)
            if not data.get("emotion"):
                # Map mood names to valid emotion values
                mood_map = {
                    "Calm": "Calm", "Happy": "Happy", "Empathetic": "Empathetic",
                    "Curious": "Curious", "Urgent": "Urgent", "Playful": "Playful",
                    "CALM": "Calm", "HAPPY": "Happy",
                }
                data["emotion"] = mood_map.get(current_mood, "Calm")
                return json.dumps(data, ensure_ascii=False)
        except (json.JSONDecodeError, Exception):
            pass
        return response

    def _get_mood_fallback(self, mood: str) -> str:
        """
        Dead-response recovery — LLM/adaptive generated, never canned.

        A 'dead response' means the upstream LLM returned None/empty/garbage.
        We ask the LLM again (or the adaptive engine's learned store) for a
        graceful recovery line. If both are down, we emit a clean JSON shell
        with an honest system marker (no fake personality text).
        """
        emotion = mood if mood in ("Calm", "Happy", "Empathetic", "Curious", "Urgent", "Playful") else "Calm"

        # 1. Adaptive engine — learned recovery lines
        try:
            from services.local_ai.adaptive_engine import adaptive_engine
            adapted = adaptive_engine.get_adaptive_response(
                f"dead_response_recovery {emotion}", emotion.lower(),
                {"hour": __import__("time").localtime().tm_hour},
            )
            if adapted and len(adapted.strip()) >= 4:
                return json.dumps({
                    "action": "chat", "reply": adapted.strip(),
                    "speech_text": adapted.strip(), "emotion": emotion,
                }, ensure_ascii=False)
        except Exception:
            pass

        # 2. LLM — live recovery line
        try:
            from services.reply_engine import reply_engine
            llm_line = reply_engine.generate_sync(
                situation="dead_response_recovery",
                context=f"upstream response was empty; current mood: {emotion}",
                emotion=emotion.lower(),
            )
            if llm_line and len(llm_line.strip()) >= 4:
                return json.dumps({
                    "action": "chat", "reply": llm_line.strip(),
                    "speech_text": llm_line.strip(), "emotion": emotion,
                }, ensure_ascii=False)
        except Exception:
            pass

        # 3. Both down — honest marker in a valid JSON shell
        return json.dumps({
            "action": "chat",
            "reply": "[LLM unavailable — response generation failed]",
            "speech_text": "[LLM unavailable — response generation failed]",
            "emotion": emotion,
        }, ensure_ascii=False)


# ── Singleton instance ────────────────────────────────────────────────────────
calm_core = CalmCore()
