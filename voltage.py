import pandas as pd
from pathlib import Path

DATA_PATH = Path(__file__).parent / "data" / "voltage.csv"

voltage_data = pd.read_csv(DATA_PATH)


def check_voltage(receiver, signal_voltage):

    board = voltage_data[
        voltage_data["name"] == receiver
    ]

    if board.empty:
        return "Voltage specifications unavailable."

    max_voltage = board.iloc[0]["max_input_voltage"]

    if signal_voltage > max_voltage:
        return (
            f"Warning! {signal_voltage}V exceeds "
            f"the {max_voltage}V input limit of {receiver}."
        )

    return "Signal does not exceed the specified maximum."


if __name__ == "__main__":

    print(check_voltage("ESP32 DevKit", 5))
    print(check_voltage("ESP32 DevKit", 3.3))
    print(check_voltage("Unknown Board", 5))