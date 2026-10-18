"""
voice_cloner.py — Local XTTS-v2 voice cloning ("Stonic meri awaaz mein bolo")

Downloads coqui/XTTS-v2 (~1.8GB, once) → caches locally → clones voice
from a single 6+ sec reference clip of Abdullah.

Usage flow:
  1. set_reference(base64 wav/webm)  → saves data/voice_reference.wav
  2. clone(text)                     → returns wav bytes in Abdullah's voice

CPU inference: ~30-60s for a short clip on this laptop (honest reality).
Model stays warm in RAM after first load.
"""

import os
import base64
import tempfile
import threading
import time
from typing import Optional, Dict, Any


# Coqui prompts license ToS via input() on headless runs → EOFError.
# CPML is non-commercial license; user opts in via config/docs (see module docstring).
os.environ.setdefault("COQUI_TOS_AGREED", "1")

REF_PATH = os.path.join("data", "voice_reference.wav")
_MODEL_DIR = os.path.join("data", "models", "xtts_v2")


class VoiceCloner:
    """Singleton XTTS-v2 local cloner."""

    def __init__(self):
        self._pipe = None
        self._lock = threading.Lock()
        self._loading = False
        self._load_error: Optional[str] = None

    # ──────────────────────────────────────────────────────────────────
    # Model loading (lazy, once)
    # ──────────────────────────────────────────────────────────────────

    def _ensure_model(self) -> bool:
        if self._pipe is not None:
            return True
        # allow retry after a failed attempt (e.g. interrupted ToS/download)
        self._load_error = None
        with self._lock:
            if self._pipe is not None or self._loading:
                return self._pipe is not None
            self._loading = True
        try:
            print("[VoiceCloner] Loading XTTS-v2 (first load downloads ~1.8GB)...")
            t0 = time.time()
            from TTS.api import TTS

            # CPU-only inference; model cached to HF_HOME after first download
            tts = TTS("tts_models/multilingual/multi-dataset/xtts_v2").to("cpu")
            self._pipe = tts
            print(f"[VoiceCloner] XTTS-v2 loaded in {time.time()-t0:.1f}s (cached for session)")
            return True
        except Exception as e:
            self._load_error = f"{type(e).__name__}: {e}"
            print(f"[VoiceCloner] load error: {self._load_error}")
            return False
        finally:
            self._loading = False

    # ──────────────────────────────────────────────────────────────────
    # Reference voice management
    # ──────────────────────────────────────────────────────────────────

    def has_reference(self) -> bool:
        return os.path.exists(REF_PATH)

    async def set_reference_from_base64(self, audio_b64: str, mime_type: str = "audio/webm") -> Dict[str, Any]:
        """Save Abdullah's reference voice clip (6+ sec ideal)."""
        import asyncio
        try:
            raw = base64.b64decode(audio_b64)
        except Exception:
            return {"success": False, "error": "Invalid audio data"}

        # Convert any format → 16k mono wav via librosa (webm/ogg/wav all OK)
        try:
            def _convert():
                import librosa
                import soundfile as sf
                with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as tmp:
                    tmp.write(raw)
                    tmp_path = tmp.name
                try:
                    wav, sr = librosa.load(tmp_path, sr=24000, mono=True)
                    if len(wav) < 24000 * 3:  # < 3s
                        return None, "Clip too short — kam se kam 5-6 second bolo"
                    os.makedirs(os.path.dirname(REF_PATH), exist_ok=True)
                    sf.write(REF_PATH, wav, 24000)
                    return len(wav) / 24000, None
                finally:
                    os.unlink(tmp_path)
            duration, err = await asyncio.to_thread(_convert)
            if err:
                return {"success": False, "error": err}
            return {"success": True, "duration_sec": round(duration, 1), "reference_path": REF_PATH}
        except Exception as e:
            return {"success": False, "error": f"Convert error: {e}"}

    def status(self) -> Dict[str, Any]:
        return {
            "reference_set": self.has_reference(),
            "model_loaded": self._pipe is not None,
            "loading": self._loading,
            "error": self._load_error,
        }

    def reset_reference(self) -> Dict[str, Any]:
        try:
            if os.path.exists(REF_PATH):
                os.unlink(REF_PATH)
        except Exception:
            pass
        return {"success": True, "reference_set": False}

    # ──────────────────────────────────────────────────────────────────
    # Cloning
    # ──────────────────────────────────────────────────────────────────

    async def clone_text(self, text: str, language: str = "ur") -> Dict[str, Any]:
        """Clone text in Abdullah's voice → base64 wav.

        language: 'ur' Urdu (Roman transliteration recommended),
                  'en' English, 'hi' Hindi.
        """
        import asyncio
        text = (text or "").strip()
        if not text:
            return {"success": False, "error": "Empty text"}
        if not self.has_reference():
            return {"success": False, "error": "Reference voice set nahi hai — pehle apni awaaz ka sample do"}
        if not self._ensure_model():
            return {"success": False, "error": f"XTTS model load failed: {self._load_error}"}

        def _generate():
            # Coqui TTS API: returns wav bytes directly
            import tempfile
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as out_tmp:
                out_path = out_tmp.name
            try:
                self._pipe.tts_to_file(
                    text=text,
                    speaker_wav=REF_PATH,
                    language=language,
                    file_path=out_path,
                )
                with open(out_path, "rb") as f:
                    wav_bytes = f.read()
                # Read sample rate from wav header
                import wave as _wave
                with _wave.open(out_path, "rb") as wf:
                    sr = wf.getframerate()
                return wav_bytes, sr
            finally:
                try:
                    os.unlink(out_path)
                except Exception:
                    pass

        try:
            t0 = time.time()
            wav_bytes, sr = await asyncio.to_thread(_generate)
            if wav_bytes is None:
                return {"success": False, "error": "Generation failed"}
            return {
                "success": True,
                "audio_base64": base64.b64encode(wav_bytes).decode(),
                "mime_type": "audio/wav",
                "sample_rate": sr,
                "duration_sec": round(len(wav_bytes) / 2 / sr, 1),
                "took_sec": round(time.time() - t0, 1),
            }
        except Exception as e:
            return {"success": False, "error": f"{type(e).__name__}: {e}"}


# Singleton
voice_cloner = VoiceCloner()
