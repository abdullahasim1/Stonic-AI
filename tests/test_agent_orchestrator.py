"""Tests for Agent Orchestrator — OpenAI-only function calling loop (Nov 2026)."""
import sys
import os
import pytest
from unittest.mock import patch, AsyncMock, MagicMock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _make_orchestrator(**overrides):
    with patch("services.agent_orchestrator.config") as mock_cfg:
        mock_cfg.api_keys.OPENAI_API_KEY = overrides.get("openai", "")
        mock_cfg.api_endpoints.OPENAI_API_BASE_URL = "https://api.openai.com/v1/chat/completions"
        mock_cfg.ai_models.OPENAI_MODEL = "gpt-4o-mini"
        mock_cfg.function_calling.MAX_EXECUTION_STEPS = 5
        mock_cfg.timeouts.OPENAI_API_TIMEOUT = 30

        from services.agent_orchestrator import AgentOrchestrator
        return AgentOrchestrator()


class TestAgentOrchestrator:
    def test_init(self):
        orch = _make_orchestrator()
        assert orch is not None
        assert orch._openai_key == ""

    def test_init_with_key(self):
        orch = _make_orchestrator(openai="ok")
        assert orch._openai_key == "ok"
        assert orch._tool_model == "gpt-4o-mini"

    @pytest.mark.asyncio
    async def test_call_llm_tools_uses_openai(self):
        orch = _make_orchestrator(openai="ok")
        messages = [{"role": "user", "content": "hi"}]
        tools = []

        orch._call_openai_tools = AsyncMock(return_value={"choices": [{"message": {"content": "ok"}}]})

        result, provider = await orch._call_llm_tools(messages, tools)
        assert result is not None
        assert provider == "openai"
        orch._call_openai_tools.assert_called_once_with(messages, tools)

    @pytest.mark.asyncio
    async def test_call_llm_tools_all_fail(self):
        orch = _make_orchestrator()
        orch._call_openai_tools = AsyncMock(return_value=None)

        result, provider = await orch._call_llm_tools([], [])
        assert result is None
        assert provider is None

    @pytest.mark.asyncio
    async def test_call_openai_tools_no_key_no_http(self):
        orch = _make_orchestrator()
        with patch("services.agent_orchestrator.httpx.AsyncClient") as mock_cls:
            result = await orch._call_openai_tools([{"role": "user", "content": "hi"}], [])
        assert result is None
        mock_cls.assert_not_called()

    @pytest.mark.asyncio
    async def test_call_openai_tools_posts_payload(self):
        orch = _make_orchestrator(openai="ok")
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"choices": [{"message": {"content": "ok", "tool_calls": []}}]}
        mock_response.raise_for_status = MagicMock()

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.post = AsyncMock(return_value=mock_response)

        tools = [{"type": "function", "function": {"name": "noop", "parameters": {"type": "object"}}}]
        with patch("services.agent_orchestrator.httpx.AsyncClient", return_value=mock_client):
            result = await orch._call_openai_tools([{"role": "user", "content": "hi"}], tools)

        assert result["choices"][0]["message"]["content"] == "ok"
        call = mock_client.post.call_args
        assert call.args[0] == "https://api.openai.com/v1/chat/completions"
        assert call.kwargs["json"]["model"] == "gpt-4o-mini"
        assert call.kwargs["json"]["tools"] == tools
        assert call.kwargs["headers"]["Authorization"] == "Bearer ok"

    def test_summarize(self):
        from services.agent_orchestrator import _summarize
        assert _summarize({"success": True, "output": "done"}) == "done"
        assert _summarize({"success": False, "error": "boom"}) == "boom"
        assert _summarize({"success": True}) == "OK"
        assert _summarize("raw string") == "raw string"

    def test_learn_reply_short_reply_skipped(self):
        orch = _make_orchestrator()
        # Should not raise — short replies are skipped
        orch._learn_reply("test", "hi", [])
