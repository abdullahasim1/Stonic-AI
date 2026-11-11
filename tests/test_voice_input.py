"""Tests for Voice Input — OpenAI Whisper API is the ONLY STT provider (Nov 2026).

Local Whisper / Vosk / Google STT must never be used for transcription.
(Vosk remains only as the wake-word detector in voice_command_engine.)
"""
import os
import sys
from unittest.mock import MagicMock, patch


sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _mock_whisper_client(text="salam, kya haal hai", status_code=200):
    mock_response = MagicMock()
    mock_response.status_code = status_code
    mock_response.json.return_value = {"text": text}
    mock_client = MagicMock()
    mock_client.__enter__ = MagicMock(return_value=mock_client)
    mock_client.__exit__ = MagicMock(return_value=False)
    mock_client.post = MagicMock(return_value=mock_response)
    return mock_client


class TestTranscribeAudioOpenAI:
    def test_transcribe_calls_openai_whisper(self, tmp_path, monkeypatch):
        monkeypatch.setenv("OPENAI_API_KEY", "test-key")
        audio = tmp_path / "a.wav"
        audio.write_bytes(b"fake-wav")
        from services.voice_input import transcribe_audio_openai
        mock_client = _mock_whisper_client()
        with patch("httpx.Client", return_value=mock_client):
            result = transcribe_audio_openai(str(audio), language="ur")

        assert result["success"] is True
        assert result["text"] == "salam, kya haal hai"
        assert result["engine"] == "openai-whisper"
        call = mock_client.post.call_args
        assert call.args[0].endswith("/audio/transcriptions")
        assert call.kwargs["data"]["model"] == "whisper-1"
        assert call.kwargs["data"]["language"] == "ur"
        assert call.kwargs["headers"]["Authorization"] == "Bearer test-key"

    def test_transcribe_no_key_fails_without_http(self, tmp_path, monkeypatch):
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)
        import services.voice_input as vi
        # config singleton may have captured an env key at import — force empty
        try:
            monkeypatch.setattr(vi.config.api_keys, "OPENAI_API_KEY", "")
        except Exception:
            pass
        audio = tmp_path / "a.wav"
        audio.write_bytes(b"fake-wav")
        with patch.dict(os.environ, {}, clear=True), \
             patch("httpx.Client") as mock_cls:
            result = vi.transcribe_audio_openai(str(audio), language="ur")
        assert result["success"] is False
        assert "OPENAI_API_KEY" in result["error"]
        mock_cls.assert_not_called()

    def test_transcribe_http_error(self, tmp_path, monkeypatch):
        monkeypatch.setenv("OPENAI_API_KEY", "test-key")
        audio = tmp_path / "a.wav"
        audio.write_bytes(b"fake-wav")
        from services.voice_input import transcribe_audio_openai
        mock_client = _mock_whisper_client(status_code=401)
        with patch("httpx.Client", return_value=mock_client):
            result = transcribe_audio_openai(str(audio), language="ur")
        assert result["success"] is False
        assert "401" in result["error"]


class TestVoiceInput:
    def test_speech_to_text_missing_file(self, tmp_path):
        from services.voice_input import VoiceInput
        vi = VoiceInput()
        result = vi.speech_to_text(str(tmp_path / "nope.wav"))
        assert result["success"] is False

    def test_speech_to_text_uses_openai_helper(self, tmp_path):
        from services.voice_input import VoiceInput
        audio = tmp_path / "a.wav"
        audio.write_bytes(b"fake-wav")
        vi = VoiceInput()
        with patch("services.voice_input.transcribe_audio_openai",
                   return_value={"success": True, "text": "hello", "engine": "openai-whisper"}) as mock_fn:
            result = vi.speech_to_text(str(audio), language="en")
        assert result["success"] is True
        assert result["engine"] == "openai-whisper"
        mock_fn.assert_called_once_with(str(audio), "en")

    def test_get_available_engines_only_openai(self, monkeypatch):
        monkeypatch.setenv("OPENAI_API_KEY", "test-key")
        from services.voice_input import VoiceInput
        engines = VoiceInput().get_available_engines()
        assert set(engines.keys()) == {"openai-whisper"}
        assert engines["openai-whisper"] is True

    def test_no_legacy_stt_methods(self):
        from services.voice_input import VoiceInput
        assert not hasattr(VoiceInput, "_try_vosk")
        assert not hasattr(VoiceInput, "_try_google_stt")
        assert not hasattr(VoiceInput, "_try_whisper")
