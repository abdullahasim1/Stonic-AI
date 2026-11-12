"""Tests for TTS Engine — Gemini Live is the ONLY speech provider (Nov 2026).

Abdullah's order: the voice goes back on Gemini (Kore). Brain (LLM),
hearing (Whisper STT) and vision stay OpenAI-only, but TTS must never
touch OpenAI / ElevenLabs / Edge again. If GEMINI_API_KEY is missing,
synthesis fails cleanly with NO network call.
"""
import base64
import io
import os
import sys
import wave
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# ---------------------------------------------------------------------------
# Fake google-genai client chain (no network, no real SDK calls)
# ---------------------------------------------------------------------------

class _FakeResponse:
    """One Gemini Live server message: PCM parts + optional turn_complete."""

    def __init__(self, pcm_chunks=(), turn_complete=False):
        parts = [
            SimpleNamespace(inline_data=SimpleNamespace(data=c)) for c in pcm_chunks
        ]
        self.server_content = SimpleNamespace(
            model_turn=SimpleNamespace(parts=parts),
            turn_complete=turn_complete,
        )


class _FakeSession:
    def __init__(self, responses):
        self._responses = responses
        self.sent = []

    async def send_client_content(self, turns=None, turn_complete=None):
        self.sent.append((turns, turn_complete))

    async def receive(self):
        for r in self._responses:
            yield r


class _FakeConnectCM:
    def __init__(self, session):
        self._session = session

    async def __aenter__(self):
        return self._session

    async def __aexit__(self, *exc):
        return False


class _FakeClient:
    def __init__(self, session):
        live = SimpleNamespace(connect=lambda model=None, config=None: _FakeConnectCM(session))
        self.aio = SimpleNamespace(live=live)


def _install_fake_genai(monkeypatch, pcm_chunks):
    """Replace google.genai in sys.modules with a fake that streams `pcm_chunks`."""
    responses = [_FakeResponse([c]) for c in pcm_chunks] + [
        _FakeResponse((), turn_complete=True)
    ]
    session = _FakeSession(responses)
    client = _FakeClient(session)

    types_mod = MagicMock(name="google.genai.types")
    genai_mod = SimpleNamespace(
        Client=MagicMock(side_effect=lambda api_key=None: client),
        types=types_mod,
    )
    google_mod = SimpleNamespace(genai=genai_mod)
    monkeypatch.setitem(sys.modules, "google", google_mod)
    monkeypatch.setitem(sys.modules, "google.genai", genai_mod)
    monkeypatch.setitem(sys.modules, "google.genai.types", types_mod)
    return genai_mod, session


@pytest.fixture(autouse=True)
def _reset_tts_state():
    from services.tts_engine import TTSEngine
    TTSEngine._last_tts_time = 0
    TTSEngine._tts_min_interval = 0
    TTSEngine._gemini_live_disabled = False
    TTSEngine._gemini_consecutive_failures = 0
    TTSEngine._gemini_client = None
    TTSEngine._gemini_live_sessions = {}
    yield
    TTSEngine._last_tts_time = 0
    TTSEngine._gemini_client = None
    TTSEngine._gemini_live_sessions = {}


class TestTTSEngineGeminiOnly:
    @pytest.mark.asyncio
    async def test_synthesize_no_key_fails_cleanly_no_network(self, monkeypatch):
        """(a) GEMINI_API_KEY unset -> clean failure, genai client never built."""
        monkeypatch.delenv("GEMINI_API_KEY", raising=False)
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)
        from services.tts_engine import TTSEngine
        import services.tts_engine as tts_mod
        monkeypatch.setattr(tts_mod.config.api_keys, "GEMINI_API_KEY", "")
        genai_mod, _session = _install_fake_genai(monkeypatch, [b"\x00\x01"])
        result = await TTSEngine.synthesize("Hello", voice_key="stonic")
        assert result["success"] is False
        assert "GEMINI_API_KEY" in result["error"]
        genai_mod.Client.assert_not_called()

    @pytest.mark.asyncio
    async def test_openai_key_does_not_become_a_fallback(self, monkeypatch):
        """OPENAI_API_KEY present but no Gemini key -> still a clean Gemini failure."""
        monkeypatch.delenv("GEMINI_API_KEY", raising=False)
        monkeypatch.setenv("OPENAI_API_KEY", "openai-key")
        monkeypatch.setenv("STONIC_TTS_PROVIDER", "openai")
        from services.tts_engine import TTSEngine
        import services.tts_engine as tts_mod
        monkeypatch.setattr(tts_mod.config.api_keys, "GEMINI_API_KEY", "")
        genai_mod, _session = _install_fake_genai(monkeypatch, [b"\x00\x01"])
        result = await TTSEngine.synthesize("Hello", voice_key="stonic")
        assert result["success"] is False
        assert "GEMINI_API_KEY" in result["error"]
        genai_mod.Client.assert_not_called()

    @pytest.mark.asyncio
    async def test_stream_no_key_yields_nothing(self, monkeypatch):
        """stream_gemini_tts with an empty key returns immediately, no client."""
        from services.tts_engine import TTSEngine
        genai_mod, _session = _install_fake_genai(monkeypatch, [b"\x00\x01"])
        chunks = [c async for c in TTSEngine.stream_gemini_tts("Hello", api_key="")]
        assert chunks == []
        genai_mod.Client.assert_not_called()

    @pytest.mark.asyncio
    async def test_synthesize_uses_gemini_kore_default(self, monkeypatch):
        """(b) Mocked genai client -> synthesize returns Gemini WAV audio."""
        monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-key")
        monkeypatch.delenv("GEMINI_TTS_VOICE", raising=False)
        from services.tts_engine import TTSEngine
        pcm = b"\x01\x02\x03\x04" * 25
        genai_mod, session = _install_fake_genai(monkeypatch, [pcm[:50], pcm[50:]])
        result = await TTSEngine.synthesize("Hello Abdullah", voice_key="stonic")

        assert result["success"] is True
        assert result["provider"] == "gemini-live-audio"
        assert result["voice"] == "Kore"  # default Gemini prebuilt voice
        assert result["mime_type"] == "audio/wav"
        genai_mod.Client.assert_called_once_with(api_key="test-gemini-key")
        assert session.sent, "text turn was sent to the live session"
        # audio_base64 is a real 24kHz mono WAV wrapping the streamed PCM
        wav_bytes = base64.b64decode(result["audio_base64"])
        with wave.open(io.BytesIO(wav_bytes), "rb") as wf:
            assert wf.getframerate() == 24000
            assert wf.getnchannels() == 1
            assert wf.readframes(wf.getnframes()) == pcm

    @pytest.mark.asyncio
    async def test_synthesize_voice_env_override(self, monkeypatch):
        monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-key")
        monkeypatch.setenv("GEMINI_TTS_VOICE", "Aoede")
        from services.tts_engine import TTSEngine
        _install_fake_genai(monkeypatch, [b"\x05\x06\x07\x08"])
        result = await TTSEngine.synthesize("Hello", voice_key="stonic")
        assert result["success"] is True
        assert result["voice"] == "Aoede"

    @pytest.mark.asyncio
    async def test_stream_yields_chunks_then_final(self, monkeypatch):
        """(b) Streaming path yields PCM chunks as they arrive + a final sentinel."""
        monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-key")
        from services.tts_engine import TTSEngine
        pcm_a, pcm_b = b"\x0a\x0b" * 10, b"\x0c\x0d" * 10
        _install_fake_genai(monkeypatch, [pcm_a, pcm_b])
        chunks = [
            c
            async for c in TTSEngine.stream_gemini_tts(
                "Hello Abdullah", api_key="test-gemini-key", voice_name="Kore"
            )
        ]
        audio_chunks = [c for c in chunks if not c["final"]]
        assert len(audio_chunks) == 2
        joined = b"".join(base64.b64decode(c["audio_b64"]) for c in audio_chunks)
        assert joined == pcm_a + pcm_b
        assert all(c["sample_rate"] == 24000 for c in chunks)
        assert chunks[-1]["final"] is True

    def test_provider_surface(self):
        """Gemini methods exist; OpenAI/ElevenLabs TTS methods are gone."""
        from services.tts_engine import TTSEngine
        assert hasattr(TTSEngine, "_call_gemini_live_tts")
        assert hasattr(TTSEngine, "stream_gemini_tts")
        assert hasattr(TTSEngine, "_build_gemini_session_config")
        assert not hasattr(TTSEngine, "_call_openai_tts")
        assert not hasattr(TTSEngine, "_call_elevenlabs")
