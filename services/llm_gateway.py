import os
import asyncio
import httpx
import warnings
from typing import Optional

warnings.filterwarnings("ignore", message=".*automatic function calling.*")

from services.config import config

class LLMGateway:
    """OpenAI-only LLM gateway.

    Stonic uses OpenAI GPT for ALL LLM text and vision generation
    (Abdullah's order, Nov 2026: "sirf GPT hi use ho, baqi ni").
    Groq / Gemini / FreeLLM are never called, even if their keys are
    still present in .env. The endpoint and models stay config-driven
    (OPENAI_API_BASE_URL / OPENAI_MODEL / OPENAI_VISION_MODEL), so an
    OpenAI-compatible endpoint can be pointed elsewhere by config alone.
    """

    def __init__(self):
        self._load_api_keys()
        # Backward-compat attribute: Gemini client is never created anymore.
        self.gemini_client = None

    def _load_api_keys(self):
        # Auto-load variables from .env file if present
        try:
            env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
            if os.path.exists(env_path):
                with open(env_path, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith("#") and "=" in line:
                            k, v = line.split("=", 1)
                            clean_k = k.strip()
                            clean_v = v.strip().strip('"').strip("'")
                            if clean_k and clean_k not in os.environ:
                                os.environ[clean_k] = clean_v
        except Exception:
            pass

        # OpenAI is the ONLY LLM provider. Other providers' keys are kept
        # as plain attributes for backward compatibility only — they are
        # never used to make a call.
        self.gemini_api_key = config.api_keys.GEMINI_API_KEY
        self.groq_api_key = config.api_keys.GROQ_API_KEY
        self.groq_models = config.ai_models.GROQ_MODELS
        self.openai_api_key = config.api_keys.OPENAI_API_KEY
        self.free_llm_api_key = os.environ.get("FREE_LLM_API_KEY", "").strip()
        self.free_llm_base_url = config.api_endpoints.FREE_LLM_BASE_URL
        self.free_llm_model = os.environ.get("FREE_LLM_MODEL", "auto").strip() or "auto"
        self._freellm_last_failed = 0.0

    def _record_usage(self, provider: str, model: str, prompt: str, content: str) -> str:
        try:
            from services.cost_tracker import cost_tracker
            cost_tracker.record(provider, model=model, prompt_chars=len(prompt or ""), completion_chars=len(content or ""))
        except Exception:
            pass
        return content

    async def generate(self, prompt: str, temperature: float = 0.7, max_retries: int = 3) -> Optional[str]:
        """Convenience alias for generate_content."""
        return await self.generate_content(prompt, temperature=temperature, max_retries=max_retries)

    async def generate_content(self, prompt: str, temperature: float = 0.7, max_retries: int = 3) -> Optional[str]:
        """Call OpenAI GPT — the only LLM provider. Returns None if OPENAI_API_KEY is missing or the call fails."""
        # Hard ceiling so dead/slow providers never hang API handlers (autonomy/swarm/scene).
        try:
            return await asyncio.wait_for(self._generate_content_inner(prompt, temperature, max_retries), timeout=25.0)
        except asyncio.TimeoutError:
            print("LLMGateway: overall generate timeout (25s), returning None.")
            return None

    async def _generate_content_inner(self, prompt: str, temperature: float = 0.7, max_retries: int = 3) -> Optional[str]:
        if not self.openai_api_key:
            print("LLMGateway: OPENAI_API_KEY is not configured — OpenAI is the only LLM provider, returning None.")
            return None

        # One pass is enough when the provider is down/quota'd — avoid 3x cascade.
        for retry in range(max(1, min(max_retries, 2))):
            backoff = 0.5 * (2 ** retry)

            # OpenAI GPT (only use json_object format when prompt requests JSON)
            try:
                payload = {
                    "model": config.ai_models.OPENAI_MODEL,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": temperature,
                }
                if "json" in prompt.lower():
                    payload["response_format"] = {"type": "json_object"}

                async with httpx.AsyncClient(timeout=config.timeouts.OPENAI_API_TIMEOUT) as client:
                    res = await client.post(
                        config.api_endpoints.OPENAI_API_BASE_URL,
                        headers={"Authorization": f"Bearer {self.openai_api_key}", "Content-Type": "application/json"},
                        json=payload,
                    )
                if res.status_code == 200:
                    data = res.json()
                    return self._record_usage("openai", config.ai_models.OPENAI_MODEL, prompt, data["choices"][0]["message"]["content"].strip())
            except Exception as e:
                print(f"OpenAI API notice: {e}")

            # Exponential backoff before retrying
            if retry < max_retries - 1:
                await asyncio.sleep(backoff)

        return None

    async def generate_vision(self, prompt: str, image_bytes: bytes, mime_type: str = "image/png") -> Optional[str]:
        """Multimodal Vision inference using OpenAI GPT vision — the only vision provider."""
        if not self.openai_api_key:
            print("LLMGateway: OPENAI_API_KEY is not configured — OpenAI is the only vision provider, returning None.")
            return None

        import base64
        b64_img = base64.b64encode(image_bytes).decode('utf-8')
        try:
            async with httpx.AsyncClient(timeout=config.timeouts.OPENAI_VISION_TIMEOUT) as client:
                res = await client.post(
                    config.api_endpoints.OPENAI_API_BASE_URL,
                    headers={"Authorization": f"Bearer {self.openai_api_key}", "Content-Type": "application/json"},
                    json={
                        "model": config.ai_models.OPENAI_VISION_MODEL,
                        "messages": [
                            {
                                "role": "user",
                                "content": [
                                    {"type": "text", "text": prompt},
                                    {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{b64_img}"}}
                                ]
                            }
                        ],
                        "max_tokens": config.limits.OPENAI_VISION_MAX_TOKENS
                    },
                )
            if res.status_code == 200:
                data = res.json()
                return self._record_usage("openai", config.ai_models.OPENAI_VISION_MODEL, prompt, data["choices"][0]["message"]["content"].strip())
        except Exception as e:
            print(f"OpenAI vision error: {e}")

        return None

# Singleton instance
llm_gateway = LLMGateway()
