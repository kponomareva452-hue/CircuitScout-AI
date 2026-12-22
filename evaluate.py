"""Small diagnostic for CircuitScout. Run python evaluate.py from the project folder.

Each test compares sets of catalogue IDs. Targets are illustrative choices,
not complete or verified designs. Quantities, prices and compatibility are
outside this test. Keep these cases out of projects.csv.
"""
from matcher import ai_recommend_components, components, projects
from recommendation import recommend_components
from hybrid import hybrid_recommend

# Six new descriptions of familiar designs, with fixed example parts.
DESIGNS = [
    ("Make my robotic hand copy the fingers of a sensor glove", {1, 4, 6, 9, 16}),
    ("A tiny car should follow a black line on the floor", {2, 27, 30, 34, 16}),
    ("Log the temperature to a memory card every minute", {2, 38, 50, 16}),
    ("Monitor my 3D printer using a wireless camera", {24, 16}),
    ("Make an alarm sound when someone enters the room", {2, 35, 14, 16}),
    ("A pocket calculator with a keypad and LCD", {2, 43, 44, 16}),
]

# Six requests for specific components. Extra parts count as unwanted.
PARTS = [
    ("Only a red LED and a push button", {17, 18}),
    ("Just a DHT22 temperature and humidity sensor", {13}),
    ("One HC-SR04 distance sensor only", {12}),
    ("Two SG90 servos", {4}),
    ("An ESP32 DevKit for WiFi", {1}),
    ("A TTP223 touch module only", {8}),
]

NAMES = components.set_index("id")["name"].to_dict()


def labels(ids):
    return ", ".join(NAMES[i] for i in sorted(ids)) or "none"


def score(engine, cases, verbose):
    hits = extras = missed = exact = 0
    for text, expected in cases:
        actual = set(engine(text)["id"])
        hits += len(actual & expected)
        extras += len(actual - expected)
        missed += len(expected - actual)
        exact += int(actual == expected)
        if verbose and actual != expected:
            print(" ", text)
            print("    Missing:", labels(expected - actual))
            print("    Extra:  ", labels(actual - expected))

    # Micro-averages count all component decisions across the group.
    precision = hits / (hits + extras) if hits + extras else 0
    recall = hits / (hits + missed)
    f1 = 2 * hits / (2 * hits + extras + missed)
    return f"{precision:9.1%} {recall:8.1%} {f1:8.1%}   {exact}/{len(cases)}"


if __name__ == "__main__":
    engines = {
        "Rules": lambda text: recommend_components(
            text, components
        ),
        "TF-IDF": ai_recommend_components,
        "Hybrid": hybrid_recommend,
    }
    groups = {"Designs": DESIGNS, "Parts": PARTS, "Overall": DESIGNS + PARTS}
    known = set(projects["description"].str.lower().str.strip())
    for text, expected in groups["Overall"]:
        if text.lower().strip() in known or not expected.issubset(NAMES):
            raise ValueError(f"Check duplicate prompt or missing catalogue ID: {text}")

    report = []
    for group, cases in groups.items():
        for name, engine in engines.items():
            print(f"\n{group} / {name}")
            result = score(engine, cases, group != "Overall")
            if result:
                report.append(f"{group:9} {name:7} {result}")

    print("\nGroup     Engine  Precision   Recall       F1   Exact")
    print("\n".join(report))
