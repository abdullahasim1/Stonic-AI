"""
Voice Activity Detection (VAD) — Background Noise Filter
========================================================
Simple energy-based VAD for filtering background noise during voice input.
Detects speech segments by analyzing audio energy levels.
"""

import struct
import math
from typing import Optional


class VoiceActivityDetector:
    """Simple energy-based voice activity detection."""

    def __init__(self, threshold_db: float = -35.0, min_speech_ms: int = 300, min_silence_ms: int = 800):
        self.threshold_db = threshold_db
        self.min_speech_ms = min_speech_ms
        self.min_silence_ms = min_silence_ms
        self._speaking = False
        self._speech_start = 0.0
        self._silence_start = 0.0

    def _compute_energy_db(self, audio_chunk: bytes, sample_width: int = 2) -> float:
        """Compute RMS energy in dB from raw audio bytes."""
        if len(audio_chunk) < sample_width:
            return -100.0
        n_samples = len(audio_chunk) // sample_width
        if sample_width == 2:
            fmt = f"<{n_samples}h"
        else:
            fmt = f"<{n_samples}b"
        try:
            samples = struct.unpack(fmt, audio_chunk[:n_samples * sample_width])
        except struct.error:
            return -100.0
        if not samples:
            return -100.0
        rms = math.sqrt(sum(s * s for s in samples) / len(samples))
        if rms == 0:
            return -100.0
        return 20 * math.log10(rms / 32768.0)

    def is_speech(self, audio_chunk: bytes, sample_width: int = 2) -> bool:
        """Check if audio chunk contains speech (above energy threshold)."""
        energy_db = self._compute_energy_db(audio_chunk, sample_width)
        return energy_db > self.threshold_db

    def process_chunk(self, audio_chunk: bytes, sample_width: int = 2, sample_rate: int = 16000) -> dict:
        """
        Process an audio chunk and return VAD state.
        Returns: {is_speech: bool, energy_db: float, speech_duration_ms: float, state: str}
        """
        energy_db = self._compute_energy_db(audio_chunk, sample_width)
        is_speech = energy_db > self.threshold_db
        chunk_duration_ms = (len(audio_chunk) / (sample_rate * sample_width)) * 1000

        import time
        now = time.time() * 1000

        if is_speech:
            if not self._speaking:
                self._speaking = True
                self._speech_start = now
            self._silence_start = now
        else:
            if self._speaking:
                speech_duration = now - self._speech_start
                if speech_duration >= self.min_speech_ms:
                    self._speaking = False

        state = "speech" if self._speaking else "silence"
        speech_duration = (now - self._speech_start) if self._speaking else 0.0

        return {
            "is_speech": is_speech,
            "energy_db": round(energy_db, 2),
            "speech_duration_ms": round(speech_duration, 1),
            "state": state,
        }

    def update_threshold(self, threshold_db: float):
        """Adjust sensitivity."""
        self.threshold_db = threshold_db


vad = VoiceActivityDetector()
