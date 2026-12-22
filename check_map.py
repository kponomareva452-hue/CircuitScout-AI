from streamlit.testing.v1 import AppTest
from pathlib import Path
from supplier_map import find_shops, build_map

shops = find_shops("Paris")
assert len(shops) == 3
assert build_map(shops).get_root().render().count("L.marker(") == 3
app = AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=30).run()
assert not app.exception, app.exception
app.radio[0].set_value("📍 Supplier Map").run()
assert not app.exception, app.exception
for query, expected in [("Paris", 3), ("75010", 1), ("London", 0), ("", 3)]:
    app.text_input[0].set_value(query).run()
    assert not app.exception, app.exception
    assert len(app.get("link_button")) == 2 * expected
    print(query or "Clear search", expected, "shops")
print("Map checks passed.")


from supplier_map import nearby, haversine_km, PARIS
from unittest.mock import patch

assert haversine_km(PARIS, PARIS) == 0
assert abs(haversine_km((0, 0), (0, 1)) - 111.195) < 0.001
assert abs(haversine_km((0, 179), (0, -179)) - 222.39) < 0.001
ordered = nearby(list(reversed(shops)), PARIS, 5)
assert [round(s["km"], 2) for s in ordered] == [1.42, 2.33, 3.12]
assert len(nearby(shops, PARIS, ordered[0]["km"])) == 1
for radius, count in [(1, 0), (2, 1), (3, 2), (5, 3), (10, 3), (25, 3), (50, 3)]:
    app.selectbox[0].set_value(radius).run()
    assert not app.exception, app.exception
    assert len(app.get("link_button")) == 2 * count
    print(radius, "km:", count, "shops")

# Simulate a map click at RAM, then exercise the actual reset button.
with patch("supplier_map.st_folium", return_value={
        "last_clicked": {"lat": 48.848199, "lng": 2.392919}}):
    app.run()
assert not app.exception, app.exception
assert any("RAM" in x.value and "0.00 km" in x.value for x in app.markdown)
app.button[0].click().run()
assert not app.exception, app.exception
assert app.session_state["supplier_origin"] == PARIS
print("Distance, sorting, simulated click and reset checks passed.")
