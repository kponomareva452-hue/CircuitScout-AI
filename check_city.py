"""Offline checks for city lookup and the shopping-list handoff."""
from pathlib import Path
from streamlit.testing.v1 import AppTest
from city_search import lookup

assert len(lookup("Cambridge")) > 1
assert lookup("Cambridge, UK") == lookup("cambridge,united kingdom")
assert lookup("Київ, Україна") == lookup("Kyiv, UA")
assert not lookup("Missing-place-123")
app = AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=40).run()
app.radio[0].set_value("⚡ Project Builder").run()
app.text_area[0].set_value("Two SG90 servos")
app.text_input[0].set_value("Cambridge, UK")
app.button[0].click().run()
next(b for b in app.button if b.label == "Find suppliers for this list").click().run()
assert not app.exception, app.exception
assert app.session_state["supplier_origin"] == (52.2, 0.11667)
assert app.get("download_button")
app.text_input(key="city_query").set_value("Missing-place-123").run()
assert app.warning and app.session_state["supplier_origin"] == (52.2, 0.11667)
app.text_input(key="city_query").set_value("Cambridge").run()
pick = app.selectbox(key="city_choice")
pick.set_value(next(x for x in pick.options if "United States" in x)).run()
assert app.session_state["supplier_origin"][1] < 0
app.text_input(key="city_query").set_value("London, UK").run()
assert app.session_state["supplier_origin"] == (51.50853, -0.12574)
next(b for b in app.button if b.label == "Reset to central Paris").click().run()
assert not app.exception and app.session_state["supplier_origin"] == (48.8566, 2.3522)
print("City lookup, project handoff, CSV button, ambiguity, unknown city and reset passed.")
