"""
ollama_provider.py — Local Ollama hybrid routing provider

Policy (user-approved hybrid approach):
  • Simple chat (no tools)      → Ollama FIRST (free, offline, instant)
  • Function calling (66 tools) → cloud Groq/Gemini only (small local
    models are unreliable at complex tool selection on laptop CPU)
  • Ollama down / slow / cold   → transparent fallback to cloud chain

OpenAI-compatible endpoint: http://127.0.0.1:11434/v1/chat/completions
"""

import time
from typing import Optional, Dict, Any, List

import httpx

from services.config import config


class OllamaProvider:
    """Singleton provider with health caching + OpenAI-compatible chat."""

    def __init__(self):
        self._base = config.ollama.BASE_URL.rstrip("/")
        self._chat_url = f"{self._base}/v1/chat/completions"
        self._tags_url = f"{self._base}/api/tags"
        self._model = config.ollama.CHAT_MODEL
        self._enabled = config.ollama.ENABLED

        # Health cache
        self._healthy: Optional[bool] = None
        self._last_check: float = 0.0
        self._fail_until: float = 0.0
        self._available_models: List[str] = []

    # ──────────────────────────────────────────────────────────────────
    # Health & availability
    # ──────────────────────────────────────────────────────────────────

    def is_enabled(self) -> bool:
        return self._enabled

    def is_healthy(self, force: bool = False) -> bool:
        """Fast cached health check (probes at most once per 30s)."""
        if not self._enabled:
            return False
        now = time.time()
        # Cooldown after failure — don't hammer a dead server
        if now < self._fail_until:
            return False
        # Cache for 30s when healthy
        if not force and self._healthy is True and (now - self._last_check) < 30:
            return True

        try:
            r = httpx.get(self._tags_url, timeout=config.ollama.HEALTH_TIMEOUT)
            if r.status_code == 200:
                data = r.json()
                models = [m.get("name", "") for m in data.get("models", [])]
                self._available_models = models
                # Requested model pulled? (name may carry ":latest" suffix)
                have = any(m == self._model or m.split(":")[0] == self._model.split(":")[0]
                           for m in models if m)
                self._healthy = have
                self._last_check = now
                return self._healthy
            self._healthy = False
            self._last_check = now
            return False
        except Exception:
            self._healthy = False
            self._last_check = now
            return False

    def _mark_failure(self):
        self._healthy = False
        self._fail_until = time.time() + config.ollama.FAIL_COOLDOWN

    # ──────────────────────────────────────────────────────────────────
    # Chat (OpenAI-compatible)
    # ──────────────────────────────────────────────────────────────────

    async def chat(self,
                   messages: List[Dict[str, str]],
                   temperature: float = 0.7,
                   model: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """OpenAI-compatible chat completion. Returns full response dict
        (same shape as Groq/OpenAI) or None on failure."""
        if not self.is_enabled():
            return None
        if not self.is_healthy():
            return None

        # Long prompts → cloud (context limits on small local models)
        total_chars = sum(len(m.get("content") or "") for m in messages)
        if total_chars > config.ollama.MAX_PROMPT_CHARS:
            return None

        try:
            async with httpx.AsyncClient(timeout=config.ollama.CHAT_TIMEOUT) as client:
                res = await client.post(
                    self._chat_url,
                    json={
                        "model": model or self._model,
                        "messages": messages,
                        "temperature": temperature,
                        "stream": False,
                    },
                )
            if res.status_code == 200:
                return res.json()
            self._mark_failure()
            return None
        except Exception:
            self._mark_failure()
            return None

    async def chat_text(self,
                        prompt: str,
                        temperature: float = 0.7) -> Optional[str]:
        """Simple prompt → text response (for generate_content chain)."""
        messages = [{"role": "user", "content": prompt}]
        data = await self.chat(messages, temperature)
        if data:
            try:
                return data["choices"][0]["message"]["content"].strip()
            except (KeyError, IndexError, AttributeError):
                return None
        return None

    # ──────────────────────────────────────────────────────────────────
    # Status / debug
    # ──────────────────────────────────────────────────────────────────

    def status(self) -> Dict[str, Any]:
        return {
            "enabled": self._enabled,
            "healthy": self.is_healthy(),
            "base_url": self._base,
            "chat_model": self._model,
            "available_models": self._available_models,
            "in_cooldown": time.time() < self._fail_until,
        }


# Singleton
ollama_provider = OllamaProvider()
