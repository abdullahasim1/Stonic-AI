"""
AI voice calls — the AI can hold a phone conversation like a human.

Provider-driven via env (VOICE_CALL_PROVIDER). Ships with a Retell adapter
(POST /v2/create-phone-call) — the same provider the owner's other products
use. Default when unconfigured: 'disabled', with a clear error.

SAFETY: placing a call costs money and speaks as the owner. place_call()
self-gates through the risk engine — anything other than an explicit 'allow'
returns requires_confirmation=True and NO call is placed. Autonomous callers
must honor this. Money is never spent without the human.
"""

import os
from typing import Any, Dict, Optional

import httpx

PROVIDER = os.environ.get("VOICE_CALL_PROVIDER", "disabled").strip().lower()
RETELL_API_KEY = os.environ.get("RETELL_API_KEY", "")
RETELL_AGENT_ID = os.environ.get("RETELL_AGENT_ID", "")
RETELL_FROM_NUMBER = os.environ.get("RETELL_FROM_NUMBER", "")
RETELL_API_BASE = os.environ.get("RETELL_API_BASE", "https://api.retellai.com").rstrip("/")


def _retell_configured() -> bool:
    return bool(RETELL_API_KEY and RETELL_FROM_NUMBER)


def _risk_allows(args: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Returns None if the call may proceed, else a requires_confirmation dict."""
    try:
        from services.risk_engine import risk_engine
        verdict = risk_engine.gate("place_ai_voice_call", args)
        if verdict == "allow":
            return None
        return {
            "success": False,
            "requires_confirmation": True,
            "question": risk_engine.confirmation_question("place_ai_voice_call", args),
            "note": "AI voice calls cost money and speak as the owner — confirm first.",
        }
    except Exception:
        # Fail closed: if the risk engine is unavailable, do not place calls.
        return {"success": False, "requires_confirmation": True,
                "question": "Risk engine unavailable — confirm this AI voice call manually?"}


def _valid_e164(number: str) -> bool:
    n = (number or "").strip().replace(" ", "").replace("-", "")
    return n.startswith("+") and n[1:].isdigit() and 8 <= len(n) <= 16


class VoiceCallAI:
    """Place and inspect AI-handled phone calls. Env-configured, risk-gated."""

    def status(self) -> Dict[str, Any]:
        return {
            "provider": PROVIDER,
            "configured": PROVIDER == "retell" and _retell_configured(),
            "from_number_set": bool(RETELL_FROM_NUMBER),
            "agent_id_set": bool(RETELL_AGENT_ID),
        }

    def place_call(
        self,
        to_number: str,
        purpose: str,
        dynamic_vars: Optional[Dict[str, str]] = None,
        agent_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Place an AI-handled outbound call. Returns requires_confirmation unless allowed."""
        to_number = (to_number or "").strip()
        if not _valid_e164(to_number):
            return {"success": False, "error": "to_number must be E.164 (e.g. +14155550199)"}
        if not purpose or not purpose.strip():
            return {"success": False, "error": "purpose is required (what should the AI discuss?)"}

        gate = _risk_allows({"to_number": to_number, "purpose": purpose[:120]})
        if gate is not None:
            return gate

        if PROVIDER != "retell" or not _retell_configured():
            return {
                "success": False,
                "error": ("Voice calls not configured. Set VOICE_CALL_PROVIDER=retell, "
                          "RETELL_API_KEY, RETELL_FROM_NUMBER (and RETELL_AGENT_ID)."),
            }

        body: Dict[str, Any] = {
            "from_number": RETELL_FROM_NUMBER,
            "to_number": to_number,
            "metadata": {"source": "stonic-ai", "purpose": purpose[:200]},
            "retell_llm_dynamic_variables": {
                "purpose": purpose[:500],
                "caller_name": "Stonic",
                **{k: str(v)[:200] for k, v in (dynamic_vars or {}).items()},
            },
        }
        use_agent = agent_id or RETELL_AGENT_ID
        if use_agent:
            body["override_agent_id"] = use_agent

        try:
            r = httpx.post(
                f"{RETELL_API_BASE}/v2/create-phone-call",
                headers={"Authorization": f"Bearer {RETELL_API_KEY}",
                         "Content-Type": "application/json"},
                json=body,
                timeout=30,
            )
            data = r.json() if r.headers.get("content-type", "").startswith("application/json") else {"raw": r.text[:500]}
            if r.status_code >= 400:
                return {"success": False, "error": f"Retell {r.status_code}: {str(data)[:300]}"}
            return {"success": True, "call_id": data.get("call_id"),
                    "call_status": data.get("call_status"), "provider": "retell"}
        except Exception as e:
            return {"success": False, "error": f"call request failed: {str(e)[:200]}"}

    def get_call(self, call_id: str) -> Dict[str, Any]:
        """Fetch call status / transcript after the call."""
        if PROVIDER != "retell" or not RETELL_API_KEY:
            return {"success": False, "error": "Voice calls not configured."}
        try:
            r = httpx.get(
                f"{RETELL_API_BASE}/v2/get-call/{call_id}",
                headers={"Authorization": f"Bearer {RETELL_API_KEY}"},
                timeout=30,
            )
            data = r.json() if r.headers.get("content-type", "").startswith("application/json") else {"raw": r.text[:500]}
            if r.status_code >= 400:
                return {"success": False, "error": f"Retell {r.status_code}: {str(data)[:300]}"}
            return {"success": True, "call_id": call_id,
                    "call_status": data.get("call_status"),
                    "transcript": (data.get("transcript") or "")[:4000],
                    "disconnection_reason": data.get("disconnection_reason"),
                    "recording_url": data.get("recording_url")}
        except Exception as e:
            return {"success": False, "error": f"status check failed: {str(e)[:200]}"}


# Global singleton
voice_call_ai = VoiceCallAI()
