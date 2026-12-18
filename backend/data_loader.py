import os
import string
import pandas as pd
import requests

BASE = "https://data.melbourne.vic.gov.au/api/explore/v2.1/catalog/datasets"
CACHE_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "cache")

DATASETS = {
    "stops": "city-circle-tram-stops",
    "route": "city-circle-tram-route",
    "landmarks": "landmarks-and-places-of-interest-including-schools-theatres-health-services-spor",
    "food": "cafes-and-restaurants-with-seating-capacity",
}

# ANZSIC industry codes kept from the café dataset. Despite its name it also
# lists shops and other businesses, so only food and drink places are kept.
FOOD_INDUSTRY_CODES = {
    4511: "Cafe or restaurant",
    4512: "Takeaway food",
    4520: "Pub or bar",
}

TOURIST_THEMES = ["Leisure/Recreation", "Place Of Assembly", "Mixed Use"]

# Interest categories shown in the app, keyed by the dataset's sub_theme.
# Sub-themes not listed here (offices, car parks, gyms, private clubs) are not
# tourist attractions, so they are left out of the nearby results.
CATEGORY_BY_SUB_THEME = {
    "Art Gallery/Museum": "Arts & culture",
    "Theatre Live": "Arts & culture",
    "Cinema": "Arts & culture",
    "Library": "Arts & culture",
    "Function/Conference/Exhibition Centre": "Arts & culture",
    "Informal Outdoor Facility (Park/Garden/Reserve)": "Parks & outdoors",
    "Outdoor Recreation Facility (Zoo, Golf Course)": "Parks & outdoors",
    "Observation Tower/Wheel": "Parks & outdoors",
    "Indoor Recreation Facility": "Parks & outdoors",
    "Major Sports & Recreation Facility": "Sport",
}
FOOD = "Food & drink"
CATEGORIES = ["Arts & culture", "Parks & outdoors", "Sport", FOOD]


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


def fetch_export(dataset_id):
    """Download a whole dataset in one request.

    The records endpoint used by fetch_all stops at 10,000 rows (offset + limit),
    which is too few for large datasets such as the café census, so this uses
    the export endpoint instead.
    """
    r = requests.get(f"{BASE}/{dataset_id}/exports/json", timeout=120)
    r.raise_for_status()
    return pd.json_normalize(r.json())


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


def load_food():
    """Food and drink places from the latest year of the café census, one row per business."""
    df = clean_points(fetch_export(DATASETS["food"]), "latitude", "longitude")
    df["year"] = pd.to_numeric(df["census_year"].astype(str).str[:4], errors="coerce")
    df = df[df["year"] == df["year"].max()]
    df["code"] = pd.to_numeric(df["industry_anzsic4_code"], errors="coerce")
    df = df[df["code"].isin(FOOD_INDUSTRY_CODES)]
    # Indoor and outdoor seating are separate rows for the same business.
    df = df.drop_duplicates(subset=["trading_name", "business_address"])
    return pd.DataFrame({
        "theme": FOOD,
        "sub_theme": df["code"].map(FOOD_INDUSTRY_CODES),
        # capwords, not str.title, so "LUCY LIU'S" becomes "Lucy Liu's", not "Lucy Liu'S".
        "feature_name": df["trading_name"].str.lower().map(string.capwords),
        "lat": df["lat"],
        "lon": df["lon"],
        "category": FOOD,
    })


def load_route():
    """Return the route as a list of segments, each a list of [lat, lon] points."""
    raw = fetch_all(DATASETS["route"])
    segments = []
    for segment in raw.loc[0, "geo_shape.geometry.coordinates"]:
        seg = [[float(lat), float(lon)] for lon, lat in segment]
        if len(seg) > 1:
            segments.append(seg)
    return segments


def add_categories(df):
    """Tag each landmark with an interest category and drop non-tourist places."""
    df = df.assign(category=df["sub_theme"].map(CATEGORY_BY_SUB_THEME))
    return df.dropna(subset=["category"]).reset_index(drop=True)


def cached(name, loader):
    """Load from a CSV cache if present, otherwise fetch and save."""
    os.makedirs(CACHE_DIR, exist_ok=True)
    path = os.path.join(CACHE_DIR, f"{name}.csv")
    if os.path.exists(path):
        return pd.read_csv(path)
    df = loader()
    df.to_csv(path, index=False)
    return df