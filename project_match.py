"""Supplier evidence for outstanding parts. No live stock claims."""
import re
from relevance import rank_shops

# Keys match the curated directory. Never attach a Paris listing to a same-name
# OpenStreetMap business in another city.
CATALOGUES = {
    "Letmeknow": {
        "SG90": "https://letmeknow.fr/fr/moteurs-et-servo-moteurs/30-micro-servo-moteur-sg90-nano-4894479459935.html",
        "PCA9685": "https://letmeknow.fr/fr/autres/4076-module-pilote-pwm-pca9685-16-voies-pour-servos-12-bits-i2c--642613990073.html",
    },
}
PASSIVES = {"Resistor Kit", "Capacitor Kit", "Potentiometer"}
HINTS = {
    "Servo motor": r"servos?|robotics?|robotique|servomoteurs?",
    "Motor controller": r"robotics?|robotique|motor controllers?",
    "DC motor": r"robotics?|robotique|motors?|moteurs?",
    "Stepper motor": r"robotics?|robotique|stepper motors?",
    "Sensor": r"sensors?|capteurs?",
    "Lighting": r"leds?|lighting|éclairage",
    "Microcontroller": r"microcontrollers?|microcontrôleurs?",
    "Display": r"displays?|oled|lcd|écrans?",
    "Prototyping": r"prototyping|maker supplies|breadboards?",
    "Passive component": r"resistors?|capacitors?|résistances?|condensateurs?",
}


def outstanding(project, inventory):
    if project is None:
        return {}
    rows, _ = project
    return {row.name: row.category for row in rows.itertuples()
            if row.quantity > inventory.get(row.id, getattr(row, "owned", 0))}


def evidence(shop, needs):
    local = not shop.get("source") and not shop.get("kind")
    catalogue = CATALOGUES.get(shop["name"], {}) if local else {}
    products = {p: catalogue[p] for p in needs if p in catalogue}
    groups = sorted(PASSIVES.intersection(needs)) if local and shop["name"] == "RAM Électronique" else []
    name = re.sub(r"[^\w]+", " ", shop["name"].casefold())
    hints = []
    for part, category in needs.items():
        if part in products or part in groups:
            continue
        model = re.sub(r"[^\w]+", " ", part.casefold())
        pattern = HINTS.get(category, r"(?!)")
        if model.startswith(("arduino ", "esp32 ", "raspberry pi ")):
            pattern += "|" + ("raspberry pi" if model.startswith("raspberry") else model.split()[0])
        if re.search(r"\b(?:" + re.escape(model) + "|" + pattern + r")\b", name):
            hints.append(part)
    return products, groups, hints


def for_project(matches, order, hide_general, needs):
    if not needs or order != "My shopping list":
        return rank_shops(matches, order, hide_general)
    result = []
    for shop in rank_shops(matches):
        products, groups, hints = evidence(shop, needs)
        if hints and shop["score"] == 1:
            shop.update(score=2, reason="Project clue in shop name")
        if hide_general and shop["score"] < 2:
            continue
        shop.update(products=products, groups=groups, hints=hints)
        result.append(shop)
    # Product pages lead, then catalogue categories, then name clues.
    return sorted(result, key=lambda s: (-len(s["products"]), -len(s["groups"]),
                                         -len(s["hints"]), -s["score"], s["km"]))
