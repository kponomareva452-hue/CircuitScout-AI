"""Offline check of the actual Project Builder to Supplier Map workflow."""
from pathlib import Path
from streamlit.testing.v1 import AppTest
import pandas as pd

root = Path(__file__).parent
catalogue = pd.read_csv(root / "data/components.csv")
servo = int(catalogue.loc[catalogue.name == "SG90","id"].iloc[0])
app = AppTest.from_file(str(root / "app.py"), default_timeout=40)
app.session_state["stock"] = {servo: 1}
app.run()
app.radio[0].set_value("⚡ Project Builder").run()
app.text_area[0].set_value("Two SG90 servos")
app.text_input[0].set_value("Paris")
app.button[0].click().run()
assert not app.exception, app.exception
next(b for b in app.button if b.label == "Find suppliers for this list").click().run()
assert not app.exception, app.exception
assert app.radio[0].value == "📍 Supplier Map"
assert app.dataframe[0].value[["name","quantity"]].values.tolist() == [["SG90", 1]]
assert app.dataframe[0].value["subtotal"].iloc[0] == 3
app.selectbox[0].set_value(2).run()
assert app.dataframe[0].value.quantity.iloc[0] == 1
app.session_state["stock"] = {servo: 2}
app.run()
assert any("covers this project" in msg.value for msg in app.success)
next(b for b in app.button if b.label == "Remove list from map").click().run()
assert not app.exception and "map_project" not in app.session_state
assert app.session_state["stock"][servo] == 2
print("Project-to-map checks passed.")
