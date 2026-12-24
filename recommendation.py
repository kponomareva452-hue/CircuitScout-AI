import re

def recommend_components(project, components, *, reasons=None):

    project = project.lower()

    rules = {
        "robotic hand": ["SG90", "PCA9685"],
        "robot arm": ["MG996R", "PCA9685"],
        "wireless": ["ESP32 DevKit"],
        "bluetooth": ["ESP32 DevKit"],
        "wifi": ["ESP32 DevKit"],
        "glove": ["Flex Sensor"],
        "temperature": ["DHT22"],
        "humidity": ["DHT22"],
        "weather station": ["DHT22", "ESP32 DevKit"],
        "display": ["SSD1306 OLED"],
        "screen": ["SH1106 OLED"],
        "touch": ["TTP223"],
        "motion": ["MPU6050"],
        "distance": ["HC-SR04"],
        "obstacle": ["HC-SR04"],
        "sound": ["Passive Buzzer"],
        "alarm": ["Passive Buzzer"],
        "led": ["Red LED"],
        "button": ["Push Button"],
        "brightness": ["Photoresistor"]
    }

    recommended = set()

    for keyword, parts in rules.items():

        if re.search(r"\b" + re.escape(keyword) + r"\b", project):

            recommended.update(parts)
            if reasons is not None:
                for name in parts:
                    reasons.setdefault(name, []).append(f'Keyword rule · “{keyword}”')

    result = components[
        components["name"].isin(recommended)
    ]

    return result
