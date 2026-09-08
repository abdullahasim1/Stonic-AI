import os
import asyncio
import time
import httpx
import json
import warnings
from typing import Optional, List, Dict, Any

warnings.filterwarnings("ignore", message=".*automatic function calling.*")

# Dynamic Backoff for API retries
def calculate_backoff(retry_count: int, base_delay: float = 1.0, max_delay: float = 60.0) -> float:
    return min(max_delay, base_delay * (2 ** retry_count) + (time.time() % 0.1))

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

        # Load API keys from environment variables
        self.gemini_api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        self.groq_api_key = os.environ.get("GROQ_API_KEY", "").strip()
        self.groq_models = [
            'openai/gpt-oss-120b',
            'openai/gpt-oss-20b',
            'qwen/qwen3.8-27b',
            'groq/compound-mini'
        ]
        self.openai_api_key = os.environ.get("OPENAI_API_KEY", "").strip()
        self.free_llm_api_key = os.environ.get("FREE_LLM_API_KEY", "").strip()
        self.free_llm_base_url = os.environ.get("FREE_LLM_BASE_URL", "").strip()
        self.free_llm_model = os.environ.get("FREE_LLM_MODEL", "auto").strip() or "auto"
        self._freellm_last_failed = 0.0

    def _init_gemini_client(self):
        self.gemini_client = None
        if self.gemini_api_key:
            try:
                from google import genai
                self.gemini_client = genai.Client(api_key=self.gemini_api_key)
                self.gemini_models = [
                    'gemini-flash-lite-latest',
                    'gemini-3.5-flash-lite',
                    'gemini-3.7-flash',
                    'gemini-2.5-flash'
                ]
            except Exception as e:
                print(f"Gemini client initialization error in LLMGateway: {e}")
                self.gemini_client = None

    async def generate(self, prompt: str, temperature: float = 0.7, max_retries: int = 3) -> Optional[str]:
        """Convenience alias for generate_content."""
        return await self.generate_content(prompt, temperature=temperature, max_retries=max_retries)

    async def generate_content(self, prompt: str, temperature: float = 0.7, max_retries: int = 3) -> Optional[str]:
        """Call LLM with multi-provider fallback (FreeLLM -> Groq -> Gemini -> OpenAI)."""
        now = time.time()
        for retry in range(max_retries):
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

                        async with httpx.AsyncClient(timeout=6.0) as client:
                            res = await client.post(
                                "https://api.groq.com/openai/v1/chat/completions",
                                headers={"Authorization": f"Bearer {self.groq_api_key}", "Content-Type": "application/json"},
                                json=req_payload,
                            )
                        if res.status_code == 200:
                            data = res.json()
                            content = data["choices"][0]["message"]["content"]
                            if content:
                                return content.strip()
                    except Exception as e:
                        print(f"Groq API notice ({groq_model}): {e}, falling back.")
                        continue

            # 2. Google Gemini (Primary Brain: Ultra-fast Flash-Lite with non-blocking async thread)
            if self.gemini_client:
                for model in self.gemini_models:
                    try:
                        response = await asyncio.to_thread(
                            self.gemini_client.models.generate_content,
                            model=model,
                            contents=prompt
                        )
                        if response and response.text:
                            return response.text.strip()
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
                    async with httpx.AsyncClient(timeout=httpx.Timeout(read=5.0, connect=0.15, write=3.0, pool=3.0)) as client:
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
                            return content.strip()
                    else:
                        self._freellm_last_failed = time.time() + 1800.0
                except Exception:
                    self._freellm_last_failed = time.time() + 1800.0

            # 4. OpenAI (if key provided)
            if self.openai_api_key:
                try:
                    async with httpx.AsyncClient(timeout=10.0) as client:
                        res = await client.post(
                            "https://api.openai.com/v1/chat/completions",
                            headers={"Authorization": f"Bearer {self.openai_api_key}", "Content-Type": "application/json"},
                            json={
                                "model": "gpt-4o-mini",
                                "messages": [{"role": "user", "content": prompt}],
                                "temperature": temperature,
                                "response_format": {"type": "json_object"}
                            },
                        )
                    if res.status_code == 200:
                        data = res.json()
                        return data["choices"][0]["message"]["content"].strip()
                except Exception as e:
                    print(f"OpenAI API notice: {e}, no more fallbacks.")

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
                        response = self.gemini_client.models.generate_content(
                            model=model,
                            contents=[prompt, part]
                        )
                        if response and response.text:
                            return response.text.strip()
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
                async with httpx.AsyncClient(timeout=20.0) as client:
                    res = await client.post(
                        "https://api.openai.com/v1/chat/completions",
                        headers={"Authorization": f"Bearer {self.openai_api_key}", "Content-Type": "application/json"},
                        json={
                            "model": "gpt-4o-mini",
                            "messages": [
                                {
                                    "role": "user",
                                    "content": [
                                        {"type": "text", "text": prompt},
                                        {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{b64_img}"}}
                                    ]
                                }
                            ],
                            "max_tokens": 1000
                        },
                    )
                if res.status_code == 200:
                    data = res.json()
                    return data["choices"][0]["message"]["content"].strip()
            except Exception as e:
                print(f"OpenAI vision fallback error: {e}")

        return None

# Singleton instance
llm_gateway = LLMGateway()
