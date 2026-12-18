import networkx as nx
import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

import pandas as pd

from data_loader import CATEGORIES, FOOD, add_categories, cached, load_food, load_stops, load_landmarks, load_route
from routing import load_walk_network, walk_minutes

app = FastAPI(title="City Circle Planner API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"])

stops = cached("stops", load_stops)
landmarks = pd.concat(
    [add_categories(cached("landmarks", load_landmarks)), cached("food", load_food)],
    ignore_index=True,
)
route = load_route()
walk = load_walk_network(stops)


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
def nearby(stop_no: str, radius_m: int = 500, category: str | None = None, limit: int = 25):
    if category is not None and category not in CATEGORIES:
        raise HTTPException(status_code=400, detail=f"Unknown category. Use one of: {', '.join(CATEGORIES)}")
    s = find_stop(stop_no)
    # Straight-line distance first, to pick candidates cheaply.
    dy = (landmarks["lat"] - s["lat"]) * 111_000
    dx = (landmarks["lon"] - s["lon"]) * 111_000 * np.cos(np.radians(s["lat"]))
    result = landmarks.assign(straight_m=np.hypot(dx, dy))
    result = result[result["straight_m"] <= radius_m]
    if category is None:
        # "All sights" means attractions; food has its own filter because the
        # CBD has hundreds of cafés that would otherwise fill the list.
        result = result[result["category"] != FOOD]
    else:
        result = result[result["category"] == category]
    # Then the real walking distance along footpaths, for the candidates only.
    walk_m = walk.distances_to_points(s["lat"], s["lon"], result["lat"], result["lon"], cutoff_m=radius_m * 3)
    result = result.assign(dist_m=np.where(np.isnan(walk_m), result["straight_m"], walk_m).round())
    result["walk_min"] = walk_minutes(result["dist_m"])
    result = result.drop(columns="straight_m").sort_values("dist_m").head(limit)
    return result.to_dict("records")


@app.get("/stops/{stop_no}/walk")
def walk_route(stop_no: str, lat: float, lon: float):
    """Walking path from a stop to a point, for drawing on the map."""
    s = find_stop(stop_no)
    try:
        path, length = walk.route(s["lat"], s["lon"], lat, lon)
    except nx.NetworkXNoPath:
        raise HTTPException(status_code=404, detail="No walking route found")
    return {"path": path, "dist_m": round(length), "walk_min": int(walk_minutes(length))}


def find_stop(stop_no):
    match = stops[stops["stop_no"].astype(str) == stop_no]
    if match.empty:
        raise HTTPException(status_code=404, detail="Stop not found")
    return match.iloc[0]