"""
Instagram Integration Service (via Meta Graph API)
Posts, stories, insights, comments, DMs.
"""
import os
import httpx
from typing import Optional, Dict, List


class InstagramIntegration:
    """Instagram Graph API — posts, stories, insights, comments."""

    def __init__(self):
        self.access_token = os.getenv("INSTAGRAM_ACCESS_TOKEN", "")
        self.business_account_id = os.getenv("INSTAGRAM_BUSINESS_ACCOUNT_ID", "")
        self.base_url = "https://graph.facebook.com/v18.0"

    @property
    def is_configured(self) -> bool:
        return bool(self.access_token and self.business_account_id)

    def get_status(self) -> Dict:
        return {
            "configured": self.is_configured,
            "access_token_set": bool(self.access_token),
            "business_account_id": self.business_account_id or "Not set",
        }

    def _params(self, extra: Dict = None) -> Dict:
        p = {"access_token": self.access_token}
        if extra:
            p.update(extra)
        return p

    async def get_profile(self) -> Dict:
        """Get Instagram business profile."""
        if not self.is_configured:
            return {"success": False, "error": "Instagram not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.get(
                    f"{self.base_url}/{self.business_account_id}",
                    params=self._params({"fields": "id,username,name,biography,followers_count,follows_count,media_count,profile_picture_url,website"})
                )
                data = res.json()

            if res.status_code == 200 and "id" in data:
                return {"success": True, "profile": data}
            else:
                return {"success": False, "error": data.get("error", {}).get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def get_media(self, limit: int = 10, media_type: str = "") -> Dict:
        """Get recent media posts."""
        if not self.is_configured:
            return {"success": False, "error": "Instagram not configured"}

        fields = "id,caption,media_type,media_url,thumbnail_url,timestamp,like_count,comments_count,permalink"
        params = self._params({"fields": fields, "limit": limit})
        if media_type:
            params["fields"] += f"&media_type={media_type}"

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.get(
                    f"{self.base_url}/{self.business_account_id}/media",
                    params=params
                )
                data = res.json()

            if res.status_code == 200:
                return {"success": True, "media": data.get("data", [])}
            else:
                return {"success": False, "error": data.get("error", {}).get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def get_stories(self) -> Dict:
        """Get current stories."""
        if not self.is_configured:
            return {"success": False, "error": "Instagram not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.get(
                    f"{self.base_url}/{self.business_account_id}/stories",
                    params=self._params({"fields": "id,media_type,media_url,timestamp,permalink"})
                )
                data = res.json()

            if res.status_code == 200:
                return {"success": True, "stories": data.get("data", [])}
            else:
                return {"success": False, "error": data.get("error", {}).get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def get_insights(self, media_id: str = None, period: str = "day") -> Dict:
        """Get account or media insights."""
        if not self.is_configured:
            return {"success": False, "error": "Instagram not configured"}

        target = media_id or self.business_account_id
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.get(
                    f"{self.base_url}/{target}/insights",
                    params=self._params({"metric": "impressions,reach,profile_views", "period": period})
                )
                data = res.json()

            if res.status_code == 200:
                return {"success": True, "insights": data.get("data", [])}
            else:
                return {"success": False, "error": data.get("error", {}).get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def get_comments(self, media_id: str) -> Dict:
        """Get comments on a media post."""
        if not self.is_configured:
            return {"success": False, "error": "Instagram not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.get(
                    f"{self.base_url}/{media_id}/comments",
                    params=self._params({"fields": "id,text,username,timestamp,like_count"})
                )
                data = res.json()

            if res.status_code == 200:
                return {"success": True, "comments": data.get("data", [])}
            else:
                return {"success": False, "error": data.get("error", {}).get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def reply_comment(self, comment_id: str, message: str) -> Dict:
        """Reply to a comment."""
        if not self.is_configured:
            return {"success": False, "error": "Instagram not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.post(
                    f"{self.base_url}/{comment_id}/replies",
                    json=self._params({"message": message})
                )
                data = res.json()

            if res.status_code == 200:
                return {"success": True, "reply_id": data.get("id", "")}
            else:
                return {"success": False, "error": data.get("error", {}).get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def get_conversations(self, limit: int = 10) -> Dict:
        """Get DM conversations."""
        if not self.is_configured:
            return {"success": False, "error": "Instagram not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.get(
                    f"{self.base_url}/{self.business_account_id}/conversations",
                    params=self._params({"fields": "id,participants,message_count,unread_count", "limit": limit})
                )
                data = res.json()

            if res.status_code == 200:
                return {"success": True, "conversations": data.get("data", [])}
            else:
                return {"success": False, "error": data.get("error", {}).get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}


instagram = InstagramIntegration()
