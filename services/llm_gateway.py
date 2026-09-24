import os
import asyncio
import time
import httpx
import json
import warnings
from typing import Optional, List, Dict, Any

warnings.filterwarnings("ignore", message=".*automatic function calling.*")

from services.config import config

class LLMGateway:
    """Manages multi-provider LLM calls with fallback logic and API key handling."""

    def __init__(self):
        self._load_api_keys()
        self._init_gemini_client()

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

        # Load API keys from centralized config
        self.gemini_api_key = config.api_keys.GEMINI_API_KEY
        self.groq_api_key = config.api_keys.GROQ_API_KEY
        self.groq_models = config.ai_models.GROQ_MODELS
        self.openai_api_key = config.api_keys.OPENAI_API_KEY
        self.free_llm_api_key = os.environ.get("FREE_LLM_API_KEY", "").strip()
        self.free_llm_base_url = config.api_endpoints.FREE_LLM_BASE_URL
        self.free_llm_model = os.environ.get("FREE_LLM_MODEL", "auto").strip() or "auto"
        self._freellm_last_failed = 0.0

    def _init_gemini_client(self):
        self.gemini_client = None
        if self.gemini_api_key:
            try:
                from google import genai
                self.gemini_client = genai.Client(api_key=self.gemini_api_key)
                self.gemini_models = config.ai_models.GEMINI_MODELS
            except Exception as e:
                print(f"Gemini client initialization error in LLMGateway: {e}")
                self.gemini_client = None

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
        """Call LLM with multi-provider fallback (Groq -> Gemini -> FreeLLM -> OpenAI)."""
        # Hard ceiling so dead/slow providers never hang API handlers (autonomy/swarm/scene).
        try:
            return await asyncio.wait_for(self._generate_content_inner(prompt, temperature, max_retries), timeout=25.0)
        except asyncio.TimeoutError:
            print("LLMGateway: overall generate timeout (25s), returning None.")
            return None

    async def _generate_content_inner(self, prompt: str, temperature: float = 0.7, max_retries: int = 3) -> Optional[str]:
        now = time.time()
        # One pass is enough when all providers are down/quota'd — avoid 3× cascade.
        for retry in range(max(1, min(max_retries, 2))):
            backoff = 0.5 * (2 ** retry)

            # 1. Groq Cloud (Ultra fast <500ms latency if key provided)
            if self.groq_api_key:
                for groq_model in self.groq_models:
                    try:
                        req_payload = {
                            "model": groq_model,
                            "messages": [{"role": "user", "content": prompt}],
                            "temperature": temperature,
                        }
                        if "json" in prompt.lower():
                            req_payload["response_format"] = {"type": "json_object"}

                        async with httpx.AsyncClient(timeout=config.timeouts.GROQ_API_TIMEOUT) as client:
                            res = await client.post(
                                config.api_endpoints.GROQ_API_BASE_URL,
                                headers={"Authorization": f"Bearer {self.groq_api_key}", "Content-Type": "application/json"},
                                json=req_payload,
                            )
                        if res.status_code == 200:
                            data = res.json()
                            content = data["choices"][0]["message"]["content"]
                            if content:
                                return self._record_usage("groq", groq_model, prompt, content.strip())
                    except Exception as e:
                        print(f"Groq API notice ({groq_model}): {e}, falling back.")
                        continue

            # 2. Google Gemini (Primary Brain: with 30s timeout protection)
            if self.gemini_client:
                for model in self.gemini_models:
                    try:
                        chat = self.gemini_client.chats.create(model=model)
                        response = await asyncio.wait_for(
                            asyncio.to_thread(chat.send_message, prompt),
                            timeout=30.0,
                        )
                        if response and response.text:
                            return self._record_usage("gemini", model, prompt, response.text.strip())
                    except asyncio.TimeoutError:
                        print(f"Gemini {model} timed out after 30s, skipping.")
                        continue
                    except Exception as e:
                        print(f"Gemini {model} error in LLMGateway: {type(e).__name__}: {e}")
                        continue

            # 3. FreeLLMAPI / Custom Proxy Fallback
            if (self.free_llm_api_key or self.free_llm_base_url) and (now > self._freellm_last_failed):
                base_url = self.free_llm_base_url.rstrip("/") if self.free_llm_base_url else "http://127.0.0.1:3001/v1"
                if "localhost:3001" in base_url:
                    base_url = base_url.replace("localhost:3001", "127.0.0.1:3001")
                endpoint = base_url if base_url.endswith("/chat/completions") else f"{base_url}/chat/completions"
                headers = {"Content-Type": "application/json"}
                if self.free_llm_api_key:
                    headers["Authorization"] = f"Bearer {self.free_llm_api_key}"
                try:
                    async with httpx.AsyncClient(timeout=httpx.Timeout(
                        read=config.timeouts.FREELLM_TIMEOUT_READ,
                        connect=config.timeouts.FREELLM_TIMEOUT_CONNECT,
                        write=config.timeouts.FREELLM_TIMEOUT_WRITE,
                        pool=config.timeouts.FREELLM_TIMEOUT_POOL
                    )) as client:
                        res = await client.post(
                            endpoint,
                            headers=headers,
                            json={
                                "model": self.free_llm_model,
                                "messages": [{"role": "user", "content": prompt}],
                                "temperature": temperature
                            },
                        )
                    if res.status_code == 200:
                        data = res.json()
                        content = data["choices"][0]["message"]["content"]
                        if content:
                            return self._record_usage("freellm", self.free_llm_model, prompt, content.strip())
                    else:
                        self._freellm_last_failed = time.time() + 1800.0
                except Exception:
                    self._freellm_last_failed = time.time() + 1800.0

            # 4. OpenAI (only use json_object format when prompt requests JSON)
            if self.openai_api_key:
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
                    print(f"OpenAI API notice: {e}, no more fallbacks.")

            # Exponential backoff before retrying
            if retry < max_retries - 1:
                await asyncio.sleep(backoff)

        return None

    async def generate_vision(self, prompt: str, image_bytes: bytes, mime_type: str = "image/png") -> Optional[str]:
        """Multimodal Vision inference using Gemini 2.0 / 1.5 Flash, with OpenAI GPT-4o-mini fallback."""
        # 1. Google Gemini Multimodal Vision
        if self.gemini_client:
            try:
                from google.genai import types
                part = types.Part.from_bytes(data=image_bytes, mime_type=mime_type)
                for model in self.gemini_models:
                    try:
                        chat = self.gemini_client.chats.create(model=model)
                        response = await asyncio.wait_for(
                            asyncio.to_thread(chat.send_message, [prompt, part]),
                            timeout=30.0,
                        )
                        if response and response.text:
                            return self._record_usage("gemini", f"{model}-vision", prompt, response.text.strip())
                    except asyncio.TimeoutError:
                        print(f"Gemini vision {model} timed out, skipping.")
                        continue
                    except Exception as e:
                        print(f"Gemini vision model {model} failed: {e}")
                        continue
            except Exception as e:
                print(f"Gemini vision setup error: {e}")

        # 2. OpenAI GPT-4o-mini Vision Fallback
        if self.openai_api_key:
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
                print(f"OpenAI vision fallback error: {e}")

        return None

# Singleton instance
llm_gateway = LLMGateway()
