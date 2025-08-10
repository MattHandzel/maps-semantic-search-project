Trip Planner Frontend

Stack
- Vite + React + TypeScript
- Leaflet + react-leaflet for the map
- axios for API calls
- Tailwind + shadcn preinstalled in template (lightly used)

Env
- Copy .env.example to .env
- VITE_BACKEND_URL=http://localhost:8000 (or your deployed backend)

Run locally
1) npm install
2) npm run dev
3) Open http://localhost:5173

Developer shortcuts
- Auto-run sample flow: open http://localhost:5173/#auto
- Console hook to submit a prompt:
  window.dev_submitPrompt("I am living at 777 University Avenue. traveling to Verona Wisconsin on 2025-08-09. I am planning on arriving to my friends house at around noon. Before then, I want to go to Breakfast. I am starting in the web 3 hacker house. I don't want to spend more than 15 dollars on breakfast.")

UI flow
- Bottom prompt textbox. After submit it minimizes and a loading state shows.
- Map displays:
  - Base route polyline
  - Markers for candidate stops with popups
- Right-side Options panel lists multiple choices per category with Select buttons
- Selected panel summarizes your current picks; click Finalize Route to re-route with waypoints

Notes
- In v1, “on the way” constraints are intentionally ignored. Ranking uses price_level and rating when provided by the backend.
- The backend may use mocked options if no Google Maps API key is configured. The UI remains fully testable in that mode.
