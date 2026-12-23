"""Offline regression checks for filtering, comparison and inventory."""
from pathlib import Path
from streamlit.testing.v1 import AppTest

app = AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=45)
app.session_state["stock"] = {4: 3}
app.session_state["catalogue_prices"] = ("EUR", 1.15)
app.run()
app.radio[0].set_value("📦 Component Catalogue").run()


def listing():
    assert not app.exception, app.exception
    return app.dataframe[0].value


assert len(listing()) == 50
app.toggle[0].set_value(True).run()
assert listing()["name"].tolist() == ["SG90"]
assert listing().iloc[0].unit_price == 3.45
app.toggle[0].set_value(False)
app.selectbox(key="cat_interface").set_value("I2C").run()
assert "BME280" in listing().name.tolist()
app.text_input[0].set_value("motion I²C").run()
assert "MPU6050" in listing().name.tolist()
app.text_input[0].set_value("[unknown").run()
assert not app.exception and app.info
next(b for b in app.button if b.label == "Reset filters").click().run()
assert len(listing()) == 50
app.multiselect[0].set_value(["SG90", "MG996R"]).run()
assert app.dataframe[1].value.name.tolist() == ["SG90", "MG996R"]
print("Catalogue filters, inventory, currency, reset and comparison passed.")
