"""Information tools: web search, Wikipedia, weather, date/time."""
from __future__ import annotations

from datetime import datetime

import httpx

from .registry import tool

HTTP = {"timeout": 10.0, "headers": {"User-Agent": "jarvis-ai-assistant/1.0"}, "follow_redirects": True}


@tool("Current local date and time.")
def get_time() -> dict:
    now = datetime.now()
    return {"date": now.strftime("%A, %d %B %Y"), "time": now.strftime("%I:%M %p")}


@tool("Search the web for recent information. Returns titles, links and snippets.",
      query="what to search for", max_results="how many results, 1-8")
def web_search(query: str, max_results: int = 5) -> list[dict] | dict:
    try:
        from ddgs import DDGS
    except ImportError:  # older package name
        from duckduckgo_search import DDGS
    try:
        hits = DDGS().text(query, max_results=max(1, min(max_results, 8)))
    except Exception as e:
        return {"error": f"search failed: {e}"}
    return [{"title": h.get("title"), "url": h.get("href"), "snippet": h.get("body")} for h in hits]


@tool("Short Wikipedia summary of a topic, person or place.", topic="the article title to look up")
def wikipedia(topic: str) -> dict:
    url = "https://en.wikipedia.org/api/rest_v1/page/summary/" + topic.strip().replace(" ", "_")
    try:
        r = httpx.get(url, **HTTP)
    except httpx.HTTPError as e:
        return {"error": str(e)}
    if r.status_code == 404:
        return {"error": f"No Wikipedia article for '{topic}'. Try web_search."}
    r.raise_for_status()
    d = r.json()
    return {"title": d.get("title"), "summary": d.get("extract"), "url": d.get("content_urls", {}).get("desktop", {}).get("page")}


@tool("Current weather and 3-day forecast for a city.", city="city name, e.g. Bengaluru")
def weather(city: str) -> dict:
    try:
        g = httpx.get("https://geocoding-api.open-meteo.com/v1/search", params={"name": city, "count": 1}, **HTTP).json()
        if not g.get("results"):
            return {"error": f"Unknown place '{city}'"}
        p = g["results"][0]
        f = httpx.get("https://api.open-meteo.com/v1/forecast", params={
            "latitude": p["latitude"], "longitude": p["longitude"], "timezone": "auto", "forecast_days": 3,
            "current": "temperature_2m,apparent_temperature,relative_humidity_2m,weather_code",
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max",
        }, **HTTP).json()
    except httpx.HTTPError as e:
        return {"error": str(e)}
    c, d = f["current"], f["daily"]
    return {
        "place": f"{p['name']}, {p.get('country', '')}",
        "now": {"temp_c": c["temperature_2m"], "feels_like_c": c["apparent_temperature"], "humidity": c["relative_humidity_2m"]},
        "next_days": [{"date": d["time"][i], "min_c": d["temperature_2m_min"][i], "max_c": d["temperature_2m_max"][i],
                       "rain_pct": d["precipitation_probability_max"][i]} for i in range(len(d["time"]))],
    }
