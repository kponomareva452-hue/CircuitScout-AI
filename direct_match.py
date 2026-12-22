import re
from matcher import components

names = {
    name.lower(): name
    for name in components["name"]
}

names.update({
    "esp32": "ESP32 DevKit",
    "esp32-c3": "ESP32-C3 Mini",
    "esp32 c3 mini": "ESP32-C3 Mini",
    "esp32 cam": "ESP32-CAM",
    "hc sr04": "HC-SR04",
    "sh1106": "SH1106 OLED",
    "ssd1306": "SSD1306 OLED",
})

labels = sorted(names, key=len, reverse=True)

choices = "|".join(
    re.escape(label) for label in labels
)

pattern = re.compile(
    r"\b(" + choices + r")s?(?![\w-])"
)

def direct_match(text):

    text = " ".join(text.lower().split())

    found = {
        names[label]
        for label in pattern.findall(text)
    }

    return components[
        components["name"].isin(found)
    ].copy()

if __name__ == "__main__":

    from quantity import add_quantities

    text = input("Which components do you need? ")

    parts = direct_match(text)

    if parts.empty:

        print("No catalogue names recognised.")

    else:

        result = add_quantities(text, parts)

        print(
            result[["name", "quantity"]].to_string(
                index=False
            )
        )