"""
LinkedIn Integration Service (via LinkedIn Marketing API)
Profile, posts, comments, company pages, analytics.
"""
import os
import httpx
from typing import Optional, Dict, List


class LinkedInIntegration:
    """LinkedIn API — profile, posts, comments, company pages."""

    def __init__(self):
        self.access_token = os.getenv("LINKEDIN_ACCESS_TOKEN", "")
        self.person_urn = os.getenv("LINKEDIN_PERSON_URN", "")
        self.organization_id = os.getenv("LINKEDIN_ORGANIZATION_ID", "")
        self.base_url = "https://api.linkedin.com/v2"

    @property
    def is_configured(self) -> bool:
        return bool(self.access_token)

    def get_status(self) -> Dict:
        return {
            "configured": self.is_configured,
            "access_token_set": bool(self.access_token),
            "person_urn": self.person_urn or "Not set",
            "organization_id": self.organization_id or "Not set",
        }

    def _headers(self) -> Dict:
        return {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json",
            "X-Restli-Protocol-Version": "2.0.0"
        }

    async def get_profile(self) -> Dict:
        """Get authenticated user profile."""
        if not self.is_configured:
            return {"success": False, "error": "LinkedIn token not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.get(
                    f"{self.base_url}/userinfo",
                    headers=self._headers()
                )
                data = res.json()

            if res.status_code == 200:
                return {"success": True, "profile": {
                    "id": data.get("sub"),
                    "name": data.get("name"),
                    "email": data.get("email"),
                    "picture": data.get("picture"),
                    "locale": data.get("locale"),
                }}
            else:
                return {"success": False, "error": data.get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def get_posts(self, limit: int = 10) -> Dict:
        """Get user's recent posts."""
        if not self.is_configured:
            return {"success": False, "error": "LinkedIn token not configured"}

        person_urn = self.person_urn or ""
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.get(
                    f"{self.base_url}/posts",
                    params={"q": "authors", "authors": f"List({person_urn})",
                            "count": limit, "sortBy": "LAST_MODIFIED"},
                    headers=self._headers()
                )
                data = res.json()

            if res.status_code == 200:
                posts = [{"id": p.get("id"),
                          "text": p.get("commentary", "")[:200],
                          "visibility": p.get("visibility"),
                          "created": p.get("created", {}).get("time"),
                          "last_modified": p.get("lastModified", {}).get("time"),
                          "author": p.get("author", "")}
                         for p in data.get("elements", [])]
                return {"success": True, "posts": posts}
            else:
                return {"success": False, "error": data.get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def create_post(self, text: str, visibility: str = "PUBLIC") -> Dict:
        """Create a new post."""
        if not self.is_configured:
            return {"success": False, "error": "LinkedIn token not configured"}

        person_urn = self.person_urn or ""
        payload = {
            "author": person_urn,
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {"text": text},
                    "shareMediaCategory": "NONE"
                }
            },
            "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": visibility}
        }

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.post(
                    f"{self.base_url}/ugcPosts",
                    json=payload, headers=self._headers()
                )
                data = res.json()

            if res.status_code == 201:
                return {"success": True, "post_id": data.get("id", "")}
            else:
                return {"success": False, "error": data.get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def get_post_comments(self, post_id: str, limit: int = 20) -> Dict:
        """Get comments on a post."""
        if not self.is_configured:
            return {"success": False, "error": "LinkedIn token not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.get(
                    f"{self.base_url}/socialActions/{post_id}/comments",
                    params={"count": limit},
                    headers=self._headers()
                )
                data = res.json()

            if res.status_code == 200:
                comments = [{"id": c.get("id"),
                             "author": c.get("actor", ""),
                             "text": c.get("message", ""),
                             "created": c.get("created", {}).get("time"),
                             "likes_count": c.get("likesSummary", {}).get("totalLikesCount", 0)}
                            for c in data.get("elements", [])]
                return {"success": True, "comments": comments}
            else:
                return {"success": False, "error": data.get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def like_post(self, post_id: str) -> Dict:
        """Like a post."""
        if not self.is_configured:
            return {"success": False, "error": "LinkedIn token not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.post(
                    f"{self.base_url}/socialActions/{post_id}/likes",
                    json={"actor": self.person_urn},
                    headers=self._headers()
                )

            if res.status_code == 201:
                return {"success": True}
            else:
                return {"success": False, "error": "Like failed"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def get_company_pages(self) -> Dict:
        """Get organization/company pages."""
        if not self.is_configured:
            return {"success": False, "error": "LinkedIn token not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.get(
                    f"{self.base_url}/organizationalEntityFollowRelationships",
                    params={"q": "viewer", "projection": "(elements*(organizationalTarget~))"},
                    headers=self._headers()
                )
                data = res.json()

            if res.status_code == 200:
                pages = []
                for elem in data.get("elements", []):
                    org = elem.get("organizationalTarget~", {})
                    if org:
                        pages.append({"id": org.get("id"), "name": org.get("name"), "logo": org.get("logo")})
                return {"success": True, "pages": pages}
            else:
                return {"success": False, "error": data.get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}


linkedin = LinkedInIntegration()
