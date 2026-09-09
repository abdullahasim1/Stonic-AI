# Image Generator Feature
from typing import Dict
from services.super_features.base import get_db

class ImageGenerator:
    STYLES = {"realistic": "Photorealistic, high detail", "anime": "Anime style, vibrant colors", "oil_painting": "Oil painting style", "cyberpunk": "Cyberpunk neon aesthetic"}

    async def generate(self, prompt: str, style: str = "realistic") -> Dict:
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute("INSERT INTO image_gen_history (prompt, style) VALUES (?, ?)", (prompt, style))
            conn.commit()
            conn.close()
            return {"success": True, "prompt": prompt, "style": style, "message": "Image generation queued"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_styles(self) -> list:
        return [{"name": k, "desc": v} for k, v in self.STYLES.items()]
