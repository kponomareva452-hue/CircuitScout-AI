from quantity import get_quantity, add_quantities, calculate_costs
from matcher import ai_recommend_components

text = "Robotic hand controlled by a wireless glove"
parts = ai_recommend_components(text)
for prompt, expected in [(text, 89.50), (text + " with 3 servos", 83.50),
                         (text + " with three fingers", 63.50)]:
    result = calculate_costs(add_quantities(prompt, parts))
    total = result["subtotal"].sum()
    assert total == expected, (prompt, total)
    print(prompt, f"£{total:.2f}")

for prompt, name, expected in [
    ("five servo motors", "SG90", 5),
    ("3 LEDs", "Red LED", 3),
    ("two ESP32 boards", "ESP32 DevKit", 2),
    ("ESP32 and SG90", "SG90", 1),
    ("3x SG90", "SG90", 3),
    ("two-wheel robot", "DC Gear Motor", 2),
    ("two servo controllers", "SG90", 1),
    ("one ESP32 and 4 flex sensors", "Flex Sensor", 4),
    ("two ESP32-C3 Mini boards", "ESP32 DevKit", 1),
    ("4 DHT22 sensors", "DHT22", 4),
]:
    assert get_quantity(prompt, name) == expected, prompt
print("13 checks passed")
