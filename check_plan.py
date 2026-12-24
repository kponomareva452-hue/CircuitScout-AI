from pathlib import Path
import pandas as pd
from project_plan import project_plan


def run():
    data = pd.read_csv(Path(__file__).parent / "data/components.csv").set_index("name")
    parts = data.loc[["ESP32 DevKit","SG90","PCA9685","Flex Sensor","Jumper Wires"]].reset_index()
    parts["quantity"] = [2,5,1,5,1]
    parts["owned"] = [2,5,0,0,0]
    plan = project_plan("Robotic hand controlled by a wireless glove", parts, 120, "EUR", 1.15, [])
    for expected in ["€102.93","€35.65","€67.28","€52.72","7 units to buy","SG90"]:
        assert expected in plan.decode(), expected
    over = project_plan("<script>", parts, 60, "EUR", 1.15, ["Check A & B"]).decode()
    assert "Over budget by" in over and "€7.28" in over
    assert "<script>" not in over and "&lt;script&gt;" in over and "Check A &amp; B" in over
    parts["owned"] = parts.quantity + 1
    full = project_plan("Test", parts, 50, "GBP", 1, []).decode()
    assert "0 units to buy" in full and "£0.00" in full and "£50.00" in full
    print("Project plan checks passed.")
    return plan


if __name__ == "__main__":
    run()
