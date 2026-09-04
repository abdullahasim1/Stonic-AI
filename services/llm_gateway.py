import os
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
        # Load API keys from environment variables
        self.gemini_api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        self.groq_api_key = os.environ.get("GROQ_API_KEY", "").strip()
        self.openai_api_key = os.environ.get("OPENAI_API_KEY", "").strip()
        self.free_llm_api_key = os.environ.get("FREE_LLM_API_KEY", "").strip()
        self.free_llm_base_url = os.environ.get("FREE_LLM_BASE_URL", "").strip()
        self.free_llm_model = os.environ.get("FREE_LLM_MODEL", "auto").strip() or "auto"

    def _init_gemini_client(self):
        self.gemini_client = None
        if self.gemini_api_key:
            try:
                from google import genai
                self.gemini_client = genai.Client(api_key=self.gemini_api_key)
                self.gemini_models = [
                    'gemini-2.5-flash',
                    'gemini-2.0-flash',
                    'gemini-1.5-flash',
                    'gemini-flash-latest'
                ]
            except Exception as e:
                print(f"Gemini client initialization error in LLMGateway: {e}")
                self.gemini_client = None

    async def generate_content(self, prompt: str, temperature: float = 0.7, max_retries: int = 3) -> Optional[str]:
        """Call LLM with multi-provider fallback (FreeLLM -> Groq -> Gemini -> OpenAI)."""
        for retry in range(max_retries):
            # 1. FreeLLMAPI / Custom OpenAI-Compatible Proxy (User-provided)
            if self.free_llm_api_key or self.free_llm_base_url:
                base_url = self.free_llm_base_url.rstrip("/") if self.free_llm_base_url else "http://127.0.0.1:3001/v1"
                if "localhost:3001" in base_url:
                    base_url = base_url.replace("localhost:3001", "127.0.0.1:3001")
                endpoint = base_url if base_url.endswith("/chat/completions") else f"{base_url}/chat/completions"
                headers = {"Content-Type": "application/json"}
                if self.free_llm_api_key:
                    headers["Authorization"] = f"Bearer {self.free_llm_api_key}"
                try:
                    async with httpx.AsyncClient(timeout=httpx.Timeout(read=40.0, connect=3.0, write=5.0, pool=5.0)) as client:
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
                        print(f"FreeLLMAPI returned HTTP {res.status_code}: {res.text[:150]}")
                except Exception as e:
                    print(f"FreeLLMAPI notice: {e}, falling back to next provider.")

            # 2. Groq Cloud (Ultra fast <200ms latency if key provided)
            if self.groq_api_key:
                try:
                    async with httpx.AsyncClient(timeout=8.0) as client:
                        res = await client.post(
                            "https://api.groq.com/openai/v1/chat/completions",
                            headers={"Authorization": f"Bearer {self.groq_api_key}", "Content-Type": "application/json"},
                            json={
                                "model": "llama-3.3-70b-versatile",
                                "messages": [{"role": "user", "content": prompt}],
                                "temperature": temperature,
                                "response_format": {"type": "json_object"}
                            },
                        )
                    if res.status_code == 200:
                        data = res.json()
                        content = data["choices"][0]["message"]["content"]
                        if content:
                            return content.strip()
                except Exception as e:
                    print(f"Groq API notice: {e}, falling back to next provider.")

            # 3. Google Gemini
            if self.gemini_client:
                for model in self.gemini_models:
                    try:
                        response = self.gemini_client.models.generate_content(
                            model=model,
                            contents=prompt
                        )
                        if response and response.text:
                            return response.text.strip()
                    except Exception as e:
                        print(f"Gemini model {model} failed: {e}")
                        continue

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

# Singleton instance
llm_gateway = LLMGateway()
