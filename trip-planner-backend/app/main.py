from typing import Dict, List, Optional, Tuple
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from .models import ParsePromptRequest, ParsedTrip, PlanRequest, PlanResponse, FinalizeRequest, FinalizeResponse, PlaceOption, BaseRoute, LatLng
from .parsing import parse_prompt_rule_based
from .google_client import geocode, directions, places_nearby

load_dotenv()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def price_level_allowed(budget_max: Optional[float]) -> Optional[List[int]]:
    if budget_max is None:
        return None
    if budget_max <= 10:
        return [0, 1]
    if budget_max <= 15:
        return [0, 1, 2]
    if budget_max <= 30:
        return [0, 1, 2, 3]
    return [0, 1, 2, 3, 4]


def mock_coords_for(address: str) -> Tuple[float, float]:
    if "Verona" in address:
        return 42.9906, -89.5335
    return 43.0731, -89.4012


def build_route_from_points(points: List[Tuple[float, float]]) -> BaseRoute:
    return BaseRoute(points=[LatLng(lat=p[0], lng=p[1]) for p in points], distance_meters=None, duration_seconds=None)


def google_places_category_mapping(category: str) -> Dict[str, str]:
    lc = category.lower()
    if lc == "breakfast":
        return {"type": "restaurant", "keyword": "breakfast"}
    if lc == "coffee":
        return {"type": "cafe", "keyword": "coffee"}
    if lc == "lunch":
        return {"type": "restaurant", "keyword": "lunch"}
    if lc == "dinner":
        return {"type": "restaurant", "keyword": "dinner"}
    return {"type": "restaurant", "keyword": category}


@app.get("/healthz")
async def healthz():
    return {"status": "ok"}


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/parse_prompt", response_model=ParsedTrip)
async def parse_prompt(req: ParsePromptRequest):
    parsed = parse_prompt_rule_based(req.prompt)
    return parsed


@app.post("/plan", response_model=PlanResponse)
async def plan_trip(req: PlanRequest):
    origin = await geocode(req.origin_text)
    dest = await geocode(req.destination_text)
    if origin is None:
        origin = mock_coords_for(req.origin_text)
    if dest is None:
        dest = mock_coords_for(req.destination_text)

    dir_data = await directions(origin, dest)
    points: List[Tuple[float, float]] = []
    if dir_data.get("routes"):
        route = dir_data["routes"][0]
        if route.get("legs"):
            for leg in route["legs"]:
                for step in leg.get("steps", []):
                    start_loc = step["start_location"]
                    end_loc = step["end_location"]
                    points.append((start_loc["lat"], start_loc["lng"]))
                    points.append((end_loc["lat"], end_loc["lng"]))
    if not points:
        points = [origin, dest]

    base_route = build_route_from_points(points)

    stop_options_by_category: Dict[str, List[PlaceOption]] = {}

    for stop in req.stops:
        mapping = google_places_category_mapping(stop.category)
        dest_center = dest
        nearby = await places_nearby(dest_center, radius=7000, keyword=mapping.get("keyword"), type_=mapping.get("type"))
        results = nearby.get("results", [])
        allowed = price_level_allowed(stop.budget_max)
        filtered: List[PlaceOption] = []
        for r in results:
            pl = r.get("price_level")
            rt = r.get("rating")
            if allowed is not None and pl is not None and pl not in allowed:
                continue
            if stop.rating_min is not None and rt is not None and rt < stop.rating_min:
                continue
            loc = r["geometry"]["location"]
            opt = PlaceOption(
                name=r.get("name", ""),
                place_id=r.get("place_id", ""),
                location=LatLng(lat=loc["lat"], lng=loc["lng"]),
                rating=rt,
                user_ratings_total=r.get("user_ratings_total"),
                price_level=pl,
                address=r.get("vicinity"),
                open_now=r.get("opening_hours", {}).get("open_now") if r.get("opening_hours") else None,
                url=None,
                category=stop.category,
            )
            filtered.append(opt)

        if not filtered:
            mocked = [
                PlaceOption(
                    name="Original Pancake House",
                    place_id="mock_original_pancake_house",
                    location=LatLng(lat=43.072, lng=-89.4),
                    rating=4.5,
                    user_ratings_total=1500,
                    price_level=1,
                    address="5518 University Ave, Madison, WI",
                    open_now=True,
                    url=None,
                    category=stop.category,
                ),
                PlaceOption(
                    name="Mickies Dairy Bar",
                    place_id="mock_mickies_dairy_bar",
                    location=LatLng(lat=43.0699, lng=-89.4121),
                    rating=4.6,
                    user_ratings_total=2500,
                    price_level=1,
                    address="1511 Monroe St, Madison, WI",
                    open_now=True,
                    url=None,
                    category=stop.category,
                ),
                PlaceOption(
                    name="Short Stack Eatery",
                    place_id="mock_short_stack",
                    location=LatLng(lat=43.0747, lng=-89.3946),
                    rating=4.4,
                    user_ratings_total=2200,
                    price_level=1,
                    address="301 W Johnson St, Madison, WI",
                    open_now=True,
                    url=None,
                    category=stop.category,
                ),
            ]
            stop_options_by_category[stop.category] = mocked
        else:
            filtered.sort(key=lambda x: ((x.rating or 0) * 10 + (5 - (x.price_level or 2))), reverse=True)
            stop_options_by_category[stop.category] = filtered[:5]

    return PlanResponse(
        base_route=base_route,
        stop_options_by_category=stop_options_by_category,
        metadata={"origin": {"lat": origin[0], "lng": origin[1]}, "destination": {"lat": dest[0], "lng": dest[1]}},
    )


@app.post("/finalize", response_model=FinalizeResponse)
async def finalize(req: FinalizeRequest):
    origin = await geocode(req.parsed_trip.origin_text)
    dest = await geocode(req.parsed_trip.destination_text)
    if origin is None:
        origin = (43.0731, -89.4012)
    if dest is None:
        dest = (42.9906, -89.5335)

    waypoints: List[Tuple[float, float]] = []
    ordered_stops: List[PlaceOption] = []
    for _, opt in req.selected.items():
        waypoints.append((opt.location.lat, opt.location.lng))
        ordered_stops.append(opt)

    dir_data = await directions(origin, dest, waypoints=waypoints if waypoints else None)
    points: List[Tuple[float, float]] = []
    if dir_data.get("routes"):
        route = dir_data["routes"][0]
        if route.get("legs"):
            for leg in route["legs"]:
                for step in leg.get("steps", []):
                    start_loc = step["start_location"]
                    end_loc = step["end_location"]
                    points.append((start_loc["lat"], start_loc["lng"]))
                    points.append((end_loc["lat"], end_loc["lng"]))
    if not points:
        points = [origin] + waypoints + [dest]

    final_route = build_route_from_points(points)

    return FinalizeResponse(
        final_route=final_route,
        ordered_stops=ordered_stops,
        eta_schedule=None,
    )
