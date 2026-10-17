"""
Media generation hooks — the AI can create images (and later audio/video).

Provider interface; ships an OpenAI-compatible images adapter.
Env: MEDIA_IMAGE_PROVIDER=openai_compatible, MEDIA_IMAGE_BASE_URL,
     MEDIA_IMAGE_API_KEY, MEDIA_IMAGE_MODEL.

Cost-incurring, so autonomous use is confirmation-gated by the risk engine
(unknown tools classify as cautious). No key in code, ever.
"""

import base64
import os
import time
from pathlib import Path
from typing import Any, Dict, Optional

import httpx

DATA_DIR = Path(__file__).parent.parent / "data"
GEN_DIR = DATA_DIR / "generated"

PROVIDER = os.environ.get("MEDIA_IMAGE_PROVIDER", "disabled").strip().lower()
BASE_URL = os.environ.get("MEDIA_IMAGE_BASE_URL", "https://api.openai.com/v1").rstrip("/")
API_KEY = os.environ.get("MEDIA_IMAGE_API_KEY", "")
MODEL = os.environ.get("MEDIA_IMAGE_MODEL", "dall-e-3")


def _configured() -> bool:
    return PROVIDER == "openai_compatible" and bool(API_KEY)


class MediaGen:
    """Generate images via a configured provider. Env-configured, risk-aware."""

    def status(self) -> Dict[str, Any]:
        return {
            "provider": PROVIDER,
            "configured": _configured(),
            "model": MODEL if _configured() else None,
            "output_dir": str(GEN_DIR),
        }

    def generate_image(
        self,
        prompt: str,
        size: str = "1024x1024",
        filename: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Generate an image from a prompt; saves to data/generated/. Returns the path."""
        prompt = (prompt or "").strip()
        if not prompt:
            return {"success": False, "error": "prompt is required"}
        if PROVIDER != "openai_compatible" or not _configured():
            return {
                "success": False,
                "error": ("Image generation not configured. Set MEDIA_IMAGE_PROVIDER=openai_compatible, "
                          "MEDIA_IMAGE_BASE_URL, MEDIA_IMAGE_API_KEY, MEDIA_IMAGE_MODEL."),
            }
        try:
            r = httpx.post(
                f"{BASE_URL}/images/generations",
                headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
                json={"model": MODEL, "prompt": prompt[:1000], "size": size, "n": 1},
                timeout=120,
            )
            data = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
            if r.status_code >= 400:
                return {"success": False, "error": f"provider {r.status_code}: {str(data)[:300]}"}
            item = (data.get("data") or [{}])[0]
            img_bytes: Optional[bytes] = None
            if item.get("b64_json"):
                img_bytes = base64.b64decode(item["b64_json"])
            elif item.get("url"):
                dl = httpx.get(item["url"], timeout=120)
                dl.raise_for_status()
                img_bytes = dl.content
            if not img_bytes:
                return {"success": False, "error": "provider returned no image data"}
            GEN_DIR.mkdir(parents=True, exist_ok=True)
            safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in (filename or prompt[:40]))[:40]
            path = GEN_DIR / f"{int(time.time())}_{safe or 'image'}.png"
            path.write_bytes(img_bytes)
            return {"success": True, "path": str(path), "bytes": len(img_bytes),
                    "revised_prompt": item.get("revised_prompt", "")[:300]}
        except Exception as e:
            return {"success": False, "error": f"generation failed: {str(e)[:200]}"}


# Global singleton
media_gen = MediaGen()
