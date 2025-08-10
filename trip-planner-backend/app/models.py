from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class LatLng(BaseModel):
    lat: float
    lng: float


class StopRequest(BaseModel):
    category: str
    budget_max: Optional[float] = None
    rating_min: Optional[float] = None
    tags: Optional[List[str]] = None


class ParsedTrip(BaseModel):
    origin_text: str
    destination_text: str
    date: Optional[str] = None
    arrival_by_time: Optional[str] = None
    detour_limit_minutes: Optional[int] = None
    stops: List[StopRequest] = Field(default_factory=list)


class ParsePromptRequest(BaseModel):
    prompt: str


class PlanRequest(ParsedTrip):
    pass


class PlaceOption(BaseModel):
    name: str
    place_id: str
    location: LatLng
    rating: Optional[float] = None
    user_ratings_total: Optional[int] = None
    price_level: Optional[int] = None
    address: Optional[str] = None
    open_now: Optional[bool] = None
    url: Optional[str] = None
    category: Optional[str] = None


class BaseRoute(BaseModel):
    points: List[LatLng]
    distance_meters: Optional[int] = None
    duration_seconds: Optional[int] = None


class PlanResponse(BaseModel):
    base_route: BaseRoute
    stop_options_by_category: Dict[str, List[PlaceOption]]
    metadata: Dict[str, Any] = Field(default_factory=dict)


class FinalizeRequest(BaseModel):
    parsed_trip: ParsedTrip
    selected: Dict[str, PlaceOption]


class FinalizeResponse(BaseModel):
    final_route: BaseRoute
    ordered_stops: List[PlaceOption]
    eta_schedule: Optional[List[str]] = None
