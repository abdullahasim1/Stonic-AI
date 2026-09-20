"""Tests for LLM Gateway — Multi-provider LLM calls with fallback."""
import sys
import os
import pytest
from unittest.mock import patch, AsyncMock, MagicMock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _make_gateway(**overrides):
    """Build an LLMGateway with all external deps mocked."""
    with patch("services.llm_gateway.config") as mock_cfg, \
         patch("services.llm_gateway.os.path.exists", return_value=False), \
         patch("services.llm_gateway.os.environ", {}):
        mock_cfg.api_keys.GEMINI_API_KEY = overrides.get("gemini", "")
        mock_cfg.api_keys.GROQ_API_KEY = overrides.get("groq", "")
        mock_cfg.api_keys.OPENAI_API_KEY = overrides.get("openai", "")
        mock_cfg.ai_models.GROQ_MODELS = overrides.get("groq_models", ["llama-3.1-8b"])
        mock_cfg.ai_models.GEMINI_MODELS = overrides.get("gemini_models", ["gemini-1.5-flash"])
        mock_cfg.ai_models.OPENAI_MODEL = "gpt-4o-mini"
        mock_cfg.api_endpoints.FREE_LLM_BASE_URL = ""
        mock_cfg.api_endpoints.GROQ_API_BASE_URL = "https://api.groq.com/v1"
        mock_cfg.api_endpoints.OPENAI_API_BASE_URL = "https://api.openai.com/v1"
        mock_cfg.timeouts.GROQ_API_TIMEOUT = 30
        mock_cfg.timeouts.OPENAI_API_TIMEOUT = 30
        mock_cfg.timeouts.OPENAI_VISION_TIMEOUT = 30
        mock_cfg.timeouts.FREELLM_TIMEOUT_READ = 30
        mock_cfg.timeouts.FREELLM_TIMEOUT_CONNECT = 10
        mock_cfg.timeouts.FREELLM_TIMEOUT_WRITE = 10
        mock_cfg.timeouts.FREELLM_TIMEOUT_POOL = 10
        mock_cfg.limits.OPENAI_VISION_MAX_TOKENS = 1024
        mock_cfg.ai_models.OPENAI_VISION_MODEL = "gpt-4o-mini"

        from services.llm_gateway import LLMGateway
        return LLMGateway()


class TestLLMGateway:
    def test_init(self):
        gw = _make_gateway()
        assert gw is not None
        assert gw.groq_api_key == ""
        assert gw.gemini_api_key == ""
        assert gw.openai_api_key == ""

    def test_init_with_keys(self):
        gw = _make_gateway(groq="gk", gemini="gk", openai="ok")
        assert gw.groq_api_key == "gk"
        assert gw.gemini_api_key == "gk"
        assert gw.openai_api_key == "ok"

    @pytest.mark.asyncio
    async def test_generate_returns_none_when_no_keys(self):
        gw = _make_gateway()
        gw.gemini_client = None
        result = await gw.generate("hello")
        assert result is None

    @pytest.mark.asyncio
    async def test_generate_calls_groq_first(self):
        gw = _make_gateway(groq="gk")
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"choices": [{"message": {"content": "hi from groq"}}]}

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.post = AsyncMock(return_value=mock_response)

        with patch("services.llm_gateway.httpx.AsyncClient", return_value=mock_client):
            result = await gw.generate("hello")

        assert result == "hi from groq"
        mock_client.post.assert_called_once()

    @pytest.mark.asyncio
    async def test_generate_fallback_to_gemini(self):
        gw = _make_gateway(groq="gk", gemini="gk")
        gw.groq_api_key = "gk"
        gw.gemini_api_key = "gk"

        # Groq returns None (failure)
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        groq_resp = MagicMock()
        groq_resp.status_code = 500
        mock_client.post = AsyncMock(return_value=groq_resp)

        # Gemini succeeds
        mock_gemini_resp = MagicMock()
        mock_gemini_resp.text = "hi from gemini"
        mock_chat = MagicMock()
        mock_chat.send_message.return_value = mock_gemini_resp
        gw.gemini_client = MagicMock()
        gw.gemini_client.chats.create.return_value = mock_chat

        with patch("services.llm_gateway.httpx.AsyncClient", return_value=mock_client), \
             patch("services.llm_gateway.asyncio.wait_for", new_callable=AsyncMock, return_value=mock_gemini_resp), \
             patch("services.llm_gateway.asyncio.to_thread", new_callable=AsyncMock, return_value=mock_gemini_resp):
            result = await gw.generate("hello")

        assert result == "hi from gemini"

    @pytest.mark.asyncio
    async def test_generate_fallback_to_openai(self):
        gw = _make_gateway(groq="gk", gemini="gk", openai="ok")
        gw.gemini_client = None

        # Groq fails
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        groq_resp = MagicMock()
        groq_resp.status_code = 500
        mock_client.post = AsyncMock(return_value=groq_resp)

        with patch("services.llm_gateway.httpx.AsyncClient", return_value=mock_client), \
             patch("services.llm_gateway.time.time", return_value=0.0):
            result = await gw.generate("hello")

        # OpenAI was attempted (post called multiple times: Groq + FreeLLM + OpenAI)
        assert mock_client.post.call_count >= 2

    @pytest.mark.asyncio
    async def test_generate_returns_none_all_fail(self):
        gw = _make_gateway()
        gw.gemini_client = None
        with patch("services.llm_gateway.time.time", return_value=0.0):
            result = await gw.generate("hello", max_retries=1)
        assert result is None

    @pytest.mark.asyncio
    async def test_json_detection(self):
        gw = _make_gateway(groq="gk")
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"choices": [{"message": {"content": '{"key":"val"}'}}]}

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.post = AsyncMock(return_value=mock_response)

        with patch("services.llm_gateway.httpx.AsyncClient", return_value=mock_client):
            await gw.generate("return json with keys")

        call_args = mock_client.post.call_args
        payload = call_args.kwargs.get("json") or call_args[1].get("json", call_args[0][0] if len(call_args[0]) > 0 else None)
        # The payload should contain response_format
        posted_json = call_args.kwargs.get("json", {})
        assert "response_format" in posted_json

    @pytest.mark.asyncio
    async def test_vision_returns_none_when_no_keys(self):
        gw = _make_gateway()
        gw.gemini_client = None
        result = await gw.generate_vision("describe this", b"\x89PNG")
        assert result is None
