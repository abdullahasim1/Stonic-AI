# =========================================================
# API INTEGRATIONS ROUTES
# =========================================================

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from typing import Optional

router = APIRouter()

# These will be set in server.py after imports
gmail = None
calendar_api = None
whatsapp_business = None
spotify = None
weather = None
news = None
maps = None
telegram = None
notion = None
github = None

def init_api_routes(g, cal, wa, sp, w, n, m, t, nt, gh):
    global gmail, calendar_api, whatsapp_business, spotify
    global weather, news, maps, telegram, notion, github
    
    gmail = g
    calendar_api = cal
    whatsapp_business = wa
    spotify = sp
    weather = w
    news = n
    maps = m
    telegram = t
    notion = nt
    github = gh

# Gmail
@router.get("/api/gmail/messages")
async def get_gmail_messages(max_results: int = 10):
    if not gmail:
        raise HTTPException(503, "Gmail not configured")
    messages = gmail.get_messages(max_results)
    return JSONResponse(content={"messages": messages})

@router.post("/api/gmail/send")
async def send_gmail(payload: dict):
    if not gmail:
        raise HTTPException(503, "Gmail not configured")
    result = gmail.send_email(
        to=payload.get("to", ""),
        subject=payload.get("subject", ""),
        body=payload.get("body", "")
    )
    return JSONResponse(content=result)

# Calendar
@router.get("/api/calendar/events")
async def get_calendar_events(max_results: int = 10):
    if not calendar_api:
        raise HTTPException(503, "Calendar not configured")
    events = calendar_api.get_events(max_results)
    return JSONResponse(content={"events": events})

@router.post("/api/calendar/event")
async def create_calendar_event(payload: dict):
    if not calendar_api:
        raise HTTPException(503, "Calendar not configured")
    result = calendar_api.create_event(
        summary=payload.get("summary", ""),
        start=payload.get("start", ""),
        end=payload.get("end", ""),
        description=payload.get("description", "")
    )
    return JSONResponse(content=result)

# Weather
@router.get("/api/weather/current")
async def get_current_weather(city: str = "auto"):
    if not weather:
        raise HTTPException(503, "Weather not configured")
    data = weather.get_current(city)
    return JSONResponse(content=data)

@router.get("/api/weather/forecast")
async def get_weather_forecast(city: str = "auto", days: int = 5):
    if not weather:
        raise HTTPException(503, "Weather not configured")
    data = weather.get_forecast(city, days)
    return JSONResponse(content=data)

# News
@router.get("/api/news/headlines")
async def get_news_headlines(category: str = "general", country: str = "us"):
    if not news:
        raise HTTPException(503, "News not configured")
    articles = news.get_headlines(category, country)
    return JSONResponse(content={"articles": articles})

@router.get("/api/news/search")
async def search_news(query: str = "", language: str = "en"):
    if not news:
        raise HTTPException(503, "News not configured")
    articles = news.search(query, language)
    return JSONResponse(content={"articles": articles})

@router.get("/api/news/world-news")
async def get_world_news(region: str = "all"):
    if not news:
        raise HTTPException(503, "News not configured")
    articles = news.get_news_by_region(region)
    return JSONResponse(content={"articles": articles})

@router.get("/api/news/region/{region}")
async def get_region_news(region: str):
    if not news:
        raise HTTPException(503, "News not configured")
    articles = news.get_news_by_region(region)
    return JSONResponse(content={"articles": articles})

# Maps
@router.get("/api/maps/geocode")
async def geocode_address(address: str):
    if not maps:
        raise HTTPException(503, "Maps not configured")
    result = maps.geocode(address)
    return JSONResponse(content=result)

@router.get("/api/maps/directions")
async def get_directions(origin: str, destination: str):
    if not maps:
        raise HTTPException(503, "Maps not configured")
    result = maps.get_directions(origin, destination)
    return JSONResponse(content=result)

@router.get("/api/maps/places")
async def search_places(query: str, location: str = ""):
    if not maps:
        raise HTTPException(503, "Maps not configured")
    results = maps.search_places(query, location)
    return JSONResponse(content={"results": results})

# Spotify
@router.get("/api/spotify/profile")
async def get_spotify_profile():
    if not spotify:
        raise HTTPException(503, "Spotify not configured")
    profile = spotify.get_profile()
    return JSONResponse(content=profile)

@router.get("/api/spotify/playlists")
async def get_spotify_playlists():
    if not spotify:
        raise HTTPException(503, "Spotify not configured")
    playlists = spotify.get_playlists()
    return JSONResponse(content={"playlists": playlists})

@router.get("/api/spotify/now-playing")
async def get_now_playing():
    if not spotify:
        raise HTTPException(503, "Spotify not configured")
    track = spotify.get_now_playing()
    return JSONResponse(content=track)

# Telegram
@router.post("/api/telegram/send")
async def send_telegram(payload: dict):
    if not telegram:
        raise HTTPException(503, "Telegram not configured")
    result = telegram.send_message(
        chat_id=payload.get("chat_id", ""),
        text=payload.get("text", "")
    )
    return JSONResponse(content=result)

# Notion
@router.get("/api/notion/pages")
async def get_notion_pages(database_id: str = ""):
    if not notion:
        raise HTTPException(503, "Notion not configured")
    pages = notion.get_pages(database_id)
    return JSONResponse(content={"pages": pages})

@router.post("/api/notion/page")
async def create_notion_page(payload: dict):
    if not notion:
        raise HTTPException(503, "Notion not configured")
    result = notion.create_page(
        database_id=payload.get("database_id", ""),
        properties=payload.get("properties", {})
    )
    return JSONResponse(content=result)

# GitHub
@router.get("/api/github/repos")
async def get_github_repos():
    if not github:
        raise HTTPException(503, "GitHub not configured")
    repos = github.get_repos()
    return JSONResponse(content={"repos": repos})

@router.get("/api/github/user")
async def get_github_user():
    if not github:
        raise HTTPException(503, "GitHub not configured")
    user = github.get_user()
    return JSONResponse(content=user)

@router.get("/api/github/issues")
async def get_github_issues(repo: str = ""):
    if not github:
        raise HTTPException(503, "GitHub not configured")
    issues = github.get_issues(repo)
    return JSONResponse(content={"issues": issues})
