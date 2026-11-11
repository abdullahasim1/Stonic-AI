"""Tests for TTS Engine — OpenAI TTS is the ONLY speech provider (Nov 2026).

Edge-TTS / Gemini Live / ElevenLabs must never be invoked. If
OPENAI_API_KEY is missing, synthesis fails cleanly.
"""
import base64
import os
import sys
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.fixture(autouse=True)
def _reset_throttle():
    from services.tts_engine import TTSEngine
    TTSEngine._last_tts_time = 0
    TTSEngine._tts_min_interval = 0
    yield
    TTSEngine._last_tts_time = 0


def _mock_client(content=b"fake-mp3-audio", status_code=200):
    mock_response = MagicMock()
    mock_response.status_code = status_code
    mock_response.content = content
    mock_client = AsyncMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.post = AsyncMock(return_value=mock_response)
    return mock_client


class TestTTSEngineOpenAIOnly:
    @pytest.mark.asyncio
    async def test_synthesize_uses_openai(self, monkeypatch):
        monkeypatch.setenv("OPENAI_API_KEY", "test-key")
        from services.tts_engine import TTSEngine
        mock_client = _mock_client()
        with patch("services.tts_engine.httpx.AsyncClient", return_value=mock_client):
            result = await TTSEngine.synthesize("Hello Abdullah", voice_key="stonic")

        assert result["success"] is True
        assert result["provider"] == "openai-tts"
        assert result["voice"] == "nova"  # stonic preset's openai_voice
        assert result["audio_base64"] == base64.b64encode(b"fake-mp3-audio").decode()
        call = mock_client.post.call_args
        assert "api.openai.com" in call.args[0]
        assert call.kwargs["json"]["model"] == "tts-1-hd"
        assert call.kwargs["json"]["voice"] == "nova"
        assert call.kwargs["headers"]["Authorization"] == "Bearer test-key"

    @pytest.mark.asyncio
    async def test_synthesize_urdu_uses_openai_voice(self, monkeypatch):
        monkeypatch.setenv("OPENAI_API_KEY", "test-key")
        from services.tts_engine import TTSEngine
        mock_client = _mock_client()
        with patch("services.tts_engine.httpx.AsyncClient", return_value=mock_client):
            result = await TTSEngine.synthesize("Assalam o Alaikum, aap kaise hain?", voice_key="stonic")

        assert result["success"] is True
        assert result["provider"] == "openai-tts"
        posted = mock_client.post.call_args.kwargs["json"]
        assert posted["voice"] == "nova"  # urdu preset's openai_voice

    @pytest.mark.asyncio
    async def test_synthesize_no_key_fails_cleanly(self, monkeypatch):
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)
        monkeypatch.delenv("GEMINI_API_KEY", raising=False)
        monkeypatch.delenv("ELEVENLABS_API_KEY", raising=False)
        from services.tts_engine import TTSEngine
        import services.tts_engine as tts_mod
        monkeypatch.setattr(tts_mod.config.api_keys, "OPENAI_API_KEY", "")
        with patch("services.tts_engine.httpx.AsyncClient") as mock_cls, \
             patch.dict(os.environ, {}, clear=True):
            result = await TTSEngine.synthesize("Hello", voice_key="stonic")
        assert result["success"] is False
        assert "OPENAI_API_KEY" in result["error"]
        mock_cls.assert_not_called()

    @pytest.mark.asyncio
    async def test_synthesize_provider_env_ignored(self, monkeypatch):
        """STONIC_TTS_PROVIDER=edge/gemini must NOT switch providers anymore."""
        monkeypatch.setenv("OPENAI_API_KEY", "test-key")
        monkeypatch.setenv("STONIC_TTS_PROVIDER", "edge")
        monkeypatch.setenv("GEMINI_API_KEY", "gemini-key")
        from services.tts_engine import TTSEngine
        mock_client = _mock_client()
        with patch("services.tts_engine.httpx.AsyncClient", return_value=mock_client):
            result = await TTSEngine.synthesize("Hello", voice_key="stonic")
        assert result["success"] is True
        assert result["provider"] == "openai-tts"

    def test_no_other_provider_methods_exist(self):
        from services.tts_engine import TTSEngine
        assert not hasattr(TTSEngine, "_call_gemini_live_tts")
        assert not hasattr(TTSEngine, "stream_gemini_tts")
        assert not hasattr(TTSEngine, "_call_elevenlabs")
        assert hasattr(TTSEngine, "_call_openai_tts")
