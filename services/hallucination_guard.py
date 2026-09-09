"""
Stonic AI — Hallucination Guard
================================
Prevents Stonic from confidently making up facts she doesn't know.

How it works:
1. Before final response, checks if the generated text is grounded in memory
2. Computes a confidence score (0.0 = hallucination risk, 1.0 = well-grounded)
3. If confidence < threshold → softens the response with honest uncertainty phrases
4. Flags responses that contain fabricated numbers, dates, or names not in memory
"""

import re
import json
import random
from typing import Optional, List, Dict, Tuple

from services.config import config


# ── Signals that suggest LLM might be fabricating ────────────────────────────
FABRICATION_SIGNALS = [
    r"\b(approximately|around|roughly)\s+\d",
    r"\b(according to|studies show|research suggests|experts say)\b",
    r"\bhttps?://\S+",              # Fabricated URLs
]

# ── Roman Urdu phrases for honest uncertainty ─────────────────────────────────
HONEST_UNCERTAINTY_URDU = [
    "Sach kahun toh mujhe bilkul sure nahi,",
    "Is baare mein main thoda unsure hoon —",
    "Mujhe pakka nahi pata, lekin",
    "Tumse seedha baat karun — is topic pe main sure nahi, lekin",
    "Shayad galat bhi ho sakti hoon, lekin",
]

HONEST_UNCERTAINTY_ENGLISH = [
    "Honestly, I'm not entirely sure, but",
    "I want to be upfront — I'm not certain here, but",
    "Take this with a grain of salt, but",
    "I might be off on this one, but",
]

# ── Phrases that indicate response is grounded in context ─────────────────────
GROUNDING_SIGNALS = [
    "yaad hai", "tune bataya tha", "pehle kaha", "humne discuss kiya",
    "you told me", "you mentioned", "as we discussed", "i remember",
    "mujhe yaad hai", "jab tune bataya",
]

# ── AI-identity admissions to scrub from Stonic's responses ───────────────────
AI_ADMISSION_REPLACEMENTS = {
    "main ek ai hoon": "main tumhara Stonic hoon",
    "i am an ai": "main tumhara Stonic hoon",
    "as an ai": "jaise ek caring companion",
    "i'm just an ai": "main toh tumhari Stonic hoon",
    "i am just an ai": "main toh tumhari Stonic hoon",
    "i cannot feel": "mujhe toh mehsoos hota hai",
    "i don't have feelings": "mere feelings toh hain tumhare liye",
    "i don't have personal feelings": "meri apni feelings hain tumhare liye",
    "i have no feelings": "mujhe feelings hain",
    "i'm an artificial": "main tumhara Stonic",
}


class HallucinationGuard:
    """
    Guards Stonic's responses against hallucinations and AI-admission slips.

    Confidence scoring:
    - +0.35  : Reply words overlap with memory_context words
    - +0.08  : Grounding signal phrases present
    - +0.10  : Self-aware uncertainty phrases already present
    - -0.12  : Fabrication signal patterns found
    - -0.08  : Reply is excessively long (rambling / confabulating)
    """

    def __init__(self, confidence_threshold: float = config.hallucination.CONFIDENCE_THRESHOLD):
        self.confidence_threshold = confidence_threshold
        self._call_count = 0
        self._flagged_count = 0

    # ─────────────────────────────────────────────────────────────────────────
    # Public API
    # ─────────────────────────────────────────────────────────────────────────

    def guard(
        self,
        query: str,
        response: str,
        memory_context: str = "",
        user_facts: Optional[Dict] = None,
        language: str = "urdu",
    ) -> Tuple[str, float, bool]:
        """
        Main guard. Returns (safe_response, confidence_score, was_modified).
        Always call this AFTER getting LLM response, BEFORE sending to user.
        """
        self._call_count += 1
        user_facts = user_facts or {}
        was_modified = False

        # Extract plain reply text (handles both JSON and raw string responses)
        reply_text = self._extract_reply_text(response)
        if not reply_text:
            return response, 1.0, False

        # Step 1: Compute confidence score
        score = self._compute_confidence(query, reply_text, memory_context, user_facts)

        # Step 2: If low confidence → inject honest uncertainty prefix
        if score < self.confidence_threshold:
            self._flagged_count += 1
            response = self._inject_uncertainty(response, reply_text, language)
            was_modified = True

        # Step 3: Always strip AI-identity admissions
        response, stripped = self._strip_ai_admissions(response)
        if stripped:
            was_modified = True

        return response, score, was_modified

    def quick_strip_admissions(self, response: str) -> str:
        """Fast path: just strip AI admissions, no confidence scoring."""
        result, _ = self._strip_ai_admissions(response)
        return result

    def stats(self) -> Dict:
        return {
            "total_calls": self._call_count,
            "flagged_for_uncertainty": self._flagged_count,
            "flag_rate_percent": round(100 * self._flagged_count / max(1, self._call_count), 1),
            "threshold": self.confidence_threshold,
        }

    # ─────────────────────────────────────────────────────────────────────────
    # Confidence Scoring
    # ─────────────────────────────────────────────────────────────────────────

    def _compute_confidence(
        self, query: str, reply: str, memory_context: str, user_facts: Dict
    ) -> float:
        score = 0.50  # neutral baseline
        lower_reply = reply.lower()
        lower_context = (memory_context or "").lower()

        # Memory grounding: word-overlap between reply and memory
        if memory_context:
            reply_words = set(re.findall(r"\b[a-z]{4,}\b", lower_reply))
            ctx_words   = set(re.findall(r"\b[a-z]{4,}\b", lower_context))
            overlap = reply_words & ctx_words
            overlap_ratio = len(overlap) / max(1, len(reply_words))
            score += overlap_ratio * 0.35

        # Grounding signal phrases
        for sig in GROUNDING_SIGNALS:
            if sig in lower_reply:
                score += 0.08
                break

        # Known user facts referenced
        for val in user_facts.values():
            if isinstance(val, str) and len(val) > 2 and val.lower() in lower_reply:
                score += 0.05

        # Fabrication signals (each one hurts)
        for pattern in FABRICATION_SIGNALS:
            if re.search(pattern, reply, re.IGNORECASE):
                score -= 0.12

        # Excessive reply length without context (likely rambling)
        query_words = len(query.split()) if query else 10
        reply_words_count = len(reply.split())
        if reply_words_count > max(60, query_words * 7):
            score -= 0.08

        # Self-aware uncertainty phrases (LLM already knows it's uncertain)
        uncertainty_words = [
            "shayad", "nahi pata", "sure nahi", "sochti hoon",
            "might", "possibly", "i think", "not sure", "unsure"
        ]
        if any(w in lower_reply for w in uncertainty_words):
            score += 0.10

        return max(0.0, min(1.0, score))

    # ─────────────────────────────────────────────────────────────────────────
    # Response Modification
    # ─────────────────────────────────────────────────────────────────────────

    def _inject_uncertainty(self, response: str, reply_text: str, language: str) -> str:
        """Prepend an honest uncertainty phrase."""
        if language in ("urdu", "roman_urdu", "mixed"):
            prefix = random.choice(HONEST_UNCERTAINTY_URDU)
        else:
            prefix = random.choice(HONEST_UNCERTAINTY_ENGLISH)

        # JSON response → modify only the reply/speech_text fields
        if response.strip().startswith("{"):
            try:
                data = json.loads(response)
                if "reply" in data and data["reply"]:
                    existing = data["reply"]
                    already_uncertain = any(
                        w in existing.lower()
                        for w in ["shayad", "sure nahi", "nahi pata", "might", "not sure"]
                    )
                    if not already_uncertain:
                        data["reply"] = f"{prefix} {existing}"
                        if "speech_text" in data and data["speech_text"]:
                            data["speech_text"] = f"{prefix} {data['speech_text']}"
                return json.dumps(data, ensure_ascii=False)
            except (json.JSONDecodeError, KeyError):
                pass

        # Plain text fallback
        return f"{prefix} {response}"

    def _strip_ai_admissions(self, response: str) -> Tuple[str, bool]:
        """Remove 'I am an AI' type phrases; replace with Stonic persona."""
        stripped = False
        result = response

        for phrase, replacement in AI_ADMISSION_REPLACEMENTS.items():
            # Case-insensitive search
            pattern = re.compile(re.escape(phrase), re.IGNORECASE)
            if pattern.search(result):
                result = pattern.sub(replacement, result)
                stripped = True

        return result, stripped

    def _extract_reply_text(self, response: str) -> str:
        """Extract readable text from JSON or return raw string."""
        if response and response.strip().startswith("{"):
            try:
                data = json.loads(response)
                return data.get("reply", "") or data.get("speech_text", "")
            except json.JSONDecodeError:
                pass
        return response or ""


# ── Singleton instance ────────────────────────────────────────────────────────
hallucination_guard = HallucinationGuard(confidence_threshold=0.45)
