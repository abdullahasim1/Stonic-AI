"""
Facebook Integration Service (via Meta Graph API)
Pages, posts, comments, messages, insights.
"""
import os
import httpx
from typing import Optional, Dict, List


class FacebookIntegration:
    """Facebook Graph API — pages, posts, comments, messages."""

    def __init__(self):
        self.access_token = os.getenv("FACEBOOK_ACCESS_TOKEN", "")
        self.page_id = os.getenv("FACEBOOK_PAGE_ID", "")
        self.base_url = "https://graph.facebook.com/v18.0"

    @property
    def is_configured(self) -> bool:
        return bool(self.access_token and self.page_id)

    def get_status(self) -> Dict:
        return {
            "configured": self.is_configured,
            "access_token_set": bool(self.access_token),
            "page_id": self.page_id or "Not set",
        }

    def _params(self, extra: Dict = None) -> Dict:
        p = {"access_token": self.access_token}
        if extra:
            p.update(extra)
        return p

    async def get_page_info(self) -> Dict:
        """Get Facebook page info."""
        if not self.is_configured:
            return {"success": False, "error": "Facebook not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.get(
                    f"{self.base_url}/{self.page_id}",
                    params=self._params({"fields": "id,name,fan_count,followers_count,about,website,category,is_verified"})
                )
                data = res.json()

            if res.status_code == 200 and "id" in data:
                return {"success": True, "page": data}
            else:
                return {"success": False, "error": data.get("error", {}).get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def get_posts(self, limit: int = 10) -> Dict:
        """Get page posts."""
        if not self.is_configured:
            return {"success": False, "error": "Facebook not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.get(
                    f"{self.base_url}/{self.page_id}/posts",
                    params=self._params({"fields": "id,message,created_time,type,permalink_url,full_picture", "limit": limit})
                )
                data = res.json()

            if res.status_code == 200:
                return {"success": True, "posts": data.get("data", [])}
            else:
                return {"success": False, "error": data.get("error", {}).get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def get_post_insights(self, post_id: str) -> Dict:
        """Get insights for a post."""
        if not self.is_configured:
            return {"success": False, "error": "Facebook not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.get(
                    f"{self.base_url}/{post_id}/insights",
                    params=self._params({"metric": "post_impressions,post_engagements,post_reactions_by_type_total"})
                )
                data = res.json()

            if res.status_code == 200:
                return {"success": True, "insights": data.get("data", [])}
            else:
                return {"success": False, "error": data.get("error", {}).get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def get_comments(self, post_id: str, limit: int = 20) -> Dict:
        """Get comments on a post."""
        if not self.is_configured:
            return {"success": False, "error": "Facebook not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.get(
                    f"{self.base_url}/{post_id}/comments",
                    params=self._params({"fields": "id,message,from,created_time,like_count", "limit": limit})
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
            return {"success": False, "error": "Facebook not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.post(
                    f"{self.base_url}/{comment_id}/comments",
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
        """Get page conversations (messages)."""
        if not self.is_configured:
            return {"success": False, "error": "Facebook not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.get(
                    f"{self.base_url}/{self.page_id}/conversations",
                    params=self._params({"fields": "id,participants,unread_count,message_count", "limit": limit})
                )
                data = res.json()

            if res.status_code == 200:
                return {"success": True, "conversations": data.get("data", [])}
            else:
                return {"success": False, "error": data.get("error", {}).get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def send_message(self, recipient_id: str, message: str) -> Dict:
        """Send a message to a conversation."""
        if not self.is_configured:
            return {"success": False, "error": "Facebook not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.post(
                    f"{self.base_url}/{self.page_id}/messages",
                    json=self._params({"recipient": {"id": recipient_id}, "message": {"text": message}})
                )
                data = res.json()

            if res.status_code == 200:
                return {"success": True, "message_id": data.get("message_id", "")}
            else:
                return {"success": False, "error": data.get("error", {}).get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}


facebook = FacebookIntegration()
