import os
from typing import Dict, Any, List, Optional, Tuple
import httpx
from dotenv import load_dotenv

load_dotenv()

GOOGLE_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY", "").strip()
GEOCODE_URL = "https://maps.googleapis.com/maps/api/geocode/json"
DIRECTIONS_URL = "https://maps.googleapis.com/maps/api/directions/json"
PLACES_NEARBY_URL = "https://maps.googleapis.com/maps/api/place/nearbysearch/json"
PLACE_DETAILS_URL = "https://maps.googleapis.com/maps/api/place/details/json"


async def geocode(address: str) -> Optional[Tuple[float, float]]:
    if not GOOGLE_API_KEY:
        return None
    params = {"address": address, "key": GOOGLE_API_KEY}
    async with httpx.AsyncClient(timeout=20.0) as client:
        r = await client.get(GEOCODE_URL, params=params)
        data = r.json()
    if data.get("status") != "OK":
        return None
    result = data["results"][0]
    loc = result["geometry"]["location"]
    return loc["lat"], loc["lng"]


async def directions(origin: Tuple[float, float], destination: Tuple[float, float], waypoints: Optional[List[Tuple[float, float]]] = None) -> Dict[str, Any]:
    if not GOOGLE_API_KEY:
        return {"routes": []}
    params = {
        "origin": f"{origin[0]},{origin[1]}",
        "destination": f"{destination[0]},{destination[1]}",
        "key": GOOGLE_API_KEY,
    }
    if waypoints:
        params["waypoints"] = "|".join([f"{lat},{lng}" for lat, lng in waypoints])
    async with httpx.AsyncClient(timeout=30.0) as client:
        r = await client.get(DIRECTIONS_URL, params=params)
        data = r.json()
    return data


async def places_nearby(location: Tuple[float, float], radius: int, keyword: Optional[str] = None, type_: Optional[str] = None) -> Dict[str, Any]:
    if not GOOGLE_API_KEY:
        return {"results": []}
    params = {
        "location": f"{location[0]},{location[1]}",
        "radius": radius,
        "key": GOOGLE_API_KEY,
    }
    if keyword:
        params["keyword"] = keyword
    if type_:
        params["type"] = type_
    async with httpx.AsyncClient(timeout=20.0) as client:
        r = await client.get(PLACES_NEARBY_URL, params=params)
        data = r.json()
    return data


async def place_details(place_id: str, fields: Optional[List[str]] = None) -> Dict[str, Any]:
    if not GOOGLE_API_KEY:
        return {}
    params = {
        "place_id": place_id,
        "key": GOOGLE_API_KEY,
    }
    if fields:
        params["fields"] = ",".join(fields)
    async with httpx.AsyncClient(timeout=20.0) as client:
        r = await client.get(PLACE_DETAILS_URL, params=params)
        data = r.json()
    return data
