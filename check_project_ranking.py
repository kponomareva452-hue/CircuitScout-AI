"""Offline checks with the Paris directory and a simulated inventory edit."""
from pathlib import Path
from streamlit.testing.v1 import AppTest
from supplier_map import find_shops, nearby, PARIS
from project_match import for_project, evidence

shops = nearby(find_shops(""), PARIS, 5)
def order(parts):
    return for_project(shops,"My shopping list",False,parts)

assert order({"Resistor Kit":"Passive component"})[0]["name"] == "RAM Électronique"
assert order({"SG90":"Servo motor"})[0]["name"] == "Letmeknow"
assert order({"SG90":"Servo motor"})[0]["products"]["SG90"].startswith("https://")
assert not evidence({"source":"osm","name":"Letmeknow"},{"SG90":"Servo motor"})[0]
assert evidence({"name":"Example Robotics","kind":"General electronics"},{"SG90":"Servo motor"})[2] == ["SG90"]
assert for_project(shops,"Nearest first",False,{"Resistor Kit":"Passive component"})[0]["name"]=="Letmeknow"

app = AppTest.from_file(str(Path(__file__).with_name("app.py")),default_timeout=40).run()
app.radio[0].set_value("⚡ Project Builder").run()
app.text_area[0].set_value("Only an SG90 and a Resistor Kit")
app.text_input[0].set_value("Paris, France")
app.button[0].click().run()
next(b for b in app.button if b.label == "Find suppliers for this list").click().run()
assert not app.exception, app.exception
assert any("1. Letmeknow" in m.value for m in app.markdown)
assert any("SG90 · product page" in m.value for m in app.markdown)
app.session_state["stock"] = {4:1}
app.run()
assert any("1. RAM" in m.value for m in app.markdown)
assert not any("SG90 · product page" in m.value for m in app.markdown)
app.session_state["stock"] = {4:1,48:1}
app.run()
assert not app.exception and all("My shopping list" not in box.options for box in app.selectbox)
print("Project ranking, catalogue links, inventory changes and empty list passed.")
