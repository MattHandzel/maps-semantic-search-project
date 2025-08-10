import { useEffect, useMemo, useState } from "react";
import { MapContainer, TileLayer, Polyline, Marker, Popup } from "react-leaflet";
import "leaflet/dist/leaflet.css";
import axios from "axios";
import L from "leaflet";

(() => {
  const retina = "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png";
  const icon = "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png";
  const shadow = "https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png";
  // @ts-ignore
  if ((window as any).__leafletIconPatched__) return;
  L.Icon.Default.mergeOptions({
    iconRetinaUrl: retina,
    iconUrl: icon,
    shadowUrl: shadow,
  });
  // @ts-ignore
  (window as any).__leafletIconPatched__ = true;
})();

type LatLng = { lat: number; lng: number };
type StopRequest = { category: string; budget_max?: number | null; rating_min?: number | null; tags?: string[] | null };
type ParsedTrip = {
  origin_text: string;
  destination_text: string;
  date?: string | null;
  arrival_by_time?: string | null;
  detour_limit_minutes?: number | null;
  stops: StopRequest[];
};
type PlaceOption = {
  name: string;
  place_id: string;
  location: LatLng;
  rating?: number | null;
  user_ratings_total?: number | null;
  price_level?: number | null;
  address?: string | null;
  open_now?: boolean | null;
  url?: string | null;
  category?: string | null;
};
type BaseRoute = {
  points: LatLng[];
  distance_meters?: number | null;
  duration_seconds?: number | null;
};
type PlanResponse = {
  base_route: BaseRoute;
  stop_options_by_category: Record<string, PlaceOption[]>;
  metadata: Record<string, any>;
};

const API_BASE = (import.meta as any).env.VITE_BACKEND_URL || "http://localhost:8000";

function BottomPrompt({
  onSubmit,
  minimized,
  setMinimized,
  loading,
}: {
  onSubmit: (text: string) => void;
  minimized: boolean;
  setMinimized: (v: boolean) => void;
  loading: boolean;
}) {
  const [text, setText] = useState("");
  return (
    <div style={{
      position: "fixed",
      left: 0,
      right: 0,
      bottom: 0,
      background: "white",
      borderTop: "1px solid #ddd",
      padding: minimized ? "8px 12px" : "16px",
      boxShadow: "0 -2px 12px rgba(0,0,0,0.08)",
      zIndex: 1000,
    }}>
      {minimized ? (
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <button onClick={() => setMinimized(false)} style={{ padding: "6px 10px" }}>Edit Query</button>
          <span style={{ color: "#555" }}>{loading ? "Planning..." : "Tap to expand and edit your trip query"}</span>
        </div>
      ) : (
        <div style={{ display: "flex", gap: 8 }}>
          <textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Describe your trip…"
            style={{ flex: 1, minHeight: 80, padding: 8 }}
          />
          <button
            onClick={() => {
              if (!text.trim()) return;
              onSubmit(text.trim());
              setMinimized(true);
            }}
            style={{ padding: "12px 16px" }}
          >
            Plan
          </button>
        </div>
      )}
    </div>
  );
}

function App() {
  const [minimized, setMinimized] = useState(false);
  const [loading, setLoading] = useState(false);
  const [parsed, setParsed] = useState<ParsedTrip | null>(null);
  const [plan, setPlan] = useState<PlanResponse | null>(null);
  const [selectedByCategory, setSelectedByCategory] = useState<Record<string, PlaceOption>>({});

  const center = useMemo<LatLng>(() => ({ lat: 43.0731, lng: -89.4012 }), []);

  async function submitPrompt(prompt: string) {
    try {
      setLoading(true);
      const parseRes = await axios.post(`${API_BASE}/parse_prompt`, { prompt });
      const parsedTrip: ParsedTrip = parseRes.data;
      setParsed(parsedTrip);
      const planRes = await axios.post(`${API_BASE}/plan`, parsedTrip);
      const planData: PlanResponse = planRes.data;
      setPlan(planData);
      const defaults: Record<string, PlaceOption> = {};
      Object.entries(planData.stop_options_by_category).forEach(([cat, options]) => {
        if (options[0]) defaults[cat] = options[0];
      });
      setSelectedByCategory(defaults);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  }
  useEffect(() => {
    (window as any).dev_submitPrompt = submitPrompt;
    (window as any).dev_setMinimized = setMinimized;
  }, []);

  useEffect(() => {
    try {
      if (typeof window !== "undefined" && window.location?.hash?.includes("auto")) {
        const prompt =
          "I am living at 777 University Avenue. traveling to Verona Wisconsin on 2025-08-09. I am planning on arriving to my friends house at around noon. Before then, I want to go to Breakfast. I am starting in the web 3 hacker house. I don't want to spend more than 15 dollars on breakfast.";
        setMinimized(true);
        submitPrompt(prompt);
      }
    } catch {}
  }, []);


  const polyPoints = plan?.base_route?.points?.map(p => [p.lat, p.lng]) as [number, number][] | undefined;

  return (
    <div style={{ width: "100vw", height: "100vh", position: "relative" }}>
      <MapContainer center={[center.lat, center.lng]} zoom={11} style={{ width: "100%", height: "100%" }}>
        <TileLayer
          attribution='&copy; OpenStreetMap contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        {polyPoints && <Polyline positions={polyPoints} color="#2563eb" />}
        {plan &&
          Object.entries(plan.stop_options_by_category).map(([cat, options]) => {
            return options.map((opt) => (
              <Marker key={opt.place_id} position={[opt.location.lat, opt.location.lng]}>
                <Popup>
                  <div style={{ minWidth: 220 }}>
                    <div style={{ fontWeight: 600 }}>{opt.name}</div>
                    <div style={{ color: "#555", fontSize: 12 }}>{opt.address}</div>
                    <div style={{ marginTop: 6, fontSize: 12 }}>
                      Rating: {opt.rating ?? "N/A"} | Price: {opt.price_level ?? "?"}
                    </div>
                    <button
                      style={{ marginTop: 8, padding: "6px 10px", background: "#2563eb", color: "white", borderRadius: 6 }}
                      onClick={() => {
                        setSelectedByCategory(prev => ({ ...prev, [cat]: opt }));
                      }}
                    >
                      Select for {cat}
                    </button>
                    <div style={{ marginTop: 8, fontSize: 12, color: "#666" }}>
                      Click other pins to see more {cat} options.
                    </div>
                  </div>
                </Popup>
              </Marker>
            ));
          })}
      </MapContainer>

      {loading && (
        <div style={{
          position: "absolute", inset: 0, background: "rgba(255,255,255,0.6)",
          display: "flex", alignItems: "center", justifyContent: "center", pointerEvents: "none"
        }}>
          <div style={{ padding: 16, background: "white", border: "1px solid #eee", borderRadius: 8 }}>
            Planning your route…
          </div>
        </div>
      )}

      <div style={{ position: "fixed", top: 12, right: 12, background: "white", padding: 12, borderRadius: 8, border: "1px solid #eee" }}>
        <div style={{ fontWeight: 600, marginBottom: 8 }}>Selected</div>
        {Object.entries(selectedByCategory).length === 0 ? (
          <div style={{ fontSize: 12, color: "#666" }}>Select a place for each category by clicking a marker.</div>
        ) : (
          Object.entries(selectedByCategory).map(([cat, opt]) => (
            <div key={cat} style={{ fontSize: 12, marginBottom: 6 }}>
              <strong>{cat}:</strong> {opt.name}
            </div>
          ))
        )}
        {parsed && Object.keys(selectedByCategory).length > 0 && (
          <button
            style={{ marginTop: 8, padding: "6px 10px", background: "#16a34a", color: "white", borderRadius: 6 }}
            onClick={async () => {
              try {
                setLoading(true);
                const res = await axios.post(`${API_BASE}/finalize`, {
                  parsed_trip: parsed,
                  selected: selectedByCategory,
                });
                const data = res.data as { final_route: BaseRoute };
                setPlan((prev) => prev ? { ...prev, base_route: (data as any).final_route } : prev);
              } catch (e) {
                console.error(e);
              } finally {
                setLoading(false);
              }
            }}
          >
            Finalize Route
          </button>
        )}
        {plan && (
          <div style={{ marginTop: 12 }}>
            <div style={{ fontWeight: 600, marginBottom: 6 }}>Options</div>
            <div style={{ maxHeight: 260, overflowY: "auto" }}>
              {Object.entries(plan.stop_options_by_category).map(([cat, options]) => (
                <div key={cat} style={{ marginBottom: 10 }}>
                  <div style={{ fontSize: 12, color: "#444", marginBottom: 4 }}>{cat}</div>
                  {options.map((opt) => (
                    <div key={opt.place_id} style={{ fontSize: 12, padding: 6, border: "1px solid #eee", borderRadius: 6, marginBottom: 6 }}>
                      <div style={{ fontWeight: 600 }}>{opt.name}</div>
                      <div style={{ color: "#666" }}>{opt.address}</div>
                      <div style={{ marginTop: 4 }}>Rating: {opt.rating ?? "N/A"} | Price: {opt.price_level ?? "?"}</div>
                      <button
                        style={{ marginTop: 6, padding: "4px 8px", background: "#2563eb", color: "white", borderRadius: 6 }}
                        onClick={() => setSelectedByCategory((prev) => ({ ...prev, [cat]: opt }))}
                      >
                        Select
                      </button>
                    </div>
                  ))}
                </div>
              ))}
            </div>
          </div>
        )}

      </div>

      <BottomPrompt onSubmit={submitPrompt} minimized={minimized} setMinimized={setMinimized} loading={loading} />
    </div>
  );
}

export default App;
