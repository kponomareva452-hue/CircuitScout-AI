"""Offline GeoNames lookup. Source: https://www.geonames.org/ (CC BY 4.0).
Selected fields from geonamescache 3.0.2, cities5000, sorted by population.
"""
import csv
import gzip
import unicodedata
from functools import lru_cache
from pathlib import Path
import streamlit as st

DATA = Path(__file__).parent / "data" / "cities.csv.gz"
COUNTRIES = {"uk":"gb", "u.k.":"gb", "great britain":"gb", "usa":"us",
             "united states of america":"us", "украіна":"ua", "deutschland":"de"}
ALIASES = {"киів":"kyiv", "київ":"kyiv", "kiev":"kyiv", "londres":"london"}


def normal(text):
    text = unicodedata.normalize("NFKD", text.casefold())
    return " ".join("".join(c for c in text if not unicodedata.combining(c)).split())


@lru_cache(maxsize=1)
def index():
    cities = {}
    with gzip.open(DATA, "rt", encoding="utf-8", newline="") as file:
        for name, code, country, region, lat, lon in csv.reader(file):
            cities.setdefault(normal(name), []).append(
                (name, code.lower(), country, region, float(lat), float(lon)))
    return cities


def lookup(text):
    city, _, country = normal(text).partition(",")
    country = COUNTRIES.get(country.strip(), country.strip())
    city = ALIASES.get(city.strip(), city.strip())
    return [row for row in index().get(city, [])
            if not country or country in (row[1], normal(row[2]))]


def choose(row):
    name, code, country, region, lat, lon = row
    state = st.session_state
    state["supplier_origin"] = (lat, lon)
    state["city_label"] = f"{name}, {country}"
    state.pop("city_options", None)
    state.pop("city_warning", None)
    state.pop("osm_result", None)
    state["shop_filter"] = ""


def locate(text):
    state = st.session_state
    state.pop("city_options", None)
    state.pop("city_warning", None)
    matches = lookup(text)
    if len(matches) == 1:
        choose(matches[0])
    elif matches:
        state["city_options"] = matches
    else:
        state["city_warning"] = "City not found. Try City, Country or click the map. The starting point has not changed."


def typed():
    locate(st.session_state["city_query"])


def city_controls():
    st.text_input("Move map to a city · press Enter", key="city_query",
                  placeholder="Cambridge, UK", on_change=typed)
    st.caption("City centres from [GeoNames](https://www.geonames.org/) · "
               "[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · adapted offline index")
    if st.session_state.get("city_warning"):
        st.warning(st.session_state["city_warning"])
    rows = st.session_state.get("city_options")
    if rows:
        st.info("Several places match. Choose one to move the map. Until then the previous point stays active.")
        choices = {f"{n}, {country} · {region} ({lat:.5f}, {lon:.5f})": row
                   for row in rows for n, code, country, region, lat, lon in [row]}
        st.selectbox("Choose a city", list(choices), index=None, key="city_choice",
                     on_change=apply_choice, args=(choices,))


def apply_choice(choices):
    key = st.session_state.get("city_choice")
    if key in choices:
        choose(choices[key])


def manual_point(point):
    state = st.session_state
    for key in ("city_label","city_options","city_warning","city_query"):
        state.pop(key, None)
    state["supplier_origin"] = point
