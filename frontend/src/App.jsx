import { useEffect, useState } from "react";
import { MapContainer, TileLayer, Marker, Popup, Polyline } from "react-leaflet";
import "leaflet/dist/leaflet.css";
import L from "leaflet";
import markerIcon from "leaflet/dist/images/marker-icon.png";
import markerShadow from "leaflet/dist/images/marker-shadow.png";
import "./App.css";

L.Marker.prototype.options.icon = L.icon({
  iconUrl: markerIcon,
  shadowUrl: markerShadow,
  iconAnchor: [12, 41],
});

const API = "http://localhost:8000";
const ALL = "All sights";
const CATEGORIES = [ALL, "Arts & culture", "Parks & outdoors", "Sport", "Food & drink"];

export default function App() {
  const [stops, setStops] = useState([]);
  const [route, setRoute] = useState([]);
  const [selected, setSelected] = useState(null);
  const [nearby, setNearby] = useState([]);
  const [category, setCategory] = useState(ALL);

  useEffect(() => {
    fetch(`${API}/stops`).then((r) => r.json()).then(setStops);
    fetch(`${API}/route`).then((r) => r.json()).then(setRoute);
  }, []);

  useEffect(() => {
    if (!selected) return;
    const params = new URLSearchParams({ radius_m: 600 });
    if (category !== ALL) params.set("category", category);
    fetch(`${API}/stops/${selected.stop_no}/nearby?${params}`)
      .then((r) => r.json())
      .then(setNearby);
  }, [selected, category]);

  function selectStop(stop) {
    setSelected(stop);
  }

  return (
    <div className="layout">
      <aside className="panel">
        <h1>City Circle Tram Planner</h1>
        {!selected && <p>Click a tram stop on the map to see nearby attractions.</p>}
        {selected && (
          <>
            <h2>{selected.name}</h2>
            <p>Stop {selected.stop_no}</p>
            <div className="filters">
              {CATEGORIES.map((c) => (
                <button
                  key={c}
                  className={c === category ? "active" : ""}
                  onClick={() => setCategory(c)}
                >
                  {c}
                </button>
              ))}
            </div>
            <h3>Nearby ({nearby.length})</h3>
            {nearby.length === 0 && <p>Nothing in this category within a 600 m walk.</p>}
            <ul>
              {nearby.map((l, i) => (
                <li key={i}>
                  <strong>{l.feature_name}</strong>
                  <br />
                  <small>{l.sub_theme} · {l.walk_min} min walk</small>
                </li>
              ))}
            </ul>
          </>
        )}
      </aside>

      <MapContainer center={[-37.8136, 144.9631]} zoom={14} className="map">
        <TileLayer
          attribution="&copy; OpenStreetMap contributors"
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        {route.map((seg, i) => (
          <Polyline key={i} positions={seg} color="#c8102e" weight={4} />
        ))}
        {stops.map((s) => (
          <Marker
            key={s.stop_no}
            position={[s.lat, s.lon]}
            eventHandlers={{ click: () => selectStop(s) }}
          >
            <Popup>{s.name}</Popup>
          </Marker>
        ))}
      </MapContainer>
    </div>
  );
}