"""Small curated supplier directory. No location permission or API key needed."""
import csv
from html import escape
from pathlib import Path
from urllib.parse import urlencode

import folium
import streamlit as st
from streamlit_folium import st_folium

DATA = Path(__file__).parent / "data" / "suppliers.csv"


def find_shops(query):
    words = query.casefold().replace(",", " ").split()
    with DATA.open(encoding="utf-8-sig", newline="") as file:
        shops = list(csv.DictReader(file))
    return [s for s in shops if all(
        word in (s["name"] + " " + s["address"]).casefold() for word in words
    )]


def directions(shop):
    return "https://www.google.com/maps/dir/?" + urlencode(
        {"api": 1, "destination": shop["address"]}
    )


def build_map(shops):
    points = [(float(s["lat"]), float(s["lon"])) for s in shops]
    city_map = folium.Map(location=points[0], zoom_start=16, control_scale=True)
    for shop, point in zip(shops, points):
        name = escape(shop["name"])
        popup = (f"<b>{name}</b><br>{escape(shop['address'])}<br>"
                 f'<a href="{escape(directions(shop))}" target="_blank" '
                 'rel="noopener noreferrer">Get directions</a>')
        folium.Marker(point, tooltip=name, popup=folium.Popup(popup, max_width=250),
                      icon=folium.Icon(color="orange", icon="shopping-cart")).add_to(city_map)
    if len(points) > 1:
        city_map.fit_bounds(points, padding=(35, 35), max_zoom=16)
    return city_map


def show_supplier_map():
    st.title("Supplier Map")
    st.caption("Paris • Curated electronics shops. Check stock and opening hours with the shop before travelling.")
    query = st.text_input("Search by shop, city or postcode", placeholder="Paris, 75010 or Letmeknow")
    shops = find_shops(query)
    if not shops:
        st.info("No matches in the Paris directory. Clear the search to see all shops.")
        return

    st.subheader(f"{len(shops)} supplier" + ("s" if len(shops) != 1 else ""))
    key = "shops-" + "-".join(s["name"] for s in shops)
    st_folium(build_map(shops), key=key, height=380, use_container_width=True,
              returned_objects=[])
    st.caption("Approximate locations • Map data © OpenStreetMap contributors")
    for shop in shops:
        with st.container(border=True):
            st.markdown(f"**{shop['name']}**")
            st.write(shop["address"])
            left, right = st.columns(2)
            left.link_button("Shop website", shop["website"])
            right.link_button("Get directions ↗", directions(shop))


if __name__ == "__main__":
    show_supplier_map()
