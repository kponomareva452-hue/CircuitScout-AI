import re

WORDS = "zero one two three four five six seven eight nine ten".split()
COUNT = r"(?<![\w.-])(\d{1,3}|" + "|".join(WORDS) + r")(?:\s*[x×]\s*|\s+)"

ALIASES = {
    "SG90": r"sg90s?|servo(?: motor)?s?(?! drivers?| controllers?)",
    "ESP32 DevKit": r"esp32s?(?!-)(?: boards?)?",
    "Flex Sensor": r"flex sensors?",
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
    if name in ALIASES:
        label += "|" + ALIASES[name]
    match = re.search(COUNT + rf"(?:{label})\b", text)

    if match:
        return read_count(match)

    # These are editable assumptions for our example designs.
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