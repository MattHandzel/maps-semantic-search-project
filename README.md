Trip Planner MVP

Overview
- Frontend: Vite + React + TypeScript with Leaflet map
- Backend: FastAPI (Python) integrating Google Maps Platform (Geocoding, Directions, Places)
- Flow: User enters a free-text trip prompt → backend parses and plans → map shows base route and multiple options per requested stop; user selects options and finalizes the route
- v1 constraint: No “on the way” corridor/detour logic. Filtering and ranking use Google Places price_level and rating only.

Directory layout
- trip-planner-frontend/: React app
- trip-planner-backend/: FastAPI app

Prereqs
- Node.js LTS (npm)
- Python 3.12 + Poetry

Backend setup
1) cd trip-planner-backend
2) cp .env.example .env
3) Optional for live data: set GOOGLE_MAPS_API_KEY with Places, Directions, and Geocoding enabled
4) poetry install
5) poetry run fastapi dev app/main.py
   - Endpoints:
     - GET /health
     - POST /parse_prompt
     - POST /plan
     - POST /finalize

Frontend setup
1) cd trip-planner-frontend
2) cp .env.example .env (ensure VITE_BACKEND_URL=http://localhost:8000)
3) npm install
4) npm run dev
5) Open http://localhost:5173

Developer shortcuts
- Auto-run sample prompt: http://localhost:5173/#auto
- From the browser console:
  window.dev_submitPrompt("I am living at 777 University Avenue. traveling to Verona Wisconsin on 2025-08-09. I am planning on arriving to my friends house at around noon. Before then, I want to go to Breakfast. I am starting in the web 3 hacker house. I don't want to spend more than 15 dollars on breakfast.");

Notes
- If no GOOGLE_MAPS_API_KEY is set, the backend uses mock coordinates and returns mocked breakfast options (e.g., Original Pancake House) so the frontend flow remains fully testable.
- Selected panel and Options list render in a fixed panel at the top-right; it may not be visible in certain screenshots due to viewport cropping but is present and scrollable.
- Data is in-memory; restarting the backend clears state (acceptable for MVP).
# maps-semantic-search-project
