"""Tests for LLM Gateway — OpenAI-only LLM calls (GPT-only order, Nov 2026).

Stonic uses OpenAI GPT for ALL LLM text + vision generation. Groq /
Gemini / FreeLLM must never be called, even when their keys are present.
"""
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
        mock_cfg.ai_models.OPENAI_VISION_MODEL = "gpt-4o-mini"
        mock_cfg.api_endpoints.FREE_LLM_BASE_URL = ""
        mock_cfg.api_endpoints.GROQ_API_BASE_URL = "https://api.groq.com/v1"
        mock_cfg.api_endpoints.OPENAI_API_BASE_URL = "https://api.openai.com/v1/chat/completions"
        mock_cfg.timeouts.OPENAI_API_TIMEOUT = 30
        mock_cfg.timeouts.OPENAI_VISION_TIMEOUT = 30
        mock_cfg.limits.OPENAI_VISION_MAX_TOKENS = 1024

        from services.llm_gateway import LLMGateway
        return LLMGateway()


def _mock_http_client(status_code=200, content="hi from openai"):
    mock_response = MagicMock()
    mock_response.status_code = status_code
    mock_response.json.return_value = {"choices": [{"message": {"content": content}}]}
    mock_client = AsyncMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.post = AsyncMock(return_value=mock_response)
    return mock_client


class TestLLMGateway:
    def test_init(self):
        gw = _make_gateway()
        assert gw is not None
        assert gw.openai_api_key == ""
        assert gw.gemini_client is None

    def test_init_with_keys(self):
        gw = _make_gateway(groq="gk", gemini="gk", openai="ok")
        assert gw.openai_api_key == "ok"

    @pytest.mark.asyncio
    async def test_generate_returns_none_when_no_keys(self):
        gw = _make_gateway()
        mock_client = _mock_http_client()
        with patch("services.llm_gateway.httpx.AsyncClient", return_value=mock_client):
            result = await gw.generate("hello")
        assert result is None
        mock_client.post.assert_not_called()

    @pytest.mark.asyncio
    async def test_generate_ignores_groq_and_gemini_keys(self):
        """Groq+Gemini keys set but NO OpenAI key -> None, and no HTTP call at all."""
        gw = _make_gateway(groq="gk", gemini="gk")
        mock_client = _mock_http_client()
        with patch("services.llm_gateway.httpx.AsyncClient", return_value=mock_client):
            result = await gw.generate("hello")
        assert result is None
        mock_client.post.assert_not_called()

    @pytest.mark.asyncio
    async def test_generate_calls_openai_only(self):
        """All keys set -> exactly one HTTP call, to the OpenAI endpoint, with the OpenAI model."""
        gw = _make_gateway(groq="gk", gemini="gk", openai="ok")
        mock_client = _mock_http_client(content="hi from openai")

        with patch("services.llm_gateway.httpx.AsyncClient", return_value=mock_client):
            result = await gw.generate("hello")

        assert result == "hi from openai"
        mock_client.post.assert_called_once()
        call = mock_client.post.call_args
        assert call.args[0] == "https://api.openai.com/v1/chat/completions"
        assert call.kwargs["json"]["model"] == "gpt-4o-mini"
        assert call.kwargs["headers"]["Authorization"] == "Bearer ok"

    @pytest.mark.asyncio
    async def test_generate_returns_none_when_openai_fails(self):
        gw = _make_gateway(openai="ok")
        mock_client = _mock_http_client(status_code=500)
        with patch("services.llm_gateway.httpx.AsyncClient", return_value=mock_client):
            result = await gw.generate("hello", max_retries=1)
        assert result is None

    @pytest.mark.asyncio
    async def test_json_detection(self):
        gw = _make_gateway(openai="ok")
        mock_client = _mock_http_client(content='{"key":"val"}')

        with patch("services.llm_gateway.httpx.AsyncClient", return_value=mock_client):
            await gw.generate("return json with keys")

        posted_json = mock_client.post.call_args.kwargs.get("json", {})
        assert "response_format" in posted_json
        assert posted_json["response_format"] == {"type": "json_object"}

    @pytest.mark.asyncio
    async def test_vision_returns_none_when_no_openai_key(self):
        gw = _make_gateway(gemini="gk")
        mock_client = _mock_http_client()
        with patch("services.llm_gateway.httpx.AsyncClient", return_value=mock_client):
            result = await gw.generate_vision("describe this", b"\x89PNG")
        assert result is None
        mock_client.post.assert_not_called()

    @pytest.mark.asyncio
    async def test_vision_calls_openai(self):
        gw = _make_gateway(gemini="gk", openai="ok")
        mock_client = _mock_http_client(content="a cat on a desk")

        with patch("services.llm_gateway.httpx.AsyncClient", return_value=mock_client):
            result = await gw.generate_vision("describe this", b"\x89PNG")

        assert result == "a cat on a desk"
        mock_client.post.assert_called_once()
        posted_json = mock_client.post.call_args.kwargs.get("json", {})
        assert posted_json["model"] == "gpt-4o-mini"
        content = posted_json["messages"][0]["content"]
        assert content[1]["type"] == "image_url"
