"""
services/voice_input.py
=======================
Voice Input Service — Speech to Text (OpenAI Whisper API only)
Allows user to speak instead of typing.
Works on both Desktop and Mobile.

Abdullah's order (Nov 2026): sunna bhi sirf OpenAI se — transcription
uses the OpenAI Whisper API only. Local Whisper / Vosk / Google STT
providers were removed (Vosk remains only as the wake-word detector
in services/voice_command_engine.py, which is not transcription).
"""

import subprocess
import os
import tempfile
import threading
from pathlib import Path
from typing import Dict, Callable

def transcribe_audio_openai(audio_path: str, language: str = None) -> Dict:
    """Transcribe an audio file with the OpenAI Whisper API — the only STT provider.

    Endpoint/model are config/env driven (OPENAI_API_URL base,
    OPENAI_STT_MODEL, default whisper-1) so an OpenAI-compatible
    endpoint can be pointed elsewhere by config alone.
    """
    try:
        from services.config import config
        api_key = (os.environ.get("OPENAI_API_KEY") or config.api_keys.OPENAI_API_KEY or "").strip()
        base_url = (config.api_endpoints.OPENAI_API_URL or "https://api.openai.com/v1").rstrip("/")
    except Exception as e:
        return {"success": False, "error": f"STT config error: {e}"}
    if not api_key:
        return {"success": False, "error": "OPENAI_API_KEY not configured — OpenAI Whisper is the only STT provider"}
    model = (os.environ.get("OPENAI_STT_MODEL") or "whisper-1").strip() or "whisper-1"
    try:
        import httpx
        with open(audio_path, "rb") as f:
            files = {"file": (os.path.basename(audio_path), f)}
            data = {"model": model}
            if language:
                data["language"] = language
            with httpx.Client(timeout=60.0) as client:
                res = client.post(
                    f"{base_url}/audio/transcriptions",
                    headers={"Authorization": f"Bearer {api_key}"},
                    files=files, data=data,
                )
        if res.status_code == 200:
            return {"success": True, "text": (res.json().get("text") or "").strip(), "engine": "openai-whisper"}
        return {"success": False, "error": f"OpenAI Whisper API error: HTTP {res.status_code}"}
    except Exception as e:
        return {"success": False, "error": str(e)}


class VoiceInput:
    """Voice input service — OpenAI Whisper API is the only STT engine."""

    def __init__(self):
        self.temp_dir = Path(tempfile.gettempdir()) / "jarvis_voice"
        self.temp_dir.mkdir(exist_ok=True)
        self.listening = False
        self.callback = None

    def record_audio(self, duration: int = 5, output_path: str = None) -> Dict:
        """Record audio from microphone."""
        try:
            if not output_path:
                output_path = str(self.temp_dir / "recording.wav")

            # Try arecord (ALSA - most common on Linux)
            result = subprocess.run(
                ["arecord", "-d", str(duration), "-f", "S16_LE", "-r", "16000", "-c", "1", output_path],
                capture_output=True, timeout=duration + 5
            )

            if result.returncode == 0 and os.path.exists(output_path):
                return {"success": True, "path": output_path, "duration": duration}

            # Try parecord (PulseAudio)
            result = subprocess.run(
                ["parecord", "--format=s16le", "--rate=16000", "--channels=1", output_path],
                capture_output=True, timeout=duration + 5
            )

            if result.returncode == 0 and os.path.exists(output_path):
                return {"success": True, "path": output_path, "duration": duration}

            # Try sox (Sound eXchange)
            result = subprocess.run(
                ["sox", "-d", "-r", "16000", "-c", "1", "-b", "16", output_path, "trim", "0", str(duration)],
                capture_output=True, timeout=duration + 5
            )

            if result.returncode == 0 and os.path.exists(output_path):
                return {"success": True, "path": output_path, "duration": duration}

            return {"success": False, "error": "No recording tool available. Install: sudo apt install alsa-utils"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def speech_to_text(self, audio_path: str = None, language: str = "ur") -> Dict:
        """Convert audio to text using available STT engine."""
        try:
            if not audio_path:
                audio_path = str(self.temp_dir / "recording.wav")

            if not os.path.exists(audio_path):
                return {"success": False, "error": "No audio file found"}

            # OpenAI Whisper API — the only STT provider
            return transcribe_audio_openai(audio_path, language)
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _transcribe_audio_data(self, audio, language: str = "ur") -> Dict:
        """Transcribe a SpeechRecognition AudioData object via OpenAI Whisper."""
        try:
            tmp_path = str(self.temp_dir / "sr_audio.wav")
            with open(tmp_path, "wb") as f:
                f.write(audio.get_wav_data())
            return transcribe_audio_openai(tmp_path, language)
        except Exception as e:
            return {"success": False, "error": str(e)}

    def listen_continuous(self, callback, language: str = "ur") -> Dict:
        """Listen continuously and call callback with transcribed text."""
        try:
            import speech_recognition as sr

            recognizer = sr.Recognizer()
            mic = sr.Microphone()

            with mic as source:
                recognizer.adjust_for_ambient_noise(source, duration=1)

            def listen_loop():
                while True:
                    try:
                        with mic as source:
                            audio = recognizer.listen(source, timeout=10, phrase_time_limit=10)

                        # OpenAI Whisper API — the only STT provider
                        result = self._transcribe_audio_data(audio, language)
                        if result and result.get("success") and result.get("text"):
                            callback(result["text"])

                    except sr.WaitTimeoutError:
                        continue
                    except Exception as e:
                        print(f"Voice error: {e}")
                        continue

            import threading
            thread = threading.Thread(target=listen_loop, daemon=True)
            thread.start()

            return {"success": True, "message": "Continuous listening started"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_available_engines(self) -> Dict:
        """OpenAI Whisper API is the only STT engine — available iff the key is set."""
        available = bool(os.environ.get("OPENAI_API_KEY"))
        if not available:
            try:
                from services.config import config
                available = bool(config.api_keys.OPENAI_API_KEY)
            except Exception:
                pass
        return {"openai-whisper": available}

    # ==========================================
    # DESKTOP SPECIFIC FEATURES
    # ==========================================

    def start_desktop_listener(self, callback: Callable, language: str = "ur") -> Dict:
        """Start continuous voice listener for desktop."""
        try:
            import speech_recognition as sr

            recognizer = sr.Recognizer()
            mic = sr.Microphone()

            # Adjust for ambient noise
            with mic as source:
                recognizer.adjust_for_ambient_noise(source, duration=1)

            self.listening = True
            self.callback = callback

            def listen_loop():
                print("[Voice] Desktop listener started. Say something...")
                while self.listening:
                    try:
                        with mic as source:
                            audio = recognizer.listen(source, timeout=5, phrase_time_limit=10)

                        # OpenAI Whisper API — the only STT provider
                        result = self._transcribe_audio_data(audio, language)
                        if result and result.get("success") and result.get("text"):
                            text = result["text"]
                            print(f"[Voice] Heard: {text}")
                            callback(text)
                            continue

                    except sr.WaitTimeoutError:
                        continue
                    except sr.UnknownValueError:
                        continue
                    except Exception as e:
                        print(f"[Voice] Error: {e}")
                        continue

            thread = threading.Thread(target=listen_loop, daemon=True)
            thread.start()

            return {"success": True, "message": "Desktop voice listener started"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def stop_desktop_listener(self) -> Dict:
        """Stop continuous voice listener."""
        self.listening = False
        return {"success": True, "message": "Desktop voice listener stopped"}

    def get_mic_status(self) -> Dict:
        """Check if microphone is available."""
        try:
            import pyaudio
            pa = pyaudio.PyAudio()
            device_count = pa.get_device_count()
            input_devices = []
            for i in range(device_count):
                info = pa.get_device_info_by_index(i)
                if info.get("maxInputChannels", 0) > 0:
                    input_devices.append({
                        "index": i,
                        "name": info.get("name", ""),
                        "channels": info.get("maxInputChannels", 0)
                    })
            pa.terminate()
            return {"success": True, "available": device_count > 0, "devices": input_devices}
        except ImportError:
            # Fallback - check with arecord
            result = subprocess.run(["arecord", "-l"], capture_output=True, text=True)
            return {"success": True, "available": "card" in result.stdout, "devices": result.stdout}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def test_mic(self) -> Dict:
        """Test microphone by recording 2 seconds."""
        try:
            test_path = str(self.temp_dir / "test_mic.wav")
            result = self.record_audio(duration=2, output_path=test_path)
            if result.get("success"):
                # Check file size
                size = os.path.getsize(test_path)
                os.remove(test_path)
                return {"success": True, "mic_working": size > 1000, "file_size": size}
            return {"success": False, "error": "Mic test failed"}
        except Exception as e:
            return {"success": False, "error": str(e)}


# Singleton instance
voice_input = VoiceInput()
