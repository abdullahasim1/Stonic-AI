"""
Weather & Traffic Intelligence

Provides weather data via wttr.in (free) with OpenWeatherMap fallback.
Combines with traffic data for morning briefings.
"""

import os
import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional
from dataclasses import dataclass, field

import httpx

from services.config import config, DATA_DIR


@dataclass
class WeatherData:
    location: str = ""
    temperature: str = ""
    condition: str = ""
    humidity: str = ""
    wind: str = ""
    forecast: list[dict] = field(default_factory=list)
    alerts: list[str] = field(default_factory=list)


class WeatherTraffic:
    """Weather and traffic intelligence service."""

    def __init__(self):
        self._cache_path = DATA_DIR / "weather_cache.json"
        self._cache: dict = {}
        self._owm_key = config.api_keys.OPENWEATHER_API_KEY
        self._maps_key = config.api_keys.GOOGLE_MAPS_API_KEY
        self._load_cache()

    def _load_cache(self):
        try:
            if self._cache_path.exists():
                with open(self._cache_path) as f:
                    self._cache = json.load(f)
        except Exception:
            self._cache = {}

    def _save_cache(self):
        try:
            DATA_DIR.mkdir(exist_ok=True)
            with open(self._cache_path, "w") as f:
                json.dump(self._cache, f, indent=2)
        except Exception:
            pass

    def _is_cache_fresh(self, key: str, max_age_minutes: int = 30) -> bool:
        """Check if cached data is still fresh."""
        entry = self._cache.get(key)
        if not entry:
            return False
        try:
            cached_time = datetime.fromisoformat(entry.get("timestamp", ""))
            return (datetime.now() - cached_time).total_seconds() < max_age_minutes * 60
        except Exception:
            return False

    async def get_weather(self, location: Optional[str] = None) -> dict:
        """Get current weather. Uses wttr.in (free), falls back to OpenWeatherMap."""
        location = location or "auto:ip"
        cache_key = f"weather_{location}"

        if self._is_cache_fresh(cache_key):
            return self._cache[cache_key].get("data", {})

        # Try wttr.in first (free, no API key)
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.get(
                    f"https://wttr.in/{location}?format=j1"
                )
                if resp.status_code == 200:
                    data = resp.json()
                    current = data.get("current_condition", [{}])[0]
                    weather = {
                        "location": location,
                        "temperature": current.get("temp_C", "") + "°C",
                        "condition": current.get("weatherDesc", [{}])[0].get("value", ""),
                        "humidity": current.get("humidity", "") + "%",
                        "wind": current.get("windspeedKmph", "") + " km/h",
                        "feels_like": current.get("FeelsLikeC", "") + "°C",
                        "visibility": current.get("visibility", "") + " km",
                        "source": "wttr.in",
                    }
                    self._cache[cache_key] = {
                        "data": weather,
                        "timestamp": datetime.now().isoformat(),
                    }
                    self._save_cache()
                    return weather
        except Exception:
            pass

        # Fallback: OpenWeatherMap
        if self._owm_key:
            try:
                async with httpx.AsyncClient(timeout=10) as client:
                    resp = await client.get(
                        "https://api.openweathermap.org/data/2.5/weather",
                        params={"q": location, "appid": self._owm_key, "units": "metric"},
                    )
                    if resp.status_code == 200:
                        data = resp.json()
                        weather = {
                            "location": data.get("name", location),
                            "temperature": str(data.get("main", {}).get("temp", "")) + "°C",
                            "condition": data.get("weather", [{}])[0].get("description", ""),
                            "humidity": str(data.get("main", {}).get("humidity", "")) + "%",
                            "wind": str(data.get("wind", {}).get("speed", "")) + " m/s",
                            "feels_like": str(data.get("main", {}).get("feels_like", "")) + "°C",
                            "source": "openweathermap",
                        }
                        self._cache[cache_key] = {
                            "data": weather,
                            "timestamp": datetime.now().isoformat(),
                        }
                        self._save_cache()
                        return weather
            except Exception:
                pass

        return {"location": location, "error": "Weather data unavailable"}

    async def get_forecast(self, days: int = 3) -> list[dict]:
        """Get weather forecast for N days."""
        cache_key = f"forecast_{days}"
        if self._is_cache_fresh(cache_key, max_age_minutes=60):
            return self._cache.get(cache_key, {}).get("data", [])

        # wttr.in forecast
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.get("https://wttr.in/?format=j1")
                if resp.status_code == 200:
                    data = resp.json()
                    forecast = []
                    for day in data.get("weather", [])[:days]:
                        forecast.append({
                            "date": day.get("date", ""),
                            "max_temp": day.get("maxtempC", "") + "°C",
                            "min_temp": day.get("mintempC", "") + "°C",
                            "condition": day.get("hourly", [{}])[4].get(
                                "weatherDesc", [{}])[0].get("value", ""),
                            "rain_chance": day.get("hourly", [{}])[4].get("chanceofrain", "0") + "%",
                        })
                    self._cache[cache_key] = {
                        "data": forecast,
                        "timestamp": datetime.now().isoformat(),
                    }
                    self._save_cache()
                    return forecast
        except Exception:
            pass

        return []

    async def get_traffic(
        self, from_loc: Optional[str] = None, to_loc: Optional[str] = None
    ) -> dict:
        """Get traffic conditions between two locations."""
        if not self._maps_key:
            return {
                "error": "Google Maps API key not configured",
                "from": from_loc,
                "to": to_loc,
            }

        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.get(
                    "https://maps.googleapis.com/maps/api/directions/json",
                    params={
                        "origin": from_loc or "current location",
                        "destination": to_loc or "home",
                        "departure_time": "now",
                        "key": self._maps_key,
                    },
                )
                if resp.status_code == 200:
                    data = resp.json()
                    if data.get("routes"):
                        leg = data["routes"][0]["legs"][0]
                        return {
                            "from": leg.get("start_address", from_loc),
                            "to": leg.get("end_address", to_loc),
                            "distance": leg.get("distance", {}).get("text", ""),
                            "duration_in_traffic": leg.get("duration_in_traffic", {}).get("text", ""),
                            "duration_normal": leg.get("duration", {}).get("text", ""),
                            "status": "success",
                        }
        except Exception:
            pass

        return {"error": "Traffic data unavailable", "from": from_loc, "to": to_loc}

    async def get_morning_briefing(self) -> dict:
        """Combined weather + traffic briefing."""
        weather = await get_weather()
        forecast = await self.get_forecast(days=1)
        commute = await self.get_traffic()

        return {
            "timestamp": datetime.now().isoformat(),
            "weather": weather,
            "forecast": forecast[0] if forecast else {},
            "commute": commute,
            "greeting": self._greeting(),
        }

    def _greeting(self) -> str:
        hour = datetime.now().hour
        if hour < 12:
            return "Good morning"
        elif hour < 17:
            return "Good afternoon"
        return "Good evening"

    async def check_weather_alerts(self) -> list[str]:
        """Check for severe weather warnings."""
        alerts = []
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.get("https://wttr.in/?format=j1")
                if resp.status_code == 200:
                    data = resp.json()
                    current = data.get("current_condition", [{}])[0]
                    temp = int(current.get("temp_C", "20"))
                    wind = int(current.get("windspeedKmph", "0"))
                    desc = current.get("weatherDesc", [{}])[0].get("value", "").lower()

                    if temp > 35:
                        alerts.append(f"Heat warning: {temp}°C")
                    if temp < 0:
                        alerts.append(f"Freezing warning: {temp}°C")
                    if wind > 50:
                        alerts.append(f"High wind warning: {wind} km/h")
                    if any(w in desc for w in ["thunderstorm", "tornado", "blizzard", "flood"]):
                        alerts.append(f"Severe weather: {current.get('weatherDesc', [{}])[0].get('value', '')}")
        except Exception:
            pass
        return alerts

    def get_commute_time(self, from_loc: str, to_loc: str) -> str:
        """Estimated commute time (synchronous wrapper)."""
        cache_key = f"commute_{from_loc}_{to_loc}"
        cached = self._cache.get(cache_key)
        if cached and self._is_cache_fresh(cache_key, max_age_minutes=15):
            return cached.get("data", {}).get("duration_in_traffic", "Unknown")
        return "Configure GOOGLE_MAPS_API_KEY for live commute data"


# Module-level convenience
async def get_weather(location: Optional[str] = None) -> dict:
    return await weather_traffic.get_weather(location)


# Singleton instance
weather_traffic = WeatherTraffic()
