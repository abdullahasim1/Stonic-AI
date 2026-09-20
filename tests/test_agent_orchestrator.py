"""Tests for Agent Orchestrator — Native LLM Function Calling Loop."""
import sys
import os
import json
import pytest
from unittest.mock import patch, AsyncMock, MagicMock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _make_orchestrator(**overrides):
    with patch("services.agent_orchestrator.config") as mock_cfg:
        mock_cfg.api_keys.GROQ_API_KEY = overrides.get("groq", "")
        mock_cfg.api_keys.GEMINI_API_KEY = overrides.get("gemini", "")
        mock_cfg.api_endpoints.GROQ_API_BASE_URL = "https://api.groq.com/v1"
        mock_cfg.function_calling.GROQ_TOOL_MODEL = "llama-3.1-8b"
        mock_cfg.function_calling.GEMINI_TOOL_MODEL = "gemini-1.5-flash"
        mock_cfg.function_calling.MAX_EXECUTION_STEPS = 5
        mock_cfg.timeouts.GROQ_TOOL_TIMEOUT = 30
        mock_cfg.timeouts.GEMINI_API_TIMEOUT = 30

        from services.agent_orchestrator import AgentOrchestrator
        return AgentOrchestrator()


class TestAgentOrchestrator:
    def test_init(self):
        orch = _make_orchestrator()
        assert orch is not None
        assert orch._groq_key == ""

    def test_init_with_keys(self):
        orch = _make_orchestrator(groq="gk", gemini="gk")
        assert orch._groq_key == "gk"
        assert orch._gemini_key == "gk"

    @pytest.mark.asyncio
    async def test_call_llm_tools_groq_first(self):
        orch = _make_orchestrator(groq="gk")
        messages = [{"role": "user", "content": "hi"}]
        tools = []

        orch._call_groq_tools = AsyncMock(return_value={"choices": [{"message": {"content": "ok"}}]})
        orch._call_gemini_tools = AsyncMock(return_value=None)

        result, provider = await orch._call_llm_tools(messages, tools)
        assert result is not None
        assert provider == "groq"
        orch._call_groq_tools.assert_called_once_with(messages, tools)

    @pytest.mark.asyncio
    async def test_call_llm_tools_fallback(self):
        orch = _make_orchestrator(groq="gk", gemini="gk")
        messages = [{"role": "user", "content": "hi"}]
        tools = []

        orch._call_groq_tools = AsyncMock(return_value=None)
        orch._call_gemini_tools = AsyncMock(return_value={"choices": [{"message": {"content": "ok"}}]})

        result, provider = await orch._call_llm_tools(messages, tools)
        assert result is not None
        assert provider == "gemini"

    @pytest.mark.asyncio
    async def test_call_llm_tools_all_fail(self):
        orch = _make_orchestrator()
        orch._call_groq_tools = AsyncMock(return_value=None)
        orch._call_gemini_tools = AsyncMock(return_value=None)

        result, provider = await orch._call_llm_tools([], [])
        assert result is None
        assert provider is None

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

    def test_normalize_gemini(self):
        orch = _make_orchestrator()
        data = {
            "candidates": [{
                "content": {
                    "parts": [
                        {"text": "hello"},
                        {"functionCall": {"name": "tool_a", "args": {"x": 1}}}
                    ]
                }
            }]
        }
        result = orch._normalize_gemini(data)
        assert "choices" in result
        msg = result["choices"][0]["message"]
        assert "hello" in msg["content"]
        assert len(msg["tool_calls"]) == 1
        assert msg["tool_calls"][0]["function"]["name"] == "tool_a"

    def test_normalize_gemini_empty(self):
        orch = _make_orchestrator()
        result = orch._normalize_gemini({})
        assert result["choices"][0]["message"]["content"] is None
        assert result["choices"][0]["message"]["tool_calls"] is None
