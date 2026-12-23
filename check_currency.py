from pathlib import Path
from streamlit.testing.v1 import AppTest
from prices import shopping_list, shopping_csv
import pandas as pd

parts = pd.DataFrame([dict(name="SG90", price_gbp=3, quantity=2, owned=1)])
items, total, saved = shopping_list(parts, 1.15)
assert total == saved == 3.45
assert "Estimate EUR" in shopping_csv(items,"EUR").decode("utf-8-sig")
assert parts.price_gbp[0] == 3
a = AppTest.from_file(str(Path(__file__).with_name("app.py")),default_timeout=45).run()
a.radio[0].set_value("⚡ Project Builder").run()
a.text_area[0].set_value("Two SG90 servos")
a.text_input[0].set_value("Paris")
a.selectbox[0].set_value("EUR")
a.button[0].click().run()
assert not a.exception, a.exception
assert a.metric[-1].value == "€6.90"
a.number_input(key="rate_EUR").set_value(1.20).run()
assert a.metric[-1].value == "€7.20"
assert any("€42.80" in x.value for x in a.success)
a.selectbox[0].set_value("GBP").run()
assert a.metric[-1].value == "£6.00"
a.selectbox[0].set_value("EUR").run()
next(b for b in a.button if b.label=="Find suppliers for this list").click().run()
assert not a.exception and any("€" in x.value for x in a.markdown)
a.radio[0].set_value("📦 Component Catalogue").run()
assert not a.exception and "unit_price" in a.dataframe[0].value
print("Currency, rate edits, inventory, budget, map, catalogue and CSV passed.")
