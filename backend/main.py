import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from data_loader import CATEGORIES, add_categories, cached, load_stops, load_landmarks, load_route

app = FastAPI(title="City Circle Planner API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"])

stops = cached("stops", load_stops)
landmarks = add_categories(cached("landmarks", load_landmarks))
route = load_route()


@app.get("/stops")
def get_stops():
    return stops.to_dict("records")


@app.get("/route")
def get_route():
    return route


@app.get("/categories")
def get_categories():
    return CATEGORIES


@app.get("/stops/{stop_no}/nearby")
def nearby(stop_no: str, radius_m: int = 500, category: str | None = None):
    if category is not None and category not in CATEGORIES:
        raise HTTPException(status_code=400, detail=f"Unknown category. Use one of: {', '.join(CATEGORIES)}")
    match = stops[stops["stop_no"].astype(str) == stop_no]
    if match.empty:
        raise HTTPException(status_code=404, detail="Stop not found")
    s = match.iloc[0]
    dy = (landmarks["lat"] - s["lat"]) * 111_000
    dx = (landmarks["lon"] - s["lon"]) * 111_000 * np.cos(np.radians(s["lat"]))
    result = landmarks.assign(dist_m=np.hypot(dx, dy).round())
    result["walk_min"] = (result["dist_m"] / 80).round()
    result = result[result["dist_m"] <= radius_m].sort_values("dist_m")
    if category is not None:
        result = result[result["category"] == category]
    return result.to_dict("records")