"""
services/speaker_profiler.py
===========================
Voice-Print & Acoustic Telemetry Speaker Disambiguation (Memory Brain 3.0).
Differentiates between the primary user and secondary guest speakers
(e.g., friends or colleagues) using acoustic telemetry and conversational cues.
"""

import json
import os
import re
from pathlib import Path
from typing import Dict, Optional, Any

PROJECT_ROOT = Path(__file__).parent.parent
PROFILE_FILE = PROJECT_ROOT / "data" / "speaker_profile.json"
USER_NAME = os.environ.get("USER_NAME", "User")

class SpeakerProfiler:
    def __init__(self):
        self.profile = self._load_profile()

    def _load_profile(self) -> Dict:
        if PROFILE_FILE.exists():
            try:
                with open(PROFILE_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {
            "owner_name": USER_NAME,
            "baseline_energy": 0.52,
            "baseline_pitch_var": 0.48,
            "sample_count": 10,
            "guest_history": []
        }

    def _save_profile(self):
        PROFILE_FILE.parent.mkdir(parents=True, exist_ok=True)
        try:
            with open(PROFILE_FILE, "w", encoding="utf-8") as f:
                json.dump(self.profile, f, indent=2)
        except Exception as e:
            print(f"[SpeakerProfiler] Warning: Failed to save profile: {e}")

    def evaluate_speaker(self, telemetry_or_text: Any = None, text_or_telemetry: Any = None, telemetry: Optional[Dict] = None, text: Optional[str] = None) -> Dict:
        """
        Evaluates whether the input originates from the primary user
        or a guest speaker based on verbal self-introduction and acoustic telemetry.
        """
        actual_telemetry = telemetry
        actual_text = text

        for arg in [telemetry_or_text, text_or_telemetry]:
            if isinstance(arg, str) and actual_text is None:
                actual_text = arg
            elif isinstance(arg, dict) and actual_telemetry is None:
                actual_telemetry = arg

        clean_text = (actual_text or "").lower().strip()

        # 1. Semantic cue check: Explicit introduction as someone else
        guest_patterns = [
            r"\bmain\s+([a-zA-Z]+)\s+hoon\b",
            r"\bmera\s+naam\s+([a-zA-Z]+)\s+hai\b",
            r"\bi\s+am\s+([a-zA-Z]+)\b",
            r"\bthis\s+is\s+([a-zA-Z]+)\b",
            r"\byeh\s+([a-zA-Z]+)\s+hai\b"
        ]
        for pattern in guest_patterns:
            match = re.search(pattern, clean_text)
            if match:
                detected_name = match.group(1).capitalize()
                if detected_name.lower() not in ["abdullah", "asim", "owner", "main"]:
                    return {
                        "is_guest": True,
                        "is_primary_user": False,
                        "speaker_name": detected_name,
                        "confidence": 0.96,
                        "reason": f"Self-introduced as '{detected_name}'"
                    }

        # 2. Acoustic Telemetry Analysis (if available)
        if actual_telemetry and isinstance(actual_telemetry, dict):
            energy = float(actual_telemetry.get("energy", 0.5))
            pitch_var = float(actual_telemetry.get("pitch_variance", 0.5))

            base_energy = self.profile.get("baseline_energy", 0.52)
            base_pitch = self.profile.get("baseline_pitch_var", 0.48)

            energy_diff = abs(energy - base_energy)
            pitch_diff = abs(pitch_var - base_pitch)

            # Significant deviation from primary user's acoustic signature
            if pitch_diff > 0.42 or energy_diff > 0.45:
                return {
                    "is_guest": True,
                    "is_primary_user": False,
                    "speaker_name": "Guest / Colleague",
                    "confidence": 0.82,
                    "reason": f"Acoustic deviation (pitch Δ: {pitch_diff:.2f}, energy Δ: {energy_diff:.2f})"
                }
            else:
                # Update owner baseline incrementally
                samples = self.profile.get("sample_count", 10)
                self.profile["baseline_energy"] = round((base_energy * samples + energy) / (samples + 1), 3)
                self.profile["baseline_pitch_var"] = round((base_pitch * samples + pitch_var) / (samples + 1), 3)
                self.profile["sample_count"] = min(samples + 1, 100)
                self._save_profile()

        return {
            "is_guest": False,
            "is_primary_user": True,
            "speaker_name": self.profile.get("owner_name", USER_NAME),
            "confidence": 0.92,
            "reason": "Matches primary user acoustic baseline"
        }

    def format_speaker_prompt_directive(self, eval_result: Dict) -> str:
        """Generates instruction directive for Stonic's prompt if a guest is speaking."""
        if not eval_result or not eval_result.get("is_guest"):
            return ""

        guest_name = eval_result.get("speaker_name", "Guest")
        owner_name = self.profile.get("owner_name", USER_NAME)
        return (
            f"\n[SPEAKER DIRECTIVE - GUEST DETECTED: {guest_name}]\n"
            f"- You are currently interacting with a guest/visitor named '{guest_name}', not {owner_name}.\n"
            f"- Be courteous, polite, helpful, and hospitable in natural Roman Urdu and English.\n"
            f"- DO NOT overwrite or modify {owner_name}'s personal bio-data, daily habits, or core preferences based on this guest's statements.\n"
            f"- If the guest asks questions, answer helpfully while maintaining confidentiality of {owner_name}'s private notes.\n"
        )

    get_speaker_directive = format_speaker_prompt_directive

speaker_profiler = SpeakerProfiler()
