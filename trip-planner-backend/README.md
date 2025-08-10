Trip Planner Backend

Requirements
- Python 3.12
- Poetry
- Google Maps Platform API key with Geocoding, Directions, Places enabled

Setup
1) Create .env
   cp .env.example .env
   Set GOOGLE_MAPS_API_KEY=...

2) Install dependencies
   poetry install

3) Run dev server
   poetry run fastapi dev app/main.py

Endpoints
- GET /health
- POST /parse_prompt
  body: { "prompt": "..." }
  returns: ParsedTrip JSON (origin_text, destination_text, date, arrival_by_time, stops[])
  Parser extracts:
    - budget_max, category from phrases like “don’t want to spend more than $15 on breakfast”
    - rating_min from phrases like “at least 4 stars”, “4+ stars”
    - origin from “starting in/at …”, “living at …”, or “from …”
    - destination from “… traveling to …” (trims trailing date/time descriptors)

- POST /plan
  body: ParsedTrip JSON
  behavior:
    - Geocode origin/destination; Directions for route
    - For each stop: query Places and filter by price_level and rating_min
    - If no API key, returns multiple mocked options for UX testing

- POST /finalize
  body: { parsed_trip, selected: { [category]: PlaceOption } }
  behavior: recompute route with waypoints and return final polyline

Notes
- v1 intentionally ignores “on-the-way”/detour corridor logic; only price_level and rating are considered.
- If GOOGLE_MAPS_API_KEY is not set, the service uses mock coordinates and returns mocked breakfast options so the frontend flow is still testable.
