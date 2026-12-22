"""Look up mapped shops only when the user requests it."""
from urllib.parse import urlsplit
import requests
import streamlit as st

API = "https://overpass-api.de/api/interpreter"
KINDS = {"electronic_parts": "Electronic parts", "radiotechnics": "Radio electronics",
         "electronics": "General electronics"}
LIMIT = 500


def website(value):
    try:
        parts = urlsplit(value)
        if (parts.scheme in ("https", "http") and parts.hostname and not parts.username
                and not any(ch.isspace() or ch == chr(92) for ch in value)):
            return value
    except ValueError:
        pass
    return ""


def parse_shops(payload):
    if not isinstance(payload, dict) or payload.get("remark") or not isinstance(payload.get("elements"), list):
        raise ValueError("Incomplete Overpass response")
    shops = []
    for item in payload["elements"]:
        if not isinstance(item, dict):
            continue
        tags = item.get("tags") or {}
        point = item.get("center", item)
        try:
            lat, lon = float(point["lat"]), float(point["lon"])
            kind = KINDS[tags["shop"]]
            source = f"https://www.openstreetmap.org/{item['type']}/{int(item['id'])}"
        except (KeyError, TypeError, ValueError):
            continue
        if not (-90 <= lat <= 90 and -180 <= lon <= 180) or item['type'] not in ('node','way','relation'):
            continue
        address = " ".join(tags.get("addr:" + key, "") for key in
                           ("housenumber", "street", "postcode", "city")).strip()
        shops.append(dict(name=tags.get("name") or kind, lat=lat, lon=lon,
                          address=address or "Street address unavailable", kind=kind,
                          source=source, website=website(tags.get("website") or tags.get("contact:website",""))))
    return shops, len(payload["elements"]) >= LIMIT


@st.cache_data(ttl=1800, max_entries=64, show_spinner=False)
def fetch_shops(lat, lon, km):
    # The search centre is rounded to about 100 m. Pad the search and
    # then use the exact distance locally to keep boundary results.
    metres = int(km * 1000) + 100
    kinds = "|".join(KINDS)
    query = (f'[out:json][timeout:16];nwr["shop"~"^({kinds})$"]'
             f'(around:{metres},{lat:.3f},{lon:.3f});out center {LIMIT};')
    response = requests.post(API, data={"data": query}, timeout=(4, 21),
                             headers={"User-Agent": "CircuitScout-AI/3.0 (https://github.com/kponomareva452-hue/CircuitScout-AI)"})
    response.raise_for_status()
    return parse_shops(response.json())
