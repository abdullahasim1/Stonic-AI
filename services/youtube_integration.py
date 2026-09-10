"""
YouTube Integration Service (via YouTube Data API v3)
Videos, channels, playlists, comments, analytics.
"""
import os
import httpx
from typing import Optional, Dict, List


class YouTubeIntegration:
    """YouTube Data API v3 — videos, channels, playlists, comments."""

    def __init__(self):
        self.api_key = os.getenv("YOUTUBE_API_KEY", "")
        self.base_url = "https://www.googleapis.com/youtube/v3"

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)

    def get_status(self) -> Dict:
        return {
            "configured": self.is_configured,
            "api_key_set": bool(self.api_key),
        }

    async def search(self, query: str, max_results: int = 10, search_type: str = "video") -> Dict:
        """Search YouTube videos."""
        if not self.is_configured:
            return {"success": False, "error": "YouTube API key not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.get(
                    f"{self.base_url}/search",
                    params={"key": self.api_key, "q": query, "part": "snippet",
                            "type": search_type, "maxResults": max_results}
                )
                data = res.json()

            if res.status_code == 200:
                items = [{"id": i.get("id", {}).get("videoId") or i.get("id", {}).get("channelId") or i.get("id", {}).get("playlistId"),
                          "title": i.get("snippet", {}).get("title"),
                          "description": i.get("snippet", {}).get("description", "")[:200],
                          "channel": i.get("snippet", {}).get("channelTitle"),
                          "published": i.get("snippet", {}).get("publishedAt"),
                          "thumbnail": i.get("snippet", {}).get("thumbnails", {}).get("default", {}).get("url")}
                         for i in data.get("items", [])]
                return {"success": True, "results": items}
            else:
                return {"success": False, "error": data.get("error", {}).get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def get_video(self, video_id: str) -> Dict:
        """Get video details."""
        if not self.is_configured:
            return {"success": False, "error": "YouTube API key not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.get(
                    f"{self.base_url}/videos",
                    params={"key": self.api_key, "id": video_id,
                            "part": "snippet,statistics,contentDetails"}
                )
                data = res.json()

            if res.status_code == 200 and data.get("items"):
                v = data["items"][0]
                snippet = v.get("snippet", {})
                stats = v.get("statistics", {})
                return {"success": True, "video": {
                    "id": v.get("id"),
                    "title": snippet.get("title"),
                    "description": snippet.get("description"),
                    "channel": snippet.get("channelTitle"),
                    "published": snippet.get("publishedAt"),
                    "duration": v.get("contentDetails", {}).get("duration"),
                    "views": stats.get("viewCount"),
                    "likes": stats.get("likeCount"),
                    "comments": stats.get("commentCount"),
                }}
            else:
                return {"success": False, "error": "Video not found"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def get_channel(self, channel_id: str) -> Dict:
        """Get channel details."""
        if not self.is_configured:
            return {"success": False, "error": "YouTube API key not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.get(
                    f"{self.base_url}/channels",
                    params={"key": self.api_key, "id": channel_id,
                            "part": "snippet,statistics,contentDetails"}
                )
                data = res.json()

            if res.status_code == 200 and data.get("items"):
                ch = data["items"][0]
                snippet = ch.get("snippet", {})
                stats = ch.get("statistics", {})
                return {"success": True, "channel": {
                    "id": ch.get("id"),
                    "title": snippet.get("title"),
                    "description": snippet.get("description", "")[:300],
                    "subscribers": stats.get("subscriberCount"),
                    "videos": stats.get("videoCount"),
                    "views": stats.get("viewCount"),
                    "thumbnail": snippet.get("thumbnails", {}).get("default", {}).get("url"),
                }}
            else:
                return {"success": False, "error": "Channel not found"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def get_playlist_items(self, playlist_id: str, max_results: int = 10) -> Dict:
        """Get videos in a playlist."""
        if not self.is_configured:
            return {"success": False, "error": "YouTube API key not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.get(
                    f"{self.base_url}/playlistItems",
                    params={"key": self.api_key, "playlistId": playlist_id,
                            "part": "snippet", "maxResults": max_results}
                )
                data = res.json()

            if res.status_code == 200:
                items = [{"id": i.get("snippet", {}).get("resourceId", {}).get("videoId"),
                          "title": i.get("snippet", {}).get("title"),
                          "channel": i.get("snippet", {}).get("channelTitle"),
                          "published": i.get("snippet", {}).get("publishedAt")}
                         for i in data.get("items", [])]
                return {"success": True, "items": items}
            else:
                return {"success": False, "error": data.get("error", {}).get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def get_comments(self, video_id: str, max_results: int = 20) -> Dict:
        """Get comments on a video."""
        if not self.is_configured:
            return {"success": False, "error": "YouTube API key not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.get(
                    f"{self.base_url}/commentThreads",
                    params={"key": self.api_key, "videoId": video_id,
                            "part": "snippet", "maxResults": max_results, "order": "relevance"}
                )
                data = res.json()

            if res.status_code == 200:
                comments = [{"id": c.get("id"),
                             "author": c.get("snippet", {}).get("topLevelComment", {}).get("snippet", {}).get("authorDisplayName"),
                             "text": c.get("snippet", {}).get("topLevelComment", {}).get("snippet", {}).get("textDisplay"),
                             "likes": c.get("snippet", {}).get("topLevelComment", {}).get("snippet", {}).get("likeCount"),
                             "published": c.get("snippet", {}).get("topLevelComment", {}).get("snippet", {}).get("publishedAt")}
                            for c in data.get("items", [])]
                return {"success": True, "comments": comments}
            else:
                return {"success": False, "error": data.get("error", {}).get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}


youtube = YouTubeIntegration()
