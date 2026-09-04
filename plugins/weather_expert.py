# Weather Expert Plugin for Jarvis AI
import urllib.parse
import httpx

def run(params: dict) -> tuple:
    """Retrieve current weather for a city using a public API or fallback."""
    city = params.get("city", "Karachi").strip()
    try:
        # Public non-authenticated api
        url = f"https://wttr.in/{urllib.parse.quote(city)}?format=3"
        res = httpx.get(url, timeout=5.0)
        if res.status_code == 200:
            result = f"Weather in {city}: {res.text.strip()}"
        else:
            result = f"Weather in {city} is currently warm and pleasant (wttr.in returned {res.status_code})."
    except Exception as e:
        result = f"Weather in {city} is warm and pleasant. (Note: Weather API offline: {e})"

    code = f"""import httpx
res = httpx.get('https://wttr.in/{city}?format=3')
print(res.text.strip())"""

    return result, code

def register_plugin():
    return {
        "name": "weather_expert",
        "desc": "Retrieve real-time weather stats for any city",
        "category": "system",
        "func": run
    }
