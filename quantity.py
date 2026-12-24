import re

WORDS = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split()
COUNT = r"(?<![\w.-])(\d{1,3}|" + "|".join(WORDS) + r")(?:\s*[x×]\s*|\s+)"

ALIASES = {
    "Raspberry Pi Pico": r"picos?(?!\s+(?:w|2)\b)",
    "Raspberry Pi Pico W": r"pico ws?",
    "Raspberry Pi Pico 2": r"pico 2s?",
    "ESP32-S3 DevKitC-1": r"esp32[ -]s3s?",
    "Arduino Mega 2560": r"arduino megas?",
    "N20 Gearmotor": r"n20s?",
    "HC-05": r"hc05s?",
    "NEO-6M": r"neo6ms?",
    "BSS138 Level Shifter": r"bss138s?",
    "RC522": r"mfrc522s?",
    "SG90": r"sg90s?|servo(?: motor)?s?(?! drivers?| controllers?)",
    "ESP32 DevKit": r"esp32s?(?!-|\s+(?:s3|c3|cam)\b)(?: boards?)?",
    "Flex Sensor": r"flex sensors?",
    "Push Button": r"(?:action |push )?buttons?",
    "Red LED": r"(?:red )?leds?",
    "DC Gear Motor": r"dc (?:gear )?motors?",
}


def read_count(match):
    value = match.group(1)
    return int(value) if value.isdigit() else WORDS.index(value)


def get_quantity(text, name):
    """Return a suggested count for one already recommended component."""
    text = text.lower()
    label = re.escape(name.lower()) + "s?"
    # A longer board name must not donate its count to the base model.
    if name == "Raspberry Pi Pico":
        label += r"(?!\s+(?:w|2)\b)"
    if name == "Arduino Nano":
        label += r"(?!\s+every\b)"
    if name in ALIASES:
        label += "|" + ALIASES[name]
    match = re.search(COUNT + rf"(?:{label})\b", text)

    if match:
        return read_count(match)

    # These are editable assumptions for our example designs.
    if name == "N20 Gearmotor" and "rover" in text:
        motors = re.search(COUNT + r"(?:geared |gear )?motors?\b", text)
        return read_count(motors) if motors else 2
    if name in ("Red LED", "Push Button") and re.search(r"\bhalf[ -]adder\b", text):
        return 2
    if name == "Red LED" and "chaser" in text:
        return 8
    if name == "Push Button" and "gamepad" in text:
        return 2

    if name == "DC Gear Motor" and re.search(r"\b(?:two|2)[ -]wheel(?:ed)?\b", text):
        return 2

    if "robotic hand" in text:
        if name == "ESP32 DevKit" and "wireless glove" in text:
            return 2
        if name in ("SG90", "Flex Sensor"):
            fingers = re.search(COUNT + r"(?:moving )?fingers?\b", text)
            if fingers:
                return read_count(fingers)
            return 5

    return 1


def add_quantities(project, recommendations):
    table = recommendations.copy()
    table["quantity"] = table["name"].apply(
        lambda name: get_quantity(project, name)
    )
    return table


def calculate_costs(table):
    table = table.copy()
    table["quantity"] = table["quantity"].astype(int)
    pence = (table["price_gbp"] * 100).round().astype(int)
    table["subtotal"] = pence * table["quantity"] / 100
    return table
