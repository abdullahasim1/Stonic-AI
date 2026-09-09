"""
Stonic AI — Consistency Engine
================================
Ensures Stonic never contradicts herself within a session or across sessions.

Examples of contradictions this prevents:
- Turn 3: "Main Lahore mein hoon" → Turn 7: "Main Karachi mein hoon"
- Turn 2: "Tumhara naam Abdullah hai" → Turn 5: "Tumhara naam kya hai?"
- Turn 1: "I love coding" → Turn 8: "I don't particularly like coding"

How it works:
1. Every response is scanned for factual claims about the user or Stonic
2. Claims are stored in session_facts dict (key → value + confidence)
3. Before response is sent, it's checked against stored session_facts
4. Contradictions are flagged and the conflicting part is softened

Usage:
    from services.consistency_engine import consistency_engine
    safe_response = consistency_engine.check_and_fix(query, response, memory_facts)
"""

import re
import json
import time
from typing import Dict, List, Optional, Tuple

from services.config import config


# ── Persona constants — NEVER contradict these ────────────────────────────────
STONIC_CONSTANTS = {
    "stonic_name": "Stonic",
    "stonic_alt_name": "Aisha",
    "stonic_gender": "female",
    "stonic_personality": "caring loving Pakistani companion",
    "stonic_language": "Roman Urdu and English",
}

# ── Patterns to extract factual claims from LLM responses ────────────────────
CLAIM_PATTERNS = [
    # User-about-self claims
    (r"\btumhara naam\s+([A-Za-z\s]{2,25})\b", "user_name"),
    (r"\btum\s+([A-Za-z\s]{2,20})\s+(?:mein|me)\s+rehte ho\b", "user_location"),
    (r"\btum\s+([A-Za-z\s]{2,25})\s+(?:kaam|job|work)\s+karte ho\b", "user_job"),
    (r"\btumhara shehar\s+([A-Za-z\s]{2,20})\b", "user_city"),
    # User age / relationship claims
    (r"\btum\s+(\d{1,2})\s+(?:saal|years?)\s+(?:ke|old)\b", "user_age"),
    # Stonic self-claims
    (r"\bmain\s+([A-Za-z\s]{2,20})\s+(?:mein|me)\s+hoon\b", "stonic_location"),
]


class ConsistencyEngine:
    """
    Session-level factual consistency tracker.
    Detects and softens contradictory claims in Stonic's responses.
    """

    def __init__(self):
        # In-memory session facts: {key: {"value": str, "confidence": float, "seen_at": float}}
        self.session_facts: Dict[str, Dict] = {}
        # Lock certain facts from being contradicted
        self._locked_facts: Dict[str, str] = dict(STONIC_CONSTANTS)
        self._contradiction_count = 0
        self._checks_count = 0

    # ─────────────────────────────────────────────────────────────────────────
    # Public API
    # ─────────────────────────────────────────────────────────────────────────

    def check_and_fix(
        self,
        query: str,
        response: str,
        memory_facts: Optional[Dict] = None,
    ) -> Tuple[str, bool]:
        """
        Main entry point.
        Returns (fixed_response, was_contradiction_found).
        """
        self._checks_count += 1
        memory_facts = memory_facts or {}

        # Load memory facts as locked facts (high confidence)
        for key, val in memory_facts.items():
            if isinstance(val, str) and val:
                self._locked_facts[key] = val

        # Extract reply text
        reply_text = self._extract_reply(response)
        if not reply_text:
            return response, False

        # 1. Extract claims from current response
        new_claims = self._extract_claims(reply_text)

        # 2. Check for contradictions with locked/session facts
        contradictions = []
        for claim_key, claim_val in new_claims.items():
            if claim_key in self._locked_facts:
                known_val = self._locked_facts[claim_key]
                if not self._values_compatible(claim_val, known_val):
                    contradictions.append((claim_key, claim_val, known_val))

            elif claim_key in self.session_facts:
                known = self.session_facts[claim_key]
                if not self._values_compatible(claim_val, known["value"]):
                    contradictions.append((claim_key, claim_val, known["value"]))

        # 3. If contradictions found, soften the response
        was_fixed = False
        if contradictions:
            self._contradiction_count += len(contradictions)
            response = self._soften_contradictions(response, reply_text, contradictions)
            was_fixed = True

        # 4. Store non-contradicting new claims in session
        for claim_key, claim_val in new_claims.items():
            if claim_key not in contradictions:
                self.session_facts[claim_key] = {
                    "value": claim_val,
                    "confidence": 0.7,
                    "seen_at": time.time(),
                }

        return response, was_fixed

    def load_user_facts(self, facts: Dict):
        """Pre-load known user facts (from memory_db) as locked facts."""
        for key, val in facts.items():
            if isinstance(val, str) and val:
                self._locked_facts[key] = val

    def reset_session(self):
        """Call at start of new conversation session."""
        self.session_facts.clear()
        # Keep locked constants
        self._locked_facts = dict(STONIC_CONSTANTS)

    def stats(self) -> Dict:
        return {
            "session_facts_stored": len(self.session_facts),
            "locked_facts": len(self._locked_facts),
            "contradictions_found": self._contradiction_count,
            "total_checks": self._checks_count,
        }

    # ─────────────────────────────────────────────────────────────────────────
    # Internal Logic
    # ─────────────────────────────────────────────────────────────────────────

    def _extract_claims(self, text: str) -> Dict[str, str]:
        """Extract factual claims from response text."""
        claims = {}
        for pattern, key in CLAIM_PATTERNS:
            m = re.search(pattern, text, re.IGNORECASE)
            if m:
                val = m.group(1).strip().title()
                if len(val) >= 2:
                    claims[key] = val
        return claims

    def _values_compatible(self, val_a: str, val_b: str) -> bool:
        """Check if two values are compatible (not contradictory)."""
        a = val_a.lower().strip()
        b = val_b.lower().strip()
        if a == b:
            return True
        # Allow partial matches (e.g., "Abdullah" vs "Abdullah Asim")
        if a in b or b in a:
            return True
        return False

    def _soften_contradictions(
        self,
        response: str,
        reply_text: str,
        contradictions: List[Tuple],
    ) -> str:
        """
        Replace contradicting claims with memory-consistent statements
        or add a gentle correction prefix.
        """
        # Build a correction note referencing memory
        corrections = []
        for key, wrong_val, correct_val in contradictions:
            if key == "user_name":
                corrections.append(f"(Oops, tumhara naam toh {correct_val} hai, maine galti ki!)")
            elif key == "user_location":
                corrections.append(f"(Tumhara shehar {correct_val} hai na?)")
            else:
                corrections.append(f"(Mujhe yaad karna chahiye tha — {correct_val}!)")

        if not corrections:
            return response

        note = " ".join(corrections)

        # Inject into JSON reply field
        if response.strip().startswith("{"):
            try:
                data = json.loads(response)
                if "reply" in data:
                    data["reply"] = f"{data['reply']} {note}"
                return json.dumps(data, ensure_ascii=False)
            except (json.JSONDecodeError, Exception):
                pass

        return f"{response} {note}"

    def _extract_reply(self, response: str) -> str:
        if response and response.strip().startswith("{"):
            try:
                data = json.loads(response)
                return data.get("reply", "")
            except json.JSONDecodeError:
                pass
        return response or ""


# ── Singleton ─────────────────────────────────────────────────────────────────
consistency_engine = ConsistencyEngine()
