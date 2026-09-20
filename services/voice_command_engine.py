"""
Voice Command Engine — Hands-Free System Control
=================================================
Always-listening voice pipeline for Stonic:

  Mic → Vosk (lightweight wake detection, always on)
       → wake word detected ("hey stonic", "suno", "jarvis")
       → record until silence (max MAX_RECORD_SECONDS)
       → Whisper (accurate transcription, English + Roman Urdu friendly)
       → callback to agent (command executed via orchestrator + risk tiers)

Design: runs fully locally on CPU. No audio ever leaves the machine.
"""

import asyncio
import json
import os
import queue
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from services.config import config


class VoiceCommandEngine:
    """Wake-word → record → transcribe → dispatch pipeline."""

    def __init__(self):
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._on_command: Optional[Callable] = None
        self._vosk_model = None
        self._whisper_model = None
        self._whisper_lock = threading.Lock()
        self._last_processed = 0.0
        self._stream_callbacks: list = []
        self._status = {
            "wake_listening": False,
            "recording": False,
            "transcribing": False,
            "stonic_speaking": False,
            "last_wake_word": None,
            "last_transcript": None,
            "last_command_result": None,
            "last_partial_transcript": None,
            "last_barge_in": None,
        }
        self._project_root = Path(__file__).parent.parent

    # ==========================================================================
    # Model loading (lazy)
    # ==========================================================================

    def _load_vosk(self):
        """Load lightweight Vosk model for always-on wake detection."""
        if self._vosk_model is not None:
            return self._vosk_model
        try:
            from vosk import Model, SpkModel  # noqa: F401
            model_path = self._project_root / config.wake_word.VOSK_MODEL_PATH
            if not model_path.exists():
                # Try env absolute path
                alt = Path(config.wake_word.VOSK_MODEL_PATH)
                if alt.exists():
                    model_path = alt
                else:
                    print("[VoiceCommand] Vosk model not found — wake word disabled")
                    return None
            from vosk import Model as VoskModel
            self._vosk_model = VoskModel(str(model_path))
            print("[VoiceCommand] Vosk wake-word model loaded")
            return self._vosk_model
        except Exception as e:
            print(f"[VoiceCommand] Vosk load failed: {e}")
            return None

    def _load_whisper(self):
        """Load Whisper model for accurate command transcription."""
        if self._whisper_model is not None:
            return self._whisper_model
        try:
            import whisper
            with self._whisper_lock:
                if self._whisper_model is None:
                    self._whisper_model = whisper.load_model(
                        config.wake_word.WHISPER_MODEL,
                        device=config.wake_word.WHISPER_DEVICE,
                    )
            print(f"[VoiceCommand] Whisper '{config.wake_word.WHISPER_MODEL}' loaded")
            return self._whisper_model
        except Exception as e:
            print(f"[VoiceCommand] Whisper load failed: {e}")
            return None

    # ==========================================================================
    # Streaming events (partial transcripts, wake words, barge-in)
    # ==========================================================================

    def _emit_stream_event(self, event_type: str, text: str):
        """Emit a voice-stream event to registered UI callbacks."""
        self._status[f"last_{event_type}"] = text
        for cb in self._stream_callbacks:
            try:
                cb(event_type, text)
            except Exception:
                pass

    def on_stream_event(self, callback):
        """Register callback(event_type, text) for live voice events."""
        if callback not in self._stream_callbacks:
            self._stream_callbacks.append(callback)

    def set_speaking(self, speaking: bool):
        """Agent calls this during TTS playback — enables barge-in detection."""
        self._status["stonic_speaking"] = speaking

    # ==========================================================================
    # Lifecycle
    # ==========================================================================

    def start(self, on_command: Callable):
        """
        Start the always-listening pipeline.

        Args:
            on_command: async or sync callable(transcript: str) — will receive
                        each transcribed voice command after the wake word.
        """
        if self._running:
            return {"success": False, "error": "Already running"}
        if not config.wake_word.ENABLED:
            return {"success": False, "error": "Wake word disabled in config"}

        self._on_command = on_command
        self._running = True
        # Preload Whisper in background so the first spoken command doesn't
        # pay the model-load latency (3-5s on first use otherwise)
        threading.Thread(target=self._load_whisper, daemon=True).start()
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()
        return {
            "success": True,
            "message": "Voice command engine started — say 'Hey Stonic' or 'Suno'",
        }

    def stop(self):
        self._running = False
        self._status["wake_listening"] = False
        self._status["recording"] = False
        if self._thread:
            self._thread.join(timeout=3)
            self._thread = None
        return {"success": True, "message": "Voice command engine stopped"}

    # ==========================================================================
    # Main listening loop (runs in background thread)
    # ==========================================================================

    def _run_loop(self):
        """Background loop: PyAudio mic → Vosk wake → record → Whisper."""
        try:
            import pyaudio
        except ImportError:
            print("[VoiceCommand] PyAudio not available")
            self._running = False
            return

        vosk_model = self._load_vosk()
        if vosk_model is None:
            print("[VoiceCommand] No Vosk model — trying speech_recognition fallback")
            self._run_sr_fallback()
            return

        from vosk import KaldiRecognizer

        try:
            audio = pyaudio.PyAudio()
            rate = config.wake_word.VOSK_SAMPLE_RATE
            rec = KaldiRecognizer(vosk_model, rate)
            # Enable partial results for live streaming captions
            rec.SetWords(True)

            stream = audio.open(
                format=pyaudio.paInt16,
                channels=config.wake_word.MIC_CHANNELS,
                rate=rate,
                input=True,
                frames_per_buffer=config.wake_word.MIC_CHUNK,
            )
            self._status["wake_listening"] = True
            print("[VoiceCommand] Always-listening active — waiting for wake word")

            wake_words = [w.lower() for w in config.wake_word.WAKE_WORDS]
            barge_words = ["stop", "ruko", "band", "chup", "quiet", "bas", "khatam"]

            while self._running:
                try:
                    data = stream.read(config.wake_word.MIC_CHUNK, exception_on_overflow=False)
                except Exception:
                    continue

                if rec.AcceptWaveform(data):
                    result_json = json.loads(rec.Result())
                    text = (result_json.get("text") or "").lower().strip()
                else:
                    result_json = json.loads(rec.PartialResult())
                    text = (result_json.get("partial_result") or "").lower().strip()
                    # ── STREAMING: live partial captions to UI ────────────────
                    if text and len(text) >= 2:
                        self._emit_stream_event("partial_transcript", text)
                    # ── BARGE-IN: interrupt Stonic mid-speech ─────────────────
                    if self._status.get("stonic_speaking"):
                        if any(w in text for w in barge_words):
                            self._emit_stream_event("barge_in", text)
                            text = ""
                            continue

                if not text:
                    continue

                # Wake word match (fuzzy: substring match)
                matched = any(w in text for w in wake_words if w)
                if matched and time.time() - self._last_processed > 2.0:
                    self._last_processed = time.time()
                    self._status["last_wake_word"] = text
                    self._emit_stream_event("wake_word", text)
                    print(f"[VoiceCommand] Wake word detected: '{text}'")

                    # Record the actual command after the wake word
                    command_audio = self._record_command(stream, audio, rate)
                    if command_audio:
                        self._transcribe_and_dispatch(command_audio, rate)

            stream.stop_stream()
            stream.close()
            audio.terminate()

        except Exception as e:
            print(f"[VoiceCommand] Loop crashed: {e}")
            self._running = False
            self._status["wake_listening"] = False

    # ==========================================================================
    # Command recording (after wake word)
    # ==========================================================================

    def _record_command(self, stream, audio, rate) -> Optional[bytes]:
        """Record audio until silence or max duration. Returns WAV bytes."""
        try:
            import wave
            import tempfile

            self._status["recording"] = True
            frames = []
            max_frames = int(rate * config.wake_word.MAX_RECORD_SECONDS)
            silence_limit = int(rate * config.wake_word.SILENCE_TIMEOUT_SECONDS)
            silent_frames = 0
            total = 0

            print("[VoiceCommand] Recording command...")

            while total < max_frames and self._running:
                data = stream.read(config.wake_word.MIC_CHUNK, exception_on_overflow=False)
                frames.append(data)
                total += len(data) // 2  # 16-bit mono

                # Simple energy-based silence detection
                import audioop
                rms = audioop.rms(data, 2)
                if rms < config.wake_word.ENERGY_THRESHOLD:
                    silent_frames += config.wake_word.MIC_CHUNK
                    if silent_frames > silence_limit and total > rate // 2:
                        break
                else:
                    silent_frames = 0

            # Encode to in-memory WAV
            tmp_path = None
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                tmp_path = tmp.name
                wf = wave.open(tmp_path, "wb")
                wf.setnchannels(config.wake_word.MIC_CHANNELS)
                wf.setsampwidth(2)
                wf.setframerate(rate)
                wf.writeframes(b"".join(frames))
                wf.close()

            with open(tmp_path, "rb") as f:
                wav_bytes = f.read()
            os.unlink(tmp_path)
            self._status["recording"] = False
            return wav_bytes

        except Exception as e:
            print(f"[VoiceCommand] Record failed: {e}")
            self._status["recording"] = False
            return None

    # ==========================================================================
    # Transcription + dispatch
    # ==========================================================================

    def _transcribe_and_dispatch(self, wav_bytes: bytes, rate: int):
        """Whisper transcribe WAV bytes then dispatch to callback."""
        self._status["transcribing"] = True
        transcript = self._transcribe(wav_bytes)
        self._status["transcribing"] = False
        self._status["last_transcript"] = transcript

        if not transcript or len(transcript.strip()) < 2:
            print("[VoiceCommand] Empty transcript — ignoring")
            return

        print(f"[VoiceCommand] Command heard: '{transcript}'")

        if self._on_command:
            cb = self._on_command
            try:
                if asyncio.iscoroutinefunction(cb):
                    # Schedule on the main event loop
                    if self._loop and self._loop.is_running():
                        asyncio.run_coroutine_threadsafe(cb(transcript), self._loop)
                    else:
                        # Fallback: run fresh loop in thread
                        threading.Thread(
                            target=lambda: asyncio.run(cb(transcript)), daemon=True
                        ).start()
                else:
                    threading.Thread(target=cb, args=(transcript,), daemon=True).start()
            except Exception as e:
                print(f"[VoiceCommand] Dispatch failed: {e}")

    def _transcribe(self, wav_bytes: bytes) -> Optional[str]:
        """Transcribe WAV bytes with local Whisper (with 15s timeout)."""
        model = self._load_whisper()
        if model is None:
            return self._transcribe_sr_fallback(wav_bytes)

        import tempfile
        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                tmp.write(wav_bytes)
                tmp_path = tmp.name

            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(
                    model.transcribe, tmp_path,
                    language=config.wake_word.WHISPER_LANGUAGE,
                    fp16=False,
                )
                result = future.result(timeout=15.0)
            return (result.get("text") or "").strip()

        except concurrent.futures.TimeoutError:
            print("[VoiceCommand] Whisper timed out after 15s")
            return self._transcribe_sr_fallback(wav_bytes)
        except Exception as e:
            print(f"[VoiceCommand] Whisper failed: {e}")
            return self._transcribe_sr_fallback(wav_bytes)
        finally:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.unlink(tmp_path)
                except Exception:
                    pass

    def _transcribe_sr_fallback(self, wav_bytes: bytes) -> Optional[str]:
        """SpeechRecognition + Vosk fallback transcription."""
        try:
            import speech_recognition as sr
            import io

            audio_data = sr.AudioData(wav_bytes, config.wake_word.VOSK_SAMPLE_RATE, 2)
            r = sr.Recognizer()
            text = r.recognize_vosk(audio_data)
            if isinstance(text, str):
                try:
                    return json.loads(text).get("text", "")
                except json.JSONDecodeError:
                    return text
            return str(text)
        except Exception as e:
            print(f"[VoiceCommand] SR fallback failed: {e}")
            return None

    # ==========================================================================
    # Fallback loop (no Vosk model: use SpeechRecognition phrase detection)
    # ==========================================================================

    def _run_sr_fallback(self):
        """Simpler loop using SpeechRecognition's listen + recognize."""
        try:
            import speech_recognition as sr
            r = sr.Recognizer()
            r.energy_threshold = config.wake_word.ENERGY_THRESHOLD
            r.dynamic_energy_threshold = True
            mic = sr.Microphone(sample_rate=config.wake_word.VOSK_SAMPLE_RATE)

            wake_words = [w.lower() for w in config.wake_word.WAKE_WORDS]
            self._status["wake_listening"] = True
            print("[VoiceCommand] SR fallback listening active")

            with mic as source:
                r.adjust_for_ambient_noise(source, duration=1)
                while self._running:
                    try:
                        audio = r.listen(
                            source,
                            timeout=None,
                            phrase_time_limit=config.wake_word.MAX_RECORD_SECONDS,
                        )
                        text = (r.recognize_google(audio) or "").lower()
                        if any(w in text for w in wake_words if w):
                            # Strip wake word and dispatch remainder
                            command = text
                            for w in wake_words:
                                if w in command:
                                    command = command.split(w, 1)[-1]
                                    break
                            command = command.strip(" ,.!?")
                            if len(command) >= 2:
                                self._status["last_transcript"] = command
                                self._dispatch_fallback(command)
                            else:
                                print("[VoiceCommand] Wake word only — waiting for command")
                                # Listen once more for the actual command
                                try:
                                    audio2 = r.listen(source, timeout=5, phrase_time_limit=config.wake_word.MAX_RECORD_SECONDS)
                                    command2 = r.recognize_google(audio2)
                                    if command2:
                                        self._dispatch_fallback(command2)
                                except Exception:
                                    pass
                    except sr.WaitTimeoutError:
                        continue
                    except Exception:
                        continue
        except Exception as e:
            print(f"[VoiceCommand] SR fallback crashed: {e}")
            self._running = False

    def _dispatch_fallback(self, transcript: str):
        self._status["last_transcript"] = transcript
        print(f"[VoiceCommand] Command heard: '{transcript}'")
        if self._on_command:
            cb = self._on_command
            try:
                if asyncio.iscoroutinefunction(cb):
                    if self._loop and self._loop.is_running():
                        asyncio.run_coroutine_threadsafe(cb(transcript), self._loop)
                    else:
                        threading.Thread(
                            target=lambda: asyncio.run(cb(transcript)), daemon=True
                        ).start()
                else:
                    threading.Thread(target=cb, args=(transcript,), daemon=True).start()
            except Exception as e:
                print(f"[VoiceCommand] Dispatch failed: {e}")

    # ==========================================================================
    # Utils
    # ==========================================================================

    def set_event_loop(self, loop: asyncio.AbstractEventLoop):
        """Give the engine the main asyncio loop for safe dispatch."""
        self._loop = loop

    def get_status(self) -> Dict[str, Any]:
        return {
            **self._status,
            "running": self._running,
            "wake_words": config.wake_word.WAKE_WORDS,
            "whisper_model": config.wake_word.WHISPER_MODEL,
        }

    def download_vosk_model(self) -> Dict[str, Any]:
        """Helper: download the small Vosk model (~40MB) if missing."""
        import urllib.request
        import zipfile

        model_dir = self._project_root / "models"
        model_dir.mkdir(exist_ok=True)
        target = model_dir / "vosk-model-small-en-us-0.15"
        if target.exists():
            return {"success": True, "message": "Model already downloaded", "path": str(target)}

        url = "https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip"
        zip_path = model_dir / "vosk-small.zip"
        try:
            print("[VoiceCommand] Downloading Vosk model (~40MB)...")
            urllib.request.urlretrieve(url, zip_path)
            with zipfile.ZipFile(zip_path) as zf:
                zf.extractall(model_dir)
            os.unlink(zip_path)
            return {"success": True, "message": "Vosk model downloaded", "path": str(target)}
        except Exception as e:
            return {"success": False, "error": str(e)}


# Global singleton
voice_command_engine = VoiceCommandEngine()
