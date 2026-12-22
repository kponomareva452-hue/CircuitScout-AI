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
