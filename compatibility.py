def check_compatibility(parts):

    warnings = []

    sensors = parts[
        parts["name"].isin(["BME280", "BMP280"])
    ]

    quantity = sensors["quantity"].sum()

    if quantity == 2:

        warnings.append(
            "Possible I²C address conflict. "
            "If using the same I²C bus, configure "
            "one sensor to 0x76 and the other to 0x77 "
            "if your modules support it."
        )

    elif quantity > 2:

        warnings.append(
            "These sensors have only two I²C addresses. "
            "Consider an I²C multiplexer or separate buses."
        )

    return warnings