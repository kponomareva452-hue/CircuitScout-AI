"""Offline stock, CSV validation and inventory display checks."""
from pathlib import Path
import pandas as pd
from streamlit.testing.v1 import AppTest
from inventory_ui import export_csv, read_csv, unpack

root = Path(__file__).parent
parts = pd.read_csv(root / "data/components.csv")
sample = parts.iloc[:4].copy()
sample["owned"] = [2,0,0,5]
assert read_csv(export_csv(sample), parts) == {1:2,2:0,3:0,4:5}
assert unpack('{"1":2,"4":5}', parts.id) == {1:2,4:5}
for bad in ("SG90,-1","SG90,1000","SG90,1.5","SG90,3\nsg90,2","Missing,2","SG90,5,4"):
    try:
        read_csv(("Component,Owned\n"+bad).encode(), parts)
    except ValueError:
        continue
    raise AssertionError(bad)
for bad in ('{"1":true}', '{"1":1000}', '{"900":3}', '[]'):
    try:
        unpack(bad, parts.id)
    except ValueError:
        continue
    raise AssertionError(bad)
app = AppTest.from_file(str(root/"app.py"),default_timeout=45)
app.session_state["stock"] = {1:2,4:5}
app.run()
app.radio[0].set_value("🧰 My Inventory").run()
assert not app.exception, app.exception
assert [m.value for m in app.metric]==["2","7","£31.00"]
app.text_input[0].set_value("SG90").run()
assert app.dataframe[0].value.owned.tolist()==[5]
assert app.metric[1].value=="7"
print("CSV round trip, validation, stock totals and filters passed.")
