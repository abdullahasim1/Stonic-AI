import os
import io
import base64
import uuid
import asyncio
import httpx
from typing import Dict, Any, Optional

class TTSEngine:
    """Multi-Provider Neural Text-to-Speech Engine."""

    VOICE_PRESETS = {
        "jarvis": {
            "edge": "en-US-ChristopherNeural",
            "elevenlabs_id": "pNInz6obpgDQGcFmaJgB", # Adam (deep, authoritative)
            "openai_voice": "onyx",
            "browser_lang": "en-US",
            "pitch": 0.92,
            "rate": 1.05
        },
        "urdu": {
            "edge": "ur-PK-AsadNeural",
            "elevenlabs_id": "ErXwobaYiN019PkySvjV", # Antoni
            "openai_voice": "echo",
            "browser_lang": "ur-PK",
            "pitch": 1.0,
            "rate": 1.0
        },
        "female": {
            "edge": "en-US-JennyNeural",
            "elevenlabs_id": "21m00Tcm4TlvDq8ikWAM", # Rachel
            "openai_voice": "nova",
            "browser_lang": "en-US",
            "pitch": 1.05,
            "rate": 1.0
        }
    }

    @classmethod
    async def synthesize(cls, text: str, voice_key: str = "jarvis") -> Dict[str, Any]:
        """Synthesizes speech using available neural TTS providers."""
        text = text.strip()
        if not text:
            return {"success": False, "error": "Empty text"}

        preset = cls.VOICE_PRESETS.get(voice_key.lower(), cls.VOICE_PRESETS["jarvis"])

        # Detect Urdu characters
        is_urdu = any('\u0600' <= char <= '\u06FF' for char in text)
        if is_urdu:
            preset = cls.VOICE_PRESETS["urdu"]

        elevenlabs_key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
        openai_key = os.environ.get("OPENAI_API_KEY", "").strip()

        # 1. Try ElevenLabs if configured
        if elevenlabs_key:
            audio_base64 = await cls._call_elevenlabs(text, preset["elevenlabs_id"], elevenlabs_key)
            if audio_base64:
                return {
                    "success": True,
                    "provider": "elevenlabs",
                    "audio_base64": audio_base64,
                    "mime_type": "audio/mpeg"
                }

        # 2. Try OpenAI TTS if configured
        if openai_key:
            audio_base64 = await cls._call_openai_tts(text, preset["openai_voice"], openai_key)
            if audio_base64:
                return {
                    "success": True,
                    "provider": "openai",
                    "audio_base64": audio_base64,
                    "mime_type": "audio/mpeg"
                }

        # 3. Try Edge-TTS via python library if available
        try:
            import edge_tts
            edge_voice = preset["edge"]
            communicate = edge_tts.Communicate(text, edge_voice)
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
                    "mime_type": "audio/mpeg"
                }
        except Exception:
            pass

        # 4. Fallback to Browser Neural SpeechSynthesis
        return {
            "success": True,
            "provider": "browser",
            "audio_base64": None,
            "speech_params": {
                "text": text,
                "lang": preset["browser_lang"],
                "pitch": preset["pitch"],
                "rate": preset["rate"],
                "preferred_voices": [
                    "Google UK English Male",
                    "Microsoft Christopher Online (Natural)",
                    "Microsoft Guy Online (Natural)",
                    "Google اردو"
                ]
            }
        }

    @staticmethod
    async def _call_elevenlabs(text: str, voice_id: str, api_key: str) -> Optional[str]:
        try:
            url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
            headers = {
                "xi-api-key": api_key,
                "Content-Type": "application/json",
                "Accept": "audio/mpeg"
            }
            payload = {
                "text": text[:2000],
                "model_id": "eleven_multilingual_v2",
                "voice_settings": {
                    "stability": 0.5,
                    "similarity_boost": 0.8
                }
            }
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.post(url, json=payload, headers=headers)
                if res.status_code == 200:
                    return base64.b64encode(res.content).decode('utf-8')
        except Exception as e:
            print(f"ElevenLabs TTS error: {e}")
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

