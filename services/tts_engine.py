import os
import io
import base64
import uuid
import asyncio
import httpx
from typing import Dict, Any, Optional

class TTSEngine:
    """Multi-Provider Neural Text-to-Speech Engine."""

    _failed_voice_ids = set()
    VOICE_PRESETS = {
        "stonic": {
            "edge": "en-US-JennyNeural",  # Crisp, intelligent, natural female AI
            "elevenlabs_id": os.environ.get("STONIC_VOICE_ID", "0mLOQqwA3kovxF1ID7z6"),  # Primary Stonic Voice ID
            "elevenlabs_pool": [
                os.environ.get("STONIC_VOICE_ID", "0mLOQqwA3kovxF1ID7z6"),
                os.environ.get("STONIC_ALT_VOICE_ID", "jqcCZkN6Knx8BJ5TBdYR"),
                os.environ.get("STONIC_VOICE_3_ID", "jdrqQ2ZMWENd1cuRByWG"),
                "21m00Tcm4TlvDq8ikWAM", # Rachel (Official Free Default)
                "EXAVITQu4vr4xnSDxMaL", # Bella (Official Free Default)
                "FGY2WhTYpPnrIDTdsKH5"  # Laura (Official Free Default)
            ],
            "openai_voice": "nova",  # Warm, bright female
            "browser_lang": "en-US",
            "pitch": 1.12,
            "rate": 1.05,
            "preferred_voices": ["Google US English Female", "Microsoft Jenny Online (Natural)", "Samantha", "Victoria", "en-US"]
        },
        "stonic_alt": {
            "edge": "en-US-JennyNeural",
            "elevenlabs_id": os.environ.get("STONIC_ALT_VOICE_ID", "jqcCZkN6Knx8BJ5TBdYR"),  # Voice 2
            "elevenlabs_pool": [
                os.environ.get("STONIC_ALT_VOICE_ID", "jqcCZkN6Knx8BJ5TBdYR"),
                os.environ.get("STONIC_VOICE_3_ID", "jdrqQ2ZMWENd1cuRByWG"),
                os.environ.get("STONIC_VOICE_ID", "0mLOQqwA3kovxF1ID7z6"),
                "21m00Tcm4TlvDq8ikWAM", # Rachel (Official Free Default)
                "EXAVITQu4vr4xnSDxMaL", # Bella (Official Free Default)
                "FGY2WhTYpPnrIDTdsKH5"  # Laura (Official Free Default)
            ],
            "openai_voice": "nova",
            "browser_lang": "en-US",
            "pitch": 1.12,
            "rate": 1.05,
            "preferred_voices": ["Google US English Female", "Microsoft Jenny Online (Natural)", "Samantha", "Victoria", "en-US"]
        },
        "stonic_v3": {
            "edge": "en-US-JennyNeural",
            "elevenlabs_id": os.environ.get("STONIC_VOICE_3_ID", "jdrqQ2ZMWENd1cuRByWG"),  # Voice 3
            "elevenlabs_pool": [
                os.environ.get("STONIC_VOICE_3_ID", "jdrqQ2ZMWENd1cuRByWG"),
                os.environ.get("STONIC_VOICE_ID", "0mLOQqwA3kovxF1ID7z6"),
                os.environ.get("STONIC_ALT_VOICE_ID", "jqcCZkN6Knx8BJ5TBdYR")
            ],
            "openai_voice": "nova",
            "browser_lang": "en-US",
            "pitch": 1.12,
            "rate": 1.05,
            "preferred_voices": ["Google US English Female", "Microsoft Jenny Online (Natural)", "Samantha", "Victoria", "en-US"]
        },
        "jarvis": {
            "edge": "en-US-ChristopherNeural",
            "elevenlabs_id": "N2lVS1w4EtoT3dr4eOWO", # Callum (grounded male voice)
            "openai_voice": "onyx",
            "browser_lang": "en-US",
            "pitch": 0.92,
            "rate": 1.05,
            "preferred_voices": ["Google UK English Male", "Microsoft Christopher Online (Natural)"]
        },
        "alice": {
            "edge": "en-GB-SoniaNeural",
            "elevenlabs_id": "Xb7hH8MSUJpSbSDYk0k2", # Alice (executive, clear, confident female)
            "openai_voice": "nova",
            "browser_lang": "en-GB",
            "pitch": 1.04,
            "rate": 1.02,
            "preferred_voices": ["Google UK English Female", "Microsoft Sonia Online (Natural)", "en-GB"]
        },
        "bob": {
            "edge": "en-US-GuyNeural",
            "elevenlabs_id": "N2lVS1w4EtoT3dr4eOWO", # Callum (sharp, tech engineer)
            "openai_voice": "onyx",
            "browser_lang": "en-US",
            "pitch": 0.94,
            "rate": 1.10,
            "preferred_voices": ["Google US English Male", "Microsoft Guy Online (Natural)", "en-US"]
        },
        "carol": {
            "edge": "en-US-AriaNeural",
            "elevenlabs_id": "FGY2WhTYpPnrIDTdsKH5", # Laura (energetic, bright female mobile specialist)
            "openai_voice": "shimmer",
            "browser_lang": "en-US",
            "pitch": 1.16,
            "rate": 1.06,
            "preferred_voices": ["Google US English Female", "Microsoft Aria Online (Natural)", "en-US"]
        },
        "dave": {
            "edge": "en-US-EricNeural",
            "elevenlabs_id": "N2lVS1w4EtoT3dr4eOWO", # Callum (tactical military intelligence)
            "openai_voice": "echo",
            "browser_lang": "en-US",
            "pitch": 0.82,
            "rate": 0.94,
            "preferred_voices": ["Google UK English Male", "Microsoft Eric Online (Natural)", "en-GB"]
        },
        "urdu": {
            "edge": "ur-PK-UzmaNeural", # Sweet, natural female Urdu voice
            "elevenlabs_id": os.environ.get("STONIC_VOICE_ID", "0mLOQqwA3kovxF1ID7z6"), # Primary Stonic Voice ID
            "elevenlabs_pool": [
                os.environ.get("STONIC_VOICE_ID", "0mLOQqwA3kovxF1ID7z6"),
                os.environ.get("STONIC_ALT_VOICE_ID", "jqcCZkN6Knx8BJ5TBdYR"),
                os.environ.get("STONIC_VOICE_3_ID", "jdrqQ2ZMWENd1cuRByWG"),
                "21m00Tcm4TlvDq8ikWAM", # Rachel (Official Free Default)
                "EXAVITQu4vr4xnSDxMaL"  # Bella (Official Free Default)
            ],
            "openai_voice": "nova",
            "browser_lang": "ur-PK",
            "pitch": 1.05,
            "rate": 1.02,
            "preferred_voices": ["Microsoft Uzma Online (Natural)", "Google اردو", "Urdu"]
        },
        "female": {
            "edge": "en-US-JennyNeural",
            "elevenlabs_id": "21m00Tcm4TlvDq8ikWAM", # Rachel
            "openai_voice": "nova",
            "browser_lang": "en-US",
            "pitch": 1.05,
            "rate": 1.0,
            "preferred_voices": ["Google US English Female", "Microsoft Jenny Online (Natural)"]
        }
    }

    EMOTION_PROSODY = {
        "calm": {"edge_rate": "+0%", "edge_pitch": "+0Hz", "pitch": 1.12, "rate": 1.00},
        "happy": {"edge_rate": "+6%", "edge_pitch": "+10Hz", "pitch": 1.20, "rate": 1.06},
        "empathetic": {"edge_rate": "-5%", "edge_pitch": "-5Hz", "pitch": 1.08, "rate": 0.95},
        "curious": {"edge_rate": "+2%", "edge_pitch": "+6Hz", "pitch": 1.16, "rate": 1.02},
        "urgent": {"edge_rate": "+15%", "edge_pitch": "+14Hz", "pitch": 1.22, "rate": 1.14},
        "playful": {"edge_rate": "+5%", "edge_pitch": "+8Hz", "pitch": 1.18, "rate": 1.05}
    }

    ROMAN_URDU_MARKERS = {
        'aap', 'ap', 'main', 'mein', 'hum', 'kya', 'kiya', 'kaise', 'kaisa', 'kaisi',
        'hoon', 'hun', 'hai', 'hain', 'theek', 'thik', 'bohat', 'bht', 'acha', 'achhi',
        'accha', 'shukriya', 'salam', 'ji', 'jee', 'karein', 'karo', 'raha', 'rahi',
        'rahe', 'bilkul', 'fikar', 'fikr', 'dost', 'bhai', 'sunao', 'sunayein', 'yeh',
        'ye', 'woh', 'wo', 'ko', 'se', 'par', 'pe', 'bhi', 'nahi', 'ni', 'na', 'aur',
        'or', 'kuch', 'kxh', 'ab', 'abhi', 'kare', 'karen', 'krna', 'kr', 'wala', 'wali',
        'wale', 'hoga', 'hogi', 'honge', 'chahiye', 'krte', 'krti', 'bol', 'bolti', 'bolte',
        'baat', 'bat', 'khayal', 'rakhein', 'kren', 'humein', 'apka', 'apki', 'apke', 'mera',
        'meri', 'mere', 'tum', 'tumhara', 'tumhari'
    }

    @classmethod
    def detect_language(cls, text: str) -> str:
        """Detects whether text is Urdu (Arabic script or Roman Urdu) vs Pure English."""
        if any('\u0600' <= char <= '\u06FF' for char in text):
            return "urdu"
        words = [w.strip('.,!?;:\"\'()[]{}').lower() for w in text.split()]
        if not words:
            return "english"
        matches = [w for w in words if w in cls.ROMAN_URDU_MARKERS]
        if len(matches) >= 2 or (len(words) > 0 and (len(matches) / len(words)) >= 0.15):
            return "urdu"
        return "english"

    @classmethod
    async def synthesize(cls, text: str, voice_key: str = "stonic", emotion: str = "calm") -> Dict[str, Any]:
        """Synthesizes speech using available neural TTS providers with emotion prosody."""
        text = text.strip()
        if not text:
            return {"success": False, "error": "Empty text"}

        voice_lower = voice_key.lower()
        preset = cls.VOICE_PRESETS.get(voice_lower, cls.VOICE_PRESETS["stonic"])
        emo_key = (emotion or "calm").lower()
        prosody = cls.EMOTION_PROSODY.get(emo_key, cls.EMOTION_PROSODY["calm"])

        # Intelligent accent routing: Pure Urdu (ur-PK-UzmaNeural) vs Pure English (en-US)
        detected_lang = cls.detect_language(text)
        is_urdu_spoken = (detected_lang == "urdu")

        if is_urdu_spoken:
            # Switch to pure Pakistani Urdu voice preset
            preset = cls.VOICE_PRESETS["urdu"]

        elevenlabs_key = os.environ.get("ELEVENLABS_API_KEY", "").strip() or os.environ.get("ELEVEN_API_KEY", "").strip()
        openai_key = os.environ.get("OPENAI_API_KEY", "").strip()

        # When speaking Urdu/Roman Urdu, avoid English ElevenLabs voices to ensure 0% foreign American accent
        if is_urdu_spoken:
            # Directly use Edge-TTS native Pakistani Urdu female voice (ur-PK-UzmaNeural)
            try:
                import edge_tts
                edge_voice = preset["edge"]  # "ur-PK-UzmaNeural"
                communicate = edge_tts.Communicate(
                    text,
                    edge_voice,
                    rate=prosody["edge_rate"],
                    pitch=prosody["edge_pitch"]
                )
                buffer = io.BytesIO()
                async for chunk in communicate.stream():
                    if chunk["type"] == "audio":
                        buffer.write(chunk["data"])
                audio_bytes = buffer.getvalue()
                if audio_bytes:
                    return {
                        "success": True,
                        "provider": "edge-tts",
                        "voice": "ur-PK-UzmaNeural",
                        "accent": "Pakistani Urdu (Authentic)",
                        "audio_base64": base64.b64encode(audio_bytes).decode('utf-8'),
                        "mime_type": "audio/mpeg",
                        "emotion": emotion
                    }
            except Exception as edge_err:
                print(f"Edge-TTS Urdu voice attempt: {edge_err}")

        # 1. Try ElevenLabs for English if configured (with automatic multi-voice failover pool)
        if elevenlabs_key and not is_urdu_spoken:
            voice_pool = preset.get("elevenlabs_pool")
            if not voice_pool:
                voice_pool = [preset.get("elevenlabs_id")] if preset.get("elevenlabs_id") else []

            audio_base64 = None
            for idx, vid in enumerate(voice_pool):
                if not vid or vid in cls._failed_voice_ids:
                    continue
                audio_base64 = await cls._call_elevenlabs(text, vid, elevenlabs_key, emotion=emo_key)
                if audio_base64:
                    if idx > 0:
                        print(f"✓ Voice fallback successful using alternate voice #{idx + 1} ({vid})")
                    return {
                        "success": True,
                        "provider": "elevenlabs",
                        "voice_id": vid,
                        "audio_base64": audio_base64,
                        "mime_type": "audio/mpeg",
                        "emotion": emotion
                    }
                else:
                    if idx < len(voice_pool) - 1:
                        print(f"Voice '{vid}' unavailable, attempting next voice in pool: '{voice_pool[idx + 1]}'...")

            if audio_base64:
                return {
                    "success": True,
                    "provider": "elevenlabs",
                    "audio_base64": audio_base64,
                    "mime_type": "audio/mpeg",
                    "emotion": emotion
                }

        # 2. Try OpenAI TTS if configured
        if openai_key:
            audio_base64 = await cls._call_openai_tts(text, preset["openai_voice"], openai_key)
            if audio_base64:
                return {
                    "success": True,
                    "provider": "openai",
                    "audio_base64": audio_base64,
                    "mime_type": "audio/mpeg",
                    "emotion": emotion
                }

        # 3. Try Edge-TTS via python library if available with dynamic pitch & rate prosody
        try:
            import edge_tts
            edge_voice = preset["edge"]
            communicate = edge_tts.Communicate(
                text,
                edge_voice,
                rate=prosody["edge_rate"],
                pitch=prosody["edge_pitch"]
            )
            buffer = io.BytesIO()
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    buffer.write(chunk["data"])
            audio_bytes = buffer.getvalue()
            if audio_bytes:
                return {
                    "success": True,
                    "provider": "edge-tts",
                    "audio_base64": base64.b64encode(audio_bytes).decode('utf-8'),
                    "mime_type": "audio/mpeg",
                    "emotion": emotion
                }
        except Exception:
            pass

        # 4. Fallback to Browser Neural SpeechSynthesis
        pitch = prosody["pitch"] if voice_lower == "stonic" else preset["pitch"]
        rate = prosody["rate"] if voice_lower == "stonic" else preset["rate"]
        return {
            "success": True,
            "provider": "browser",
            "audio_base64": None,
            "speech_params": {
                "text": text,
                "agent": voice_key.upper(),
                "lang": preset["browser_lang"],
                "pitch": pitch,
                "rate": rate,
                "emotion": emotion,
                "preferred_voices": preset.get("preferred_voices", [
                    "Google US English Female",
                    "Microsoft Jenny Online (Natural)",
                    "Samantha",
                    "Victoria"
                ])
            }
        }

    @classmethod
    async def _call_elevenlabs(cls, text: str, voice_id: str, api_key: str, emotion: str = "calm") -> Optional[str]:
        try:
            url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
            headers = {
                "xi-api-key": api_key,
                "Content-Type": "application/json",
                "Accept": "audio/mpeg"
            }
            emo = (emotion or "calm").lower()
            if emo == "happy":
                stability, similarity, style = 0.32, 0.88, 0.70
            elif emo == "empathetic":
                stability, similarity, style = 0.40, 0.82, 0.55
            elif emo == "urgent":
                stability, similarity, style = 0.28, 0.85, 0.80
            elif emo == "playful":
                stability, similarity, style = 0.30, 0.85, 0.65
            elif emo == "curious":
                stability, similarity, style = 0.42, 0.82, 0.45
            else: # sweet natural baseline
                stability, similarity, style = 0.38, 0.85, 0.50

            payload = {
                "text": text[:2000],
                "model_id": "eleven_multilingual_v2",
                "voice_settings": {
                    "stability": stability,
                    "similarity_boost": similarity,
                    "style": style,
                    "use_speaker_boost": True
                }
            }
            async with httpx.AsyncClient(timeout=12.0) as client:
                res = await client.post(url, json=payload, headers=headers)
                if res.status_code == 200:
                    return base64.b64encode(res.content).decode('utf-8')
                elif res.status_code == 402:
                    cls._failed_voice_ids.add(voice_id)
                    print(f"ElevenLabs notice: Voice '{voice_id}' requires paid plan (402). Cached as unavailable.")
                else:
                    print(f"ElevenLabs TTS returned status {res.status_code} for voice {voice_id}: {res.text[:150]}")
        except Exception as e:
            print(f"ElevenLabs TTS error for voice {voice_id}: {e}")
        return None

    @staticmethod
    async def _call_openai_tts(text: str, voice: str, api_key: str) -> Optional[str]:
        try:
            url = "https://api.openai.com/v1/audio/speech"
            headers = {
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            }
            payload = {
                "model": "tts-1-hd",
                "input": text[:2000],
                "voice": voice
            }
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.post(url, json=payload, headers=headers)
                if res.status_code == 200:
                    return base64.b64encode(res.content).decode('utf-8')
        except Exception as e:
            print(f"OpenAI TTS error: {e}")
        return None

