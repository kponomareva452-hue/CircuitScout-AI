"""Fresh diagnostic prompts, 22 December. Compare catalogue IDs only.
Targets reflect the project's example designs and my specified edits.
Run beside evaluate.py. Keep these out of the retrieval dataset.
"""
from evaluate import score, components, projects, ai_recommend_components, recommend_components
from hybrid import hybrid_recommend

groups = {
    "Designs": [
        ("A little piano with keys that play sound when pressed", {2,18,14,16}),
        ("I'd like a joystick to steer my robot wirelessly by remote control", {1,42,16}),
        ("Show tilt angles on a digital spirit level", {1,7,11,16}),
        ("A platform that rotates to a precise angle", {2,28,32,16}),
    ],
    "Parts": [
        ("I need an ESP32-CAM and a breadboard", {24,15}),
        ("Two MG90S units plus an Arduino Nano", {25,21}),
        ("Could I have an HC SR04 and some jumper wires?", {12,16}),
        ("Please add an SSD1306 OLED and a BMP280", {11,36}),
    ],
    "Mixed": [
        ("Build a robot that avoids obstacles and add a passive buzzer", {2,27,30,12,16,14}),
        ("Build an electronic calculator with a keypad and LCD plus a red LED", {2,43,44,16,17}),
        ("Design a wireless joystick remote controller using an Arduino Nano instead of an ESP32 DevKit", {21,42,16}),
        ("Make a digital thermometer with an LCD1602 I2C instead of the SSD1306 OLED", {2,38,44,16}),
    ],
    "Exclusions": [
        ("A BME280 without a DHT22", {37}),
        ("I need an SG90 but no MG996R", {4}),
        ("Only the ESP32-C3 Mini, not the ESP32-CAM", {3}),
        ("Skip the red LED and give me a push button", {18}),
    ],
}

engines = {
    "Rules": lambda text: recommend_components(text, components),
    "TF-IDF": ai_recommend_components,
    "Hybrid": hybrid_recommend,
}

if __name__ == "__main__":
    cases = sum(groups.values(), [])
    for text, expected in cases:
        assert text.lower() not in set(projects.description.str.lower())
        assert expected <= set(components.id)
    print("Hybrid mismatches")
    score(hybrid_recommend, cases, True)
    print("Group       Engine   Precision   Recall       F1   Exact")
    for group, tests in {**groups, "Overall": cases}.items():
        for name, engine in engines.items():
            print(f"{group:11} {name:8} {score(engine, tests, False)}")
