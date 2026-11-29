"""Country > Governorate > City (offline file) > Neighborhood (OpenStreetMap + cache).

Neighborhoods come from OpenStreetMap's free Overpass servers, which are often busy.
To keep the app fast and working even when they are down:
  1. every list that loads is saved in MongoDB (collection "neighborhood_cache"),
     so each city only needs OpenStreetMap once;
  2. all servers are asked at the same time, and we give up after ~12 seconds;
  3. after a failure we don't retry that city for 5 minutes (no slow page on every click);
  4. as a fallback we offer neighborhoods other users already entered in that city,
     and there is always an "Other" option to type your own.
"""
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import requests
import streamlit as st

from nearpal.db import city_key

# locations.json: {country: {governorate: [[city, lat, lon], ...]}}
# Source: github.com/dr5hn/countries-states-cities-database (ODbL)
DATA_FILE = Path(__file__).resolve().parent.parent / "locations.json"

# OpenStreetMap Overpass servers, all asked at once; the first good answer wins
OVERPASS_URLS = [
    "https://overpass-api.de/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
]
# Names people search for, shown next to the official name (the stored name doesn't change)
COUNTRY_LABELS = {
    "United States": "United States of America (USA, America)",
    "United Kingdom": "United Kingdom (UK, Britain, England)",
    "United Arab Emirates": "United Arab Emirates (UAE)",
    "Netherlands": "Netherlands (Holland)",
    "Czech Republic": "Czech Republic (Czechia)",
    "Turkey": "Turkey (Türkiye)",
    "Ivory Coast": "Ivory Coast (Côte d'Ivoire)",
    "Myanmar": "Myanmar (Burma)",
    "Eswatini": "Eswatini (Swaziland)",
    "Democratic Republic of the Congo": "Democratic Republic of the Congo (DR Congo, DRC)",
    "South Korea": "South Korea (Korea)",
}


def country_label(country):
    return COUNTRY_LABELS.get(country, country)


REQUEST_TIMEOUT = 12      # seconds per server (they run in parallel)
RETRY_AFTER = 5 * 60      # seconds to wait before retrying a city that failed
OTHER = "➕ Other (type it)"


@st.cache_data(show_spinner=False)
def load_locations():
    with open(DATA_FILE, encoding="utf-8") as f:
        return json.load(f)


def _ask_server(url, query):
    resp = requests.post(url, data={"data": query}, headers={"User-Agent": "nearpal/1.0"},
                         timeout=REQUEST_TIMEOUT)
    resp.raise_for_status()
    return resp.json().get("elements", [])


def fetch_from_osm(lat, lon, radius_m=10000):
    """Ask all Overpass servers in parallel; return sorted names, or raise ConnectionError."""
    query = (f'[out:json][timeout:10];node["place"~"^(suburb|neighbourhood|quarter)$"]'
             f"(around:{radius_m},{lat},{lon});out tags;")
    pool = ThreadPoolExecutor(max_workers=len(OVERPASS_URLS))
    futures = [pool.submit(_ask_server, url, query) for url in OVERPASS_URLS]
    try:
        for fut in as_completed(futures, timeout=REQUEST_TIMEOUT + 2):
            try:
                elements = fut.result()
            except Exception:
                continue
            names = {(e.get("tags", {}).get("name:en") or e.get("tags", {}).get("name")) for e in elements}
            return sorted(n for n in names if n)
    except Exception:
        pass
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
    raise ConnectionError("No Overpass server responded")


def neighborhoods_for(db, country, governorate, city, lat, lon):
    """Returns (names, source) where source is 'cache', 'osm', 'users' or 'none'."""
    key = city_key(country, governorate, city)
    if db is not None:
        cached = db.neighborhood_cache.find_one({"_id": key})
        if cached and cached.get("names"):
            return cached["names"], "cache"

    failed = st.session_state.setdefault("_osm_failed", {})
    recently_failed = time.time() - failed.get(key, 0) < RETRY_AFTER
    if lat is not None and lon is not None and not recently_failed:
        try:
            with st.spinner("Loading neighborhoods..."):
                names = fetch_from_osm(lat, lon)
            if names and db is not None:
                db.neighborhood_cache.update_one(
                    {"_id": key}, {"$set": {"names": names, "updated_at": datetime.now(timezone.utc)}},
                    upsert=True)
            if names:
                return names, "osm"
        except ConnectionError:
            failed[key] = time.time()

    if db is not None:  # neighborhoods other people already typed for this city
        used = sorted({n for n in db.parents.distinct("neighborhood", {"city_key": key}) if n})
        if used:
            return used, "users"
    return [], "none"


def location_picker(key="loc", db=None):
    """Cascading selectboxes. Returns dict(country, governorate, city, neighborhood)."""
    locations = load_locations()
    countries = list(locations.keys())
    country = st.selectbox("Country", countries, index=countries.index("Egypt"), key=f"{key}_country",
                           format_func=country_label)
    governorate = st.selectbox("Governorate", list(locations[country].keys()), key=f"{key}_gov")
    cities = locations[country][governorate]
    city_names = [c[0] for c in cities]
    city = st.selectbox("City", city_names, key=f"{key}_city")
    _, lat, lon = cities[city_names.index(city)]

    names, source = neighborhoods_for(db, country, governorate, city, lat, lon)
    neighborhood = ""
    if names:
        choice = st.selectbox("Neighborhood", names + [OTHER], key=f"{key}_hood")
        if source == "users":
            st.caption("The full neighborhood list is busy right now; these are neighborhoods "
                       "other families picked. Choose “Other” if yours isn't here.")
        if choice != OTHER:
            neighborhood = choice
    if not neighborhood:
        if not names:
            st.caption("The neighborhood list is busy right now; just type your neighborhood.")
        neighborhood = st.text_input("Your neighborhood", key=f"{key}_hood_txt")
    return {"country": country, "governorate": governorate, "city": city,
            "neighborhood": neighborhood.strip()}
