"""Rehearse the robotic hand in Streamlit with sample stock and no live requests."""
from pathlib import Path
from streamlit.testing.v1 import AppTest
from builder_ui import EXAMPLES_BY_NAME

def run(stock, expected):
    app = AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=60)
    app.session_state["stock"] = stock.copy()
    app.run()
    app.radio[0].set_value("⚡ Project Builder").run()
    app.text_area[0].set_value(EXAMPLES_BY_NAME["Wireless robotic hand"])
    app.text_input[0].set_value("Paris, France")
    app.number_input[0].set_value(120)
    app.selectbox[0].set_value("EUR")
    app.button[0].click().run()
    assert not app.exception, app.exception
    values = [m.value for m in app.metric]
    print(values)
    assert values == expected, values
    next(b for b in app.button if b.label=="Find suppliers for this list").click().run()
    assert not app.exception, app.exception
    parts = app.dataframe[0].value
    assert parts.quantity.sum() == (7 if stock else 14)
    if stock:
        assert set(parts.name)=={"PCA9685","Flex Sensor","Jumper Wires"}
    print(parts.to_string(index=False))

if __name__=="__main__":
    run({}, ["€102.93","€0.00","€102.93"])
    run({1:2,4:5}, ["€102.93","€35.65","€67.28"])
    print("Robotic hand demo passed.")
