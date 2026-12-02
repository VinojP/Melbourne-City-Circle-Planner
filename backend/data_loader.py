import os
import pandas as pd
import requests

BASE = "https://data.melbourne.vic.gov.au/api/explore/v2.1/catalog/datasets"
CACHE_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "cache")

DATASETS = {
    "stops": "city-circle-tram-stops",
    "route": "city-circle-tram-route",
    "landmarks": "landmarks-and-places-of-interest-including-schools-theatres-health-services-spor",
}

TOURIST_THEMES = ["Leisure/Recreation", "Place Of Assembly", "Mixed Use"]


def fetch_all(dataset_id, page_size=100):
    """Fetch every record from a Melbourne Open Data dataset using offset paging."""
    rows, offset = [], 0
    while True:
        r = requests.get(
            f"{BASE}/{dataset_id}/records",
            params={"limit": page_size, "offset": offset},
            timeout=30,
        )
        r.raise_for_status()
        batch = r.json()["results"]
        if not batch:
            break
        rows.extend(batch)
        offset += page_size
    return pd.json_normalize(rows)


def clean_points(df, lat_col, lon_col):
    """Convert coordinates to numbers and drop missing or out-of-range rows."""
    df = df.copy()
    df["lat"] = pd.to_numeric(df[lat_col], errors="coerce")
    df["lon"] = pd.to_numeric(df[lon_col], errors="coerce")
    df = df.dropna(subset=["lat", "lon"])
    return df[df["lat"].between(-90, 90) & df["lon"].between(-180, 180)]


def load_stops():
    df = clean_points(fetch_all(DATASETS["stops"]), "geo_point_2d.lat", "geo_point_2d.lon")
    return df[["name", "stop_no", "lat", "lon"]]


def load_landmarks():
    df = clean_points(fetch_all(DATASETS["landmarks"]), "co_ordinates.lat", "co_ordinates.lon")
    df = df[df["theme"].isin(TOURIST_THEMES)]
    return df[["theme", "sub_theme", "feature_name", "lat", "lon"]]


def load_route():
    """Return the route as a list of segments, each a list of [lat, lon] points."""
    raw = fetch_all(DATASETS["route"])
    segments = []
    for segment in raw.loc[0, "geo_shape.geometry.coordinates"]:
        seg = [[float(lat), float(lon)] for lon, lat in segment]
        if len(seg) > 1:
            segments.append(seg)
    return segments


def cached(name, loader):
    """Load from a CSV cache if present, otherwise fetch and save."""
    os.makedirs(CACHE_DIR, exist_ok=True)
    path = os.path.join(CACHE_DIR, f"{name}.csv")
    if os.path.exists(path):
        return pd.read_csv(path)
    df = loader()
    df.to_csv(path, index=False)
    return df