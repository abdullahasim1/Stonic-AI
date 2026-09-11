"""
services/api_integrations.py
============================
Top 10 API Integrations for Stonic AI
"""

import os
import json
import httpx
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime, timedelta

from services.config import config

# ==========================================
# 1. GMAIL API
# ==========================================

class GmailAPI:
    """Gmail API Integration - Email read/send."""

    def __init__(self):
        self.credentials_file = Path(config.api_keys.GMAIL_CREDENTIALS_FILE)
        self.token_file = Path(config.api_keys.GMAIL_TOKEN_FILE)

    def get_auth_url(self) -> Dict:
        """Get Google OAuth URL for Gmail."""
        try:
            from google_auth_oauthlib.flow import InstalledAppFlow
            SCOPES = config.security.GMAIL_SCOPES
            flow = InstalledAppFlow.from_client_secrets_file(str(self.credentials_file), SCOPES)
            auth_url, _ = flow.authorization_url(prompt="consent")
            return {"success": True, "auth_url": auth_url}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_unread_emails(self, max_results: int = 10) -> Dict:
        """Get unread emails from Gmail."""
        try:
            import base64
            from googleapiclient.discovery import build
            from google.oauth2.credentials import Credentials

            creds = Credentials.from_authorized_user_file(str(self.token_file))
            service = build("gmail", "v1", credentials=creds)

            results = service.users().messages().list(
                userId="me", q="is:unread", maxResults=max_results
            ).execute()

            messages = results.get("messages", [])
            emails = []

            for msg in messages:
                message = service.users().messages().get(
                    userId="me", id=msg["id"]
                ).execute()

                headers = message["payload"]["headers"]
                subject = next(h["value"] for h in headers if h["name"] == "Subject")
                sender = next(h["value"] for h in headers if h["name"] == "From")

                emails.append({
                    "id": msg["id"],
                    "subject": subject,
                    "from": sender,
                    "snippet": message.get("snippet", ""),
                    "date": next(h["value"] for h in headers if h["name"] == "Date")
                })

            return {"success": True, "emails": emails, "count": len(emails)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def send_email(self, to: str, subject: str, body: str) -> Dict:
        """Send email via Gmail."""
        try:
            import base64
            from email.mime.text import MIMEText
            from googleapiclient.discovery import build
            from google.oauth2.credentials import Credentials

            creds = Credentials.from_authorized_user_file(str(self.token_file))
            service = build("gmail", "v1", credentials=creds)

            message = MIMEText(body)
            message["to"] = to
            message["subject"] = subject

            raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
            result = service.users().messages().send(
                userId="me", body={"raw": raw}
            ).execute()

            return {"success": True, "message_id": result["id"], "to": to, "subject": subject}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def reply_to_email(self, message_id: str, reply_body: str) -> Dict:
        """Reply to an email."""
        try:
            import base64
            from email.mime.text import MIMEText
            from googleapiclient.discovery import build
            from google.oauth2.credentials import Credentials

            creds = Credentials.from_authorized_user_file(str(self.token_file))
            service = build("gmail", "v1", credentials=creds)

            # Get original message
            original = service.users().messages().get(
                userId="me", id=message_id
            ).execute()

            headers = original["payload"]["headers"]
            subject = next(h["value"] for h in headers if h["name"] == "Subject")
            sender = next(h["value"] for h in headers if h["name"] == "From")

            # Create reply
            message = MIMEText(reply_body)
            message["to"] = sender
            message["subject"] = f"Re: {subject}" if not subject.startswith("Re:") else subject
            message["In-Reply-To"] = message_id

            raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
            result = service.users().messages().send(
                userId="me", body={"raw": raw}
            ).execute()

            return {"success": True, "message_id": result["id"]}
        except Exception as e:
            return {"success": False, "error": str(e)}

gmail = GmailAPI()

# ==========================================
# 2. GOOGLE CALENDAR API
# ==========================================

class CalendarAPI:
    """Google Calendar API - Events & Reminders."""

    def __init__(self):
        self.credentials_file = Path(config.api_keys.GMAIL_CREDENTIALS_FILE)
        self.token_file = Path(config.api_keys.GMAIL_TOKEN_FILE)

    def get_upcoming_events(self, max_results: int = 10) -> Dict:
        """Get upcoming calendar events."""
        try:
            from googleapiclient.discovery import build
            from google.oauth2.credentials import Credentials
            from datetime import datetime

            creds = Credentials.from_authorized_user_file(str(self.token_file))
            service = build("calendar", "v3", credentials=creds)

            now = datetime.utcnow().isoformat() + "Z"
            events_result = service.events().list(
                calendarId="primary",
                timeMin=now,
                maxResults=max_results,
                singleEvents=True,
                orderBy="startTime"
            ).execute()

            events = events_result.get("items", [])
            result = []
            for event in events:
                start = event["start"].get("dateTime", event["start"].get("date"))
                result.append({
                    "id": event["id"],
                    "summary": event.get("summary", ""),
                    "start": start,
                    "description": event.get("description", ""),
                    "location": event.get("location", "")
                })

            return {"success": True, "events": result, "count": len(result)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def create_event(self, summary: str, start_time: str, end_time: str, description: str = "", location: str = "") -> Dict:
        """Create a calendar event."""
        try:
            from googleapiclient.discovery import build
            from google.oauth2.credentials import Credentials

            creds = Credentials.from_authorized_user_file(str(self.token_file))
            service = build("calendar", "v3", credentials=creds)

            event = {
                "summary": summary,
                "location": location,
                "description": description,
                "start": {"dateTime": start_time, "timeZone": config.defaults.DEFAULT_TIMEZONE},
                "end": {"dateTime": end_time, "timeZone": config.defaults.DEFAULT_TIMEZONE},
            }

            result = service.events().insert(calendarId="primary", body=event).execute()
            return {"success": True, "event_id": result["id"], "summary": summary}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def delete_event(self, event_id: str) -> Dict:
        """Delete a calendar event."""
        try:
            from googleapiclient.discovery import build
            from google.oauth2.credentials import Credentials

            creds = Credentials.from_authorized_user_file(str(self.token_file))
            service = build("calendar", "v3", credentials=creds)

            service.events().delete(calendarId="primary", eventId=event_id).execute()
            return {"success": True, "deleted": event_id}
        except Exception as e:
            return {"success": False, "error": str(e)}

calendar_api = CalendarAPI()

# ==========================================
# 3. WHATSAPP BUSINESS API
# ==========================================

class WhatsAppBusinessAPI:
    """WhatsApp Business API Integration."""

    def __init__(self):
        self.token = config.api_keys.WHATSAPP_ACCESS_TOKEN
        self.phone_number_id = config.api_keys.WHATSAPP_PHONE_NUMBER_ID
        self.api_url = config.api_endpoints.WHATSAPP_API_URL

    def send_message(self, to: str, message: str) -> Dict:
        """Send WhatsApp message via Business API."""
        try:
            headers = {
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json"
            }
            payload = {
                "messaging_product": "whatsapp",
                "to": to,
                "type": "text",
                "text": {"body": message}
            }
            response = httpx.post(
                f"{self.api_url}/{self.phone_number_id}/messages",
                headers=headers,
                json=payload
            )
            return {"success": response.status_code == 200, "response": response.json()}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def send_template(self, to: str, template_name: str, language: str = "en") -> Dict:
        """Send WhatsApp template message."""
        try:
            headers = {
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json"
            }
            payload = {
                "messaging_product": "whatsapp",
                "to": to,
                "type": "template",
                "template": {
                    "name": template_name,
                    "language": {"code": language}
                }
            }
            response = httpx.post(
                f"{self.api_url}/{self.phone_number_id}/messages",
                headers=headers,
                json=payload
            )
            return {"success": response.status_code == 200, "response": response.json()}
        except Exception as e:
            return {"success": False, "error": str(e)}

whatsapp_business = WhatsAppBusinessAPI()

# ==========================================
# 4. SPOTIFY API
# ==========================================

class SpotifyAPI:
    """Spotify API - Music Control."""

    def __init__(self):
        self.client_id = os.environ.get("SPOTIFY_CLIENT_ID", "")
        self.client_secret = os.environ.get("SPOTIFY_CLIENT_SECRET", "")
        self.token = os.environ.get("SPOTIFY_ACCESS_TOKEN", "")
        self.api_url = "https://api.spotify.com/v1"

    def get_current_track(self) -> Dict:
        """Get currently playing track."""
        try:
            headers = {"Authorization": f"Bearer {self.token}"}
            response = httpx.get(f"{self.api_url}/me/player/currently-playing", headers=headers)
            if response.status_code == 200 and response.json():
                data = response.json()
                return {
                    "success": True,
                    "track": data["item"]["name"],
                    "artist": data["item"]["artists"][0]["name"],
                    "album": data["item"]["album"]["name"],
                    "is_playing": data["is_playing"]
                }
            return {"success": False, "error": "Nothing playing"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def play(self, query: str = "") -> Dict:
        """Play music or search and play."""
        try:
            headers = {"Authorization": f"Bearer {self.token}"}

            if query:
                # Search for track
                response = httpx.get(
                    f"{self.api_url}/search",
                    headers=headers,
                    params={"q": query, "type": "track", "limit": 1}
                )
                tracks = response.json().get("tracks", {}).get("items", [])
                if tracks:
                    track_uri = tracks[0]["uri"]
                    httpx.put(
                        f"{self.api_url}/me/player/play",
                        headers=headers,
                        json={"uris": [track_uri]}
                    )
                    return {"success": True, "playing": tracks[0]["name"]}
            else:
                # Resume playback
                httpx.put(f"{self.api_url}/me/player/play", headers=headers)
                return {"success": True, "playing": "Resumed"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def pause(self) -> Dict:
        """Pause playback."""
        try:
            headers = {"Authorization": f"Bearer {self.token}"}
            httpx.put(f"{self.api_url}/me/player/pause", headers=headers)
            return {"success": True, "paused": True}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def next_track(self) -> Dict:
        """Skip to next track."""
        try:
            headers = {"Authorization": f"Bearer {self.token}"}
            httpx.post(f"{self.api_url}/me/player/next", headers=headers)
            return {"success": True, "next": True}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def previous_track(self) -> Dict:
        """Go to previous track."""
        try:
            headers = {"Authorization": f"Bearer {self.token}"}
            httpx.post(f"{self.api_url}/me/player/previous", headers=headers)
            return {"success": True, "previous": True}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def set_volume(self, volume: int) -> Dict:
        """Set volume (0-100)."""
        try:
            headers = {"Authorization": f"Bearer {self.token}"}
            httpx.put(
                f"{self.api_url}/me/player/volume",
                headers=headers,
                params={"volume_percent": volume}
            )
            return {"success": True, "volume": volume}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def search(self, query: str, search_type: str = "track") -> Dict:
        """Search for tracks, artists, albums."""
        try:
            headers = {"Authorization": f"Bearer {self.token}"}
            response = httpx.get(
                f"{self.api_url}/search",
                headers=headers,
                params={"q": query, "type": search_type, "limit": 5}
            )
            return {"success": True, "results": response.json()}
        except Exception as e:
            return {"success": False, "error": str(e)}

spotify = SpotifyAPI()

# ==========================================
# 5. WEATHER API (OpenWeather)
# ==========================================

class WeatherAPI:
    """Weather API - Current weather & forecast."""

    def __init__(self):
        self.api_key = config.api_keys.OPENWEATHER_API_KEY
        self.base_url = config.api_endpoints.OPENWEATHER_API_URL

    def get_current(self, city: str = config.defaults.DEFAULT_CITY) -> Dict:
        """Get current weather."""
        try:
            response = httpx.get(
                f"{self.base_url}/weather",
                params={"q": city, "appid": self.api_key, "units": "metric"}
            )
            data = response.json()
            return {
                "success": True,
                "city": data["name"],
                "temperature": data["main"]["temp"],
                "feels_like": data["main"]["feels_like"],
                "humidity": data["main"]["humidity"],
                "description": data["weather"][0]["description"],
                "wind_speed": data["wind"]["speed"]
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_forecast(self, city: str = config.defaults.DEFAULT_CITY, days: int = 5) -> Dict:
        """Get weather forecast."""
        try:
            response = httpx.get(
                f"{self.base_url}/forecast",
                params={"q": city, "appid": self.api_key, "units": "metric", "cnt": days * 8}
            )
            data = response.json()
            forecast = []
            for item in data["list"][:days * 8]:
                forecast.append({
                    "time": item["dt_txt"],
                    "temp": item["main"]["temp"],
                    "description": item["weather"][0]["description"]
                })
            return {"success": True, "city": data["city"]["name"], "forecast": forecast}
        except Exception as e:
            return {"success": False, "error": str(e)}

weather = WeatherAPI()

# ==========================================
# 6. NEWS API
# ==========================================

class NewsAPI:
    """News API - Latest news."""

    def __init__(self):
        self.api_key = config.api_keys.NEWS_API_KEY
        self.base_url = config.api_endpoints.NEWS_API_BASE_URL

    def get_headlines(self, country: str = config.defaults.DEFAULT_COUNTRY_CODE, category: str = "general", max_results: int = 10) -> Dict:
        """Get top headlines."""
        try:
            response = httpx.get(
                f"{self.base_url}/top-headlines",
                params={
                    "country": country,
                    "category": category,
                    "apiKey": self.api_key,
                    "pageSize": max_results
                }
            )
            data = response.json()
            articles = []
            for article in data.get("articles", []):
                articles.append({
                    "title": article["title"],
                    "description": article.get("description", ""),
                    "url": article["url"],
                    "source": article["source"]["name"],
                    "published": article.get("publishedAt", "")
                })
            return {"success": True, "articles": articles, "count": len(articles)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def search(self, query: str, max_results: int = 10) -> Dict:
        """Search news by keyword."""
        try:
            response = httpx.get(
                f"{self.base_url}/everything",
                params={
                    "q": query,
                    "apiKey": self.api_key,
                    "pageSize": max_results,
                    "sortBy": "publishedAt"
                }
            )
            data = response.json()
            articles = []
            for article in data.get("articles", []):
                articles.append({
                    "title": article["title"],
                    "description": article.get("description", ""),
                    "url": article["url"],
                    "source": article["source"]["name"]
                })
            return {"success": True, "articles": articles, "count": len(articles)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_news_by_region(self, country_code: str, max_results: int = 8) -> Dict:
        """Get news for a specific region/country (NewsAPI with Tavily fallback)."""
        try:
            response = httpx.get(
                f"{self.base_url}/top-headlines",
                params={
                    "country": country_code,
                    "apiKey": self.api_key,
                    "pageSize": max_results
                },
                timeout=4.0,
            )
            data = response.json()
            articles = []
            for article in data.get("articles", []):
                articles.append({
                    "title": article["title"],
                    "description": article.get("description", ""),
                    "url": article["url"],
                    "source": article["source"]["name"],
                    "published": article.get("publishedAt", ""),
                    "image": article.get("urlToImage", "")
                })
            if articles:
                return {"success": True, "articles": articles, "count": len(articles), "region": country_code}
        except Exception:
            pass

        # Tavily fallback (when NewsAPI is rate-limited or down)
        tavily_key = os.getenv("TAVILY_API_KEY", "")
        if tavily_key:
            try:
                response = httpx.post(
                    "https://api.tavily.com/search",
                    json={
                        "api_key": tavily_key,
                        "query": f"top news headlines {country_code}",
                        "max_results": max_results,
                        "topic": "news",
                    },
                    timeout=15,
                )
                data = response.json()
                articles = []
                for r in data.get("results", []):
                    articles.append({
                        "title": r.get("title", ""),
                        "description": (r.get("content", "") or "")[:200],
                        "url": r.get("url", ""),
                        "source": r.get("domain", ""),
                        "published": r.get("published_date", ""),
                        "image": "",
                    })
                if articles:
                    return {"success": True, "articles": articles, "count": len(articles), "region": country_code}
            except Exception:
                pass

        return {"success": False, "error": "No news sources available"}

    def get_world_news(self) -> Dict:
        """Get world news from multiple regions for globe display (parallel fetch)."""
        import asyncio

        regions = {
            "sudan": {"code": "sa", "name": "Sudan / Middle East", "color": "red"},
            "middle_east": {"code": "ae", "name": "Middle East", "color": "yellow"},
            "europe": {"code": "gb", "name": "Europe", "color": "red"},
            "asia": {"code": "in", "name": "Asia", "color": "cyan"},
            "americas": {"code": "us", "name": "Americas", "color": "green"},
            "africa": {"code": "ng", "name": "Africa", "color": "orange"}
        }

        def _empty(info):
            return {
                "name": info["name"],
                "color": info["color"],
                "articles": [],
                "count": 0
            }

        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None

        if loop and loop.is_running():
            # Called from async context — run region fetches in threads (parallel)
            from concurrent.futures import ThreadPoolExecutor
            def fetch_region(item):
                key, info = item
                try:
                    result = self.get_news_by_region(info["code"], max_results=5)
                    if result["success"]:
                        return key, {
                            "name": info["name"],
                            "color": info["color"],
                            "articles": result["articles"],
                            "count": result["count"]
                        }
                except Exception:
                    pass
                return key, _empty(info)

            all_news = {}
            with ThreadPoolExecutor(max_workers=6) as pool:
                futures = {pool.submit(fetch_region, item): item[0] for item in regions.items()}
                for fut in futures:
                    pass
                results = list(pool.map(fetch_region, regions.items()))
            all_news = dict(results)
            total_count = sum(v["count"] for v in all_news.values())
        else:
            # Sync path
            all_news = {}
            total_count = 0
            for region_key, region_info in regions.items():
                try:
                    result = self.get_news_by_region(region_info["code"], max_results=5)
                    if result["success"]:
                        all_news[region_key] = {
                            "name": region_info["name"],
                            "color": region_info["color"],
                            "articles": result["articles"],
                            "count": result["count"]
                        }
                        total_count += result["count"]
                except Exception:
                    all_news[region_key] = _empty(region_info)

        return {
            "success": True,
            "regions": all_news,
            "total_count": total_count,
            "timestamp": datetime.now().isoformat()
        }

news = NewsAPI()

# ==========================================
# 7. GOOGLE MAPS API
# ==========================================

class MapsAPI:
    """Google Maps API - Location services."""

    def __init__(self):
        self.api_key = config.api_keys.GOOGLE_MAPS_API_KEY
        self.base_url = config.api_endpoints.GOOGLE_MAPS_API_URL

    def get_directions(self, origin: str, destination: str) -> Dict:
        """Get directions between two places."""
        try:
            response = httpx.get(
                f"{self.base_url}/directions/json",
                params={
                    "origin": origin,
                    "destination": destination,
                    "key": self.api_key
                }
            )
            data = response.json()
            if data["status"] == "OK":
                route = data["routes"][0]["legs"][0]
                return {
                    "success": True,
                    "distance": route["distance"]["text"],
                    "duration": route["duration"]["text"],
                    "start": route["start_address"],
                    "end": route["end_address"]
                }
            return {"success": False, "error": data["status"]}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def geocode(self, address: str) -> Dict:
        """Get coordinates from address."""
        try:
            response = httpx.get(
                f"{self.base_url}/geocode/json",
                params={"address": address, "key": self.api_key}
            )
            data = response.json()
            if data["status"] == "OK":
                location = data["results"][0]["geometry"]["location"]
                return {
                    "success": True,
                    "lat": location["lat"],
                    "lng": location["lng"],
                    "formatted_address": data["results"][0]["formatted_address"]
                }
            return {"success": False, "error": data["status"]}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def reverse_geocode(self, lat: float, lng: float) -> Dict:
        """Get address from coordinates."""
        try:
            response = httpx.get(
                f"{self.base_url}/geocode/json",
                params={"latlng": f"{lat},{lng}", "key": self.api_key}
            )
            data = response.json()
            if data["status"] == "OK":
                return {
                    "success": True,
                    "address": data["results"][0]["formatted_address"]
                }
            return {"success": False, "error": data["status"]}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def nearby_places(self, lat: float, lng: float, place_type: str = "restaurant") -> Dict:
        """Find nearby places."""
        try:
            response = httpx.get(
                f"{self.base_url}/place/nearbysearch/json",
                params={
                    "location": f"{lat},{lng}",
                    "radius": 1000,
                    "type": place_type,
                    "key": self.api_key
                }
            )
            data = response.json()
            if data["status"] == "OK":
                places = []
                for place in data["results"][:5]:
                    places.append({
                        "name": place["name"],
                        "address": place.get("vicinity", ""),
                        "rating": place.get("rating", "N/A")
                    })
                return {"success": True, "places": places}
            return {"success": False, "error": data["status"]}
        except Exception as e:
            return {"success": False, "error": str(e)}

maps = MapsAPI()

# ==========================================
# 8. TELEGRAM BOT API
# ==========================================

class TelegramAPI:
    """Telegram Bot API - Notifications."""

    def __init__(self):
        self.bot_token = config.api_keys.TELEGRAM_BOT_TOKEN
        self.chat_id = config.api_keys.TELEGRAM_CHAT_ID
        self.api_url = f"{config.api_endpoints.TELEGRAM_API_BASE_URL}{self.bot_token}"

    def send_message(self, message: str, chat_id: str = None) -> Dict:
        """Send message via Telegram."""
        try:
            target = chat_id or self.chat_id
            response = httpx.post(
                f"{self.api_url}/sendMessage",
                json={"chat_id": target, "text": message, "parse_mode": "HTML"}
            )
            return {"success": response.json().get("ok", False), "response": response.json()}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def send_notification(self, title: str, message: str) -> Dict:
        """Send formatted notification."""
        text = f"<b>{title}</b>\n\n{message}"
        return self.send_message(text)

    def get_updates(self) -> Dict:
        """Get bot updates/messages."""
        try:
            response = httpx.get(f"{self.api_url}/getUpdates")
            return {"success": True, "updates": response.json().get("result", [])}
        except Exception as e:
            return {"success": False, "error": str(e)}

telegram = TelegramAPI()

# ==========================================
# 9. NOTION API
# ==========================================

class NotionAPI:
    """Notion API - Notes management."""

    def __init__(self):
        self.token = config.api_keys.NOTION_TOKEN
        self.api_url = config.api_endpoints.NOTION_API_BASE_URL
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Notion-Version": config.api_keys.NOTION_API_VERSION,
            "Content-Type": "application/json"
        }

    def search_pages(self, query: str) -> Dict:
        """Search Notion pages."""
        try:
            response = httpx.post(
                f"{self.api_url}/search",
                headers=self.headers,
                json={"query": query}
            )
            return {"success": True, "results": response.json().get("results", [])}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def create_page(self, title: str, content: str, parent_id: str = None) -> Dict:
        """Create a new Notion page."""
        try:
            payload = {
                "parent": {"database_id": parent_id} if parent_id else {},
                "properties": {
                    "title": [{"text": {"content": title}}]
                },
                "children": [
                    {
                        "object": "block",
                        "type": "paragraph",
                        "paragraph": {
                            "rich_text": [{"text": {"content": content}}]
                        }
                    }
                ]
            }
            response = httpx.post(
                f"{self.api_url}/pages",
                headers=self.headers,
                json=payload
            )
            return {"success": response.status_code == 200, "page": response.json()}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_page(self, page_id: str) -> Dict:
        """Get a Notion page."""
        try:
            response = httpx.get(
                f"{self.api_url}/pages/{page_id}",
                headers=self.headers
            )
            return {"success": True, "page": response.json()}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def append_block(self, page_id: str, content: str) -> Dict:
        """Append content to a page."""
        try:
            payload = {
                "children": [
                    {
                        "object": "block",
                        "type": "paragraph",
                        "paragraph": {
                            "rich_text": [{"text": {"content": content}}]
                        }
                    }
                ]
            }
            response = httpx.patch(
                f"{self.api_url}/blocks/{page_id}/children",
                headers=self.headers,
                json=payload
            )
            return {"success": response.status_code == 200}
        except Exception as e:
            return {"success": False, "error": str(e)}

notion = NotionAPI()

# ==========================================
# 10. GITHUB API
# ==========================================

class GitHubAPI:
    """GitHub API - Code management."""

    def __init__(self):
        self.token = config.api_keys.GITHUB_TOKEN
        self.api_url = config.api_endpoints.GITHUB_API_BASE_URL
        self.headers = {
            "Authorization": f"token {self.token}",
            "Accept": "application/vnd.github.v3+json"
        }

    def get_repos(self) -> Dict:
        """Get user repositories."""
        try:
            response = httpx.get(
                f"{self.api_url}/user/repos",
                headers=self.headers,
                params={"sort": "updated", "per_page": 10}
            )
            repos = []
            for repo in response.json():
                repos.append({
                    "name": repo["name"],
                    "description": repo.get("description", ""),
                    "url": repo["html_url"],
                    "language": repo.get("language", ""),
                    "stars": repo["stargazers_count"]
                })
            return {"success": True, "repos": repos}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_issues(self, repo: str) -> Dict:
        """Get repository issues."""
        try:
            user = httpx.get(f"{self.api_url}/user", headers=self.headers).json()["login"]
            response = httpx.get(
                f"{self.api_url}/repos/{user}/{repo}/issues",
                headers=self.headers,
                params={"state": "open", "per_page": 10}
            )
            issues = []
            for issue in response.json():
                issues.append({
                    "number": issue["number"],
                    "title": issue["title"],
                    "state": issue["state"],
                    "url": issue["html_url"]
                })
            return {"success": True, "issues": issues}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def create_issue(self, repo: str, title: str, body: str = "") -> Dict:
        """Create a new issue."""
        try:
            user = httpx.get(f"{self.api_url}/user", headers=self.headers).json()["login"]
            response = httpx.post(
                f"{self.api_url}/repos/{user}/{repo}/issues",
                headers=self.headers,
                json={"title": title, "body": body}
            )
            return {"success": response.status_code == 201, "issue": response.json()}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_pull_requests(self, repo: str) -> Dict:
        """Get pull requests."""
        try:
            user = httpx.get(f"{self.api_url}/user", headers=self.headers).json()["login"]
            response = httpx.get(
                f"{self.api_url}/repos/{user}/{repo}/pulls",
                headers=self.headers,
                params={"state": "open", "per_page": 10}
            )
            prs = []
            for pr in response.json():
                prs.append({
                    "number": pr["number"],
                    "title": pr["title"],
                    "state": pr["state"],
                    "url": pr["html_url"]
                })
            return {"success": True, "pull_requests": prs}
        except Exception as e:
            return {"success": False, "error": str(e)}

github = GitHubAPI()
