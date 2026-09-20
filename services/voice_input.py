"""
services/voice_input.py
=======================
Voice Input Service — Speech to Text
Allows user to speak instead of typing.
Works on both Desktop and Mobile.
"""

import subprocess
import os
import tempfile
import json
import threading
import signal
from pathlib import Path
from typing import Dict, Optional, Callable

class VoiceInput:
    """Voice input service using various STT engines."""

    def __init__(self):
        self.temp_dir = Path(tempfile.gettempdir()) / "jarvis_voice"
        self.temp_dir.mkdir(exist_ok=True)
        self.listening = False
        self.callback = None
        self._whisper_model = None  # Cache Whisper model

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

            # Try Whisper (OpenAI)
            result = self._try_whisper(audio_path, language)
            if result.get("success"):
                return result

            # Try Vosk
            result = self._try_vosk(audio_path, language)
            if result.get("success"):
                return result

            # Try Google Speech Recognition
            result = self._try_google_stt(audio_path, language)
            if result.get("success"):
                return result

            return {"success": False, "error": "No STT engine available"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _try_whisper(self, audio_path: str, language: str) -> Dict:
        """Try OpenAI Whisper for STT (cached model)."""
        try:
            import whisper
            if self._whisper_model is None:
                print("[VoiceInput] Loading Whisper model (first time only)...")
                self._whisper_model = whisper.load_model("base")
                print("[VoiceInput] Whisper model loaded and cached.")
            result = self._whisper_model.transcribe(audio_path, language=language)
            return {"success": True, "text": result["text"], "engine": "whisper"}
        except ImportError:
            return {"success": False, "error": "Whisper not installed"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _try_vosk(self, audio_path: str, language: str) -> Dict:
        """Try Vosk for STT."""
        try:
            import vosk
            import wave

            wf = wave.open(audio_path, "rb")
            if wf.getsampwidth() != 2 or wf.getframerate() != 16000:
                return {"success": False, "error": "Audio format not supported for Vosk"}

            model_lang = "vosk-model-small-urdu-0.22" if language == "ur" else "vosk-model-small-en-us-0.15"
            model = vosk.Model(model_lang)
            rec = vosk.KaldiRecognizer(model, wf.getframerate())

            while True:
                data = wf.readframes(4000)
                if len(data) == 0:
                    break
                rec.AcceptWaveform(data)

            result = json.loads(rec.FinalResult())
            return {"success": True, "text": result.get("text", ""), "engine": "vosk"}
        except ImportError:
            return {"success": False, "error": "Vosk not installed"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _try_google_stt(self, audio_path: str, language: str) -> Dict:
        """Try Google Speech Recognition (free, no API key)."""
        try:
            import speech_recognition as sr

            recognizer = sr.Recognizer()
            with sr.AudioFile(audio_path) as source:
                audio = recognizer.record(source)

            # Use Google's free speech recognition
            lang_code = "ur-PK" if language == "ur" else "en-US"
            text = recognizer.recognize_google(audio, language=lang_code)
            return {"success": True, "text": text, "engine": "google"}
        except ImportError:
            return {"success": False, "error": "speech_recognition not installed"}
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

                        # Try Google STT
                        lang_code = "ur-PK" if language == "ur" else "en-US"
                        text = recognizer.recognize_google(audio, language=lang_code)
                        callback(text)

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
        """Check which STT engines are available."""
        engines = {}

        try:
            import whisper
            engines["whisper"] = True
        except ImportError:
            engines["whisper"] = False

        try:
            import vosk
            engines["vosk"] = True
        except ImportError:
            engines["vosk"] = False

        try:
            import speech_recognition
            engines["google"] = True
        except ImportError:
            engines["google"] = False

        return engines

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

                        # Try Google STT
                        lang_code = "ur-PK" if language == "ur" else "en-US"
                        text = recognizer.recognize_google(audio, language=lang_code)
                        print(f"[Voice] Heard: {text}")
                        callback(text)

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
