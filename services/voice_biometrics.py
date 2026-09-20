"""
voice_biometrics.py — Stonic voiceprint recognition ("kaun bol raha hai?")

Pipeline:
  Enrollment: 5 audio samples → 256-dim embeddings (resemblyzer) → centroid
  Verify:     live audio → embedding → cosine similarity vs centroid → match %

Storage: data/voiceprint.json (embedding centroid + per-sample embeddings)
Thresholds: match >= 0.80 verified owner | < 0.65 stranger | else uncertain
"""

import os
import json
import time
import base64
import tempfile
import threading
from typing import Optional, Dict, Any, List, Tuple

import numpy as np

from services.config import config

DATA_PATH = os.path.join("data", "voiceprint.json")

SAMPLE_PHRASES = [
    "Hello Stonic, main Abdullah bol raha hoon",
    "Aaj ka mausam kaisa hai Stonic",
    "Suno Stonic, tumhari ek baat poochta hoon",
    "Stonic tum meri best companion ho",
    "Namaste Stonic, system status batao",
]


class VoiceBiometrics:
    """Singleton voiceprint enrollment + verification."""

    def __init__(self):
        self._encoder = None
        self._lock = threading.Lock()
        self._model_loaded = False
        self._voiceprint: Optional[Dict[str, Any]] = None
        self._load()

    # ──────────────────────────────────────────────────────────────────
    # Model (lazy — heavy import, load once)
    # ──────────────────────────────────────────────────────────────────

    def _ensure_model(self) -> bool:
        if self._model_loaded:
            return True
        try:
            from resemblyzer import VoiceEncoder
            with self._lock:
                if self._model_loaded:
                    return True
                self._encoder = VoiceEncoder()
                self._model_loaded = True
            return True
        except Exception as e:
            print(f"[VoiceBiometrics] model load error: {e}")
            return False

    # ──────────────────────────────────────────────────────────────────
    # Persistence
    # ──────────────────────────────────────────────────────────────────

    def _load(self):
        try:
            if os.path.exists(DATA_PATH):
                with open(DATA_PATH, "r", encoding="utf-8") as f:
                    self._voiceprint = json.load(f)
        except Exception:
            self._voiceprint = None

    def _save(self):
        try:
            os.makedirs(os.path.dirname(DATA_PATH), exist_ok=True)
            with open(DATA_PATH, "w", encoding="utf-8") as f:
                json.dump(self._voiceprint, f)
        except Exception as e:
            print(f"[VoiceBiometrics] save error: {e}")

    # ──────────────────────────────────────────────────────────────────
    # Audio → embedding
    # ──────────────────────────────────────────────────────────────────

    def _embed_wav_file(self, path: str) -> Optional[np.ndarray]:
        """Embed a wav file → 256-dim vector."""
        if not self._ensure_model():
            return None
        try:
            from resemblyzer import preprocess_wav
            wav = preprocess_wav(path)
            if len(wav) < 16000 * 1.0:  # < 1s speech
                return None
            return self._encoder.embed_utterance(wav)
        except Exception as e:
            print(f"[VoiceBiometrics] embed error: {e}")
            return None

    def _embed_pcm(self, pcm_bytes: bytes, sample_rate: int = 24000) -> Optional[np.ndarray]:
        """Embed raw 16-bit mono PCM (from browser mic) → 256-dim vector."""
        if not self._ensure_model():
            return None
        try:
            import wave
            import io
            buf = io.BytesIO()
            with wave.open(buf, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(sample_rate)
                wf.writeframes(pcm_bytes)
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                tmp.write(buf.getvalue())
                tmp_path = tmp.name
            try:
                return self._embed_wav_file(tmp_path)
            finally:
                os.unlink(tmp_path)
        except Exception as e:
            print(f"[VoiceBiometrics] pcm embed error: {e}")
            return None

    # ──────────────────────────────────────────────────────────────────
    # Enrollment
    # ──────────────────────────────────────────────────────────────────

    def status(self) -> Dict[str, Any]:
        enrolled = bool(self._voiceprint and self._voiceprint.get("samples"))
        return {
            "enrolled": enrolled,
            "sample_count": len(self._voiceprint.get("samples", [])) if enrolled else 0,
            "enrolled_at": self._voiceprint.get("enrolled_at") if enrolled else None,
            "phrase": SAMPLE_PHRASES[0] if not enrolled else self._voiceprint.get("last_phrase"),
        }

    async def enroll_from_base64(self, audio_b64: str, mime_type: str = "audio/wav") -> Dict[str, Any]:
        """Add one enrollment sample (browser records phrase, sends b64)."""
        import asyncio
        try:
            pcm = base64.b64decode(audio_b64)
        except Exception:
            return {"success": False, "error": "Invalid audio data"}

        # webm from browser → decode via ffmpeg-free path: try as wav first
        embedding = await asyncio.to_thread(self._embed_pcm, pcm) if mime_type in ("audio/wav", "audio/L16", "audio/pcm") else None
        if embedding is None and "webm" in (mime_type or ""):
            # write webm to temp and use librosa/soundfile fallback
            embedding = await asyncio.to_thread(self._embed_any_format, audio_b64, mime_type)

        if embedding is None:
            return {"success": False, "error": "Could not extract voice — bolna shuru karne se pehle 1 sec chup raho aur phir bolo"}

        vp = self._voiceprint or {"samples": []}
        samples: List[List[float]] = vp.get("samples", [])
        samples.append([float(x) for x in embedding])

        # Centroid = average of all samples
        centroid = list(np.mean(np.array(samples), axis=0))

        vp["samples"] = samples
        vp["centroid"] = centroid
        vp["enrolled_at"] = time.time()
        vp["sample_count"] = len(samples)
        vp["last_phrase"] = SAMPLE_PHRASES[min(len(samples), len(SAMPLE_PHRASES) - 1)]
        self._voiceprint = vp
        self._save()

        remaining = 5 - len(samples)
        return {
            "success": True,
            "sample_count": len(samples),
            "remaining": max(0, remaining),
            "complete": remaining <= 0,
            "next_phrase": SAMPLE_PHRASES[min(len(samples), len(SAMPLE_PHRASES) - 1)] if remaining > 0 else None,
        }

    def _embed_any_format(self, audio_b64: str, mime_type: str) -> Optional[np.ndarray]:
        """Fallback embed for webm/other formats via ffmpeg → wav → resemblyzer."""
        if not self._ensure_model():
            return None
        import subprocess
        ext = ".webm" if "webm" in (mime_type or "") else ".ogg" if "ogg" in (mime_type or "") else ".audio"
        src_path = None
        wav_path = None
        try:
            with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
                tmp.write(base64.b64decode(audio_b64))
                src_path = tmp.name
            wav_path = src_path + ".wav"
            subprocess.run(
                ["ffmpeg", "-y", "-i", src_path, "-ar", "16000", "-ac", "1", "-f", "wav", wav_path],
                capture_output=True, timeout=10,
            )
            if not os.path.exists(wav_path):
                return None
            return self._embed_wav_file(wav_path)
        except Exception as e:
            print(f"[VoiceBiometrics] any-format embed error: {e}")
            return None
        finally:
            if src_path and os.path.exists(src_path):
                os.unlink(src_path)
            if wav_path and os.path.exists(wav_path):
                os.unlink(wav_path)

    def reset(self) -> Dict[str, Any]:
        """Delete voiceprint (re-enroll from scratch)."""
        self._voiceprint = None
        try:
            if os.path.exists(DATA_PATH):
                os.unlink(DATA_PATH)
        except Exception:
            pass
        return {"success": True, "enrolled": False}

    # ──────────────────────────────────────────────────────────────────
    # Verification
    # ──────────────────────────────────────────────────────────────────

    async def verify_base64(self, audio_b64: str, mime_type: str = "audio/wav") -> Dict[str, Any]:
        """Verify speaker identity from live audio. Returns match verdict."""
        import asyncio
        if not self._voiceprint or not self._voiceprint.get("centroid"):
            return {"verified": None, "score": 0.0, "error": "No voiceprint enrolled"}

        pcm = None
        try:
            pcm = base64.b64decode(audio_b64)
        except Exception:
            return {"verified": None, "score": 0.0, "error": "Invalid audio"}

        embedding = None
        if mime_type in ("audio/wav", "audio/L16", "audio/pcm"):
            embedding = await asyncio.to_thread(self._embed_pcm, pcm)
        if embedding is None:
            embedding = await asyncio.to_thread(self._embed_any_format, audio_b64, mime_type)
        if embedding is None:
            return {"verified": None, "score": 0.0, "error": "Audio too short ya voice clear nahi"}

        centroid = np.array(self._voiceprint["centroid"])
        score = float(np.dot(embedding, centroid) / (np.linalg.norm(embedding) * np.linalg.norm(centroid)))

        # Decision thresholds
        if score >= 0.80:
            verdict = "owner"       # Abdullah verified
        elif score >= 0.65:
            verdict = "uncertain"  # unclear — treat as owner but low trust
        else:
            verdict = "stranger"    # definitely not Abdullah

        return {
            "verified": verdict == "owner",
            "verdict": verdict,
            "score": round(score, 3),
            "is_owner": verdict in ("owner", "uncertain"),
        }

    def verify_embedding_sync(self, embedding: np.ndarray) -> Dict[str, Any]:
        """Sync verify from a precomputed embedding (internal use)."""
        if not self._voiceprint or not self._voiceprint.get("centroid") or embedding is None:
            return {"verified": None, "score": 0.0}
        centroid = np.array(self._voiceprint["centroid"])
        score = float(np.dot(embedding, centroid) / (np.linalg.norm(embedding) * np.linalg.norm(centroid)))
        return {
            "verified": score >= 0.80,
            "verdict": "owner" if score >= 0.80 else ("uncertain" if score >= 0.65 else "stranger"),
            "score": round(score, 3),
            "is_owner": score >= 0.65,
        }


# Singleton
voice_biometrics = VoiceBiometrics()
