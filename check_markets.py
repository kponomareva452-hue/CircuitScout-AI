"""Offline regression for the Cambridge storefront and country changes."""
from pathlib import Path
from streamlit.testing.v1 import AppTest
from online_orders import links, market_for

for city in ("Cambridge, UK", "Cambridge UK", "Cambridge, United Kingdom", "London", "Cambridge, England"):
    assert market_for(city) == "United Kingdom", city
assert market_for("Paris, France") == market_for("Paris") == "France"
assert market_for("Cambridge") is None
assert market_for("Cambridge, USA") is None
assert links("ESP32 DevKit", "United Kingdom")["Amazon.co.uk"] == "https://www.amazon.co.uk/s?k=ESP32+DevKit"
assert links("SG90", "France")["Amazon.fr"].startswith("https://www.amazon.fr/")
a = AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=50).run()
a.radio[0].set_value("⚡ Project Builder").run()
a.text_area[0].set_value("Two SG90 servos")
a.text_input[0].set_value("Cambridge, UK")
a.selectbox[0].set_value("GBP")
a.button[0].click().run()
next(b for b in a.button if b.label=="Plan online orders").click().run()
assert not a.exception, a.exception
def enter(label, value):
    next(i for i in a.number_input if i.label == label).set_value(value).run()
    assert not a.exception, a.exception

def choose(country):
    next(i for i in a.segmented_control if i.label == "Shopping country").set_value(country).run()
    assert not a.exception, a.exception

assert a.selectbox[0].value == "Amazon.co.uk"
assert not any(b.label=="Check retailer prices" for b in a.button)
enter("£ / pack", 3.5)
enter("Delivery £", 2.)
assert a.metric[2].value == "£9.00", a.metric
choose("France")
assert a.selectbox[0].value == "Amazon.fr"
assert a.metric[2].value == "Pending"
enter("€ / pack", 5.)
enter("Delivery €", 3.)
assert a.metric[2].value == "€13.00"
choose("United Kingdom")
assert a.metric[2].value == "£9.00"
print("Cambridge UK, Paris, ambiguous cities, currency and separate quotes passed.")

# Recreate the two remaining lines from the wireless hand example.
import pandas as pd
parts = pd.read_csv(Path(__file__).parent / "data/components.csv").set_index("name")
parts = parts.loc[["Flex Sensor","Jumper Wires"]].reset_index()
parts["quantity"] = [5, 1]
parts["owned"] = 0
a.session_state["online_project"] = (parts, "Cambridge, UK", 100, "GBP")
a.run()
assert not a.exception, a.exception
for i, name in enumerate(parts.name):
    shops = links(name, "United Kingdom")
    assert len(shops) == 5 and set(shops) <= set(a.selectbox[i].options)
    assert all(name.replace(" ", "+") in url for url in shops.values())
assert len(a.get("link_button")) == 14, a.get("link_button")
a.selectbox[0].set_value("The Pi Hut").run()
enter("£ / pack", 7.)
a.selectbox[0].set_value("Cool Components").run()
assert a.number_input[2].value is None
enter("Units / pack", 2)
enter("£ / pack", 12.)
assert list(a.dataframe[0].value["Parts only"]) == ["£35.00","£36.00"]
a.selectbox[0].set_value("The Pi Hut").run()
a.selectbox[1].set_value("Kitronik").run()
prices = [w for w in a.number_input if w.label == "£ / pack"]
assert prices[0].value == 7.
prices[1].set_value(3.).run()
fees = [w for w in a.number_input if w.label == "Delivery £"]
assert len(fees)==2
fees[0].set_value(2.)
fees[1].set_value(4.)
a.run()
assert not a.exception and a.metric[2].value=="£44.00", a.metric
print("Five UK shops, example links, quote comparison and split delivery passed.")
