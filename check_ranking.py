"""Simulate a crowded search offline with seven distant specialists."""
from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from supplier_map import build_map, nearby
from relevance import rank_shops, relevance

origin = (51.52925, -0.13184)
sample = [dict(name=f"Sample {i}", lat=origin[0]+i/2000, lon=origin[1],
               source=f"https://www.openstreetmap.org/node/{i+1}",
               kind="Electronic parts" if i >= 422 else "General electronics",
               website="", address="Example address") for i in range(429)]
rows = nearby(sample, origin, 50)
ranked = rank_shops(rows)
assert len(ranked) == 429
assert [s["name"] for s in ranked[:7]] == [f"Sample {i}" for i in range(422, 429)]
assert len(rank_shops(rows, hide_general=True)) == 7
assert rank_shops(rows, "Nearest first")[0]["km"] == 0
assert relevance(dict(sample[0],name="Arduino Robotics"))[0] == 2
assert relevance(dict(sample[0],name="Mobile Phone Repair"))[0] == 0
html = build_map(ranked, origin, 50).get_root().render()
assert "L.markerClusterGroup(" in html and html.count("L.marker(") == 429
assert "Shop 51 · General electronics" in html
app = AppTest.from_file(str(Path(__file__).with_name("supplier_map.py")),default_timeout=40)
app.session_state["supplier_origin"] = origin
with patch("osm_shops.fetch_shops",return_value=(sample,False)) as fetch:
    app.run()
    app.selectbox[0].set_value(50).run()
    app.button[1].click().run()
    assert not app.exception, app.exception
    assert app.subheader[0].value.startswith("429 ")
    assert len(app.get("link_button")) == 50
    assert app.text[0].value.startswith("1. Sample 422 ")
    app.selectbox[2].set_value(50).run()
    assert app.text[0].value.startswith("51. Sample 43 ")
    app.selectbox[2].set_value(400).run()
    assert len(app.get("link_button")) == 29
    app.selectbox[1].set_value("Nearest first").run()
    assert app.text[0].value.startswith("1. Sample 0 ")
    app.checkbox[0].check().run()
    assert app.subheader[0].value.startswith("7 ")
    assert fetch.call_count == 1
print("Ranking, 429 clustered markers, card pages, sorting and filtering passed.")
