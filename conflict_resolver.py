"""Conservative preference for explicitly requested component alternatives."""
GROUPS = (
    frozenset(('ESP32 DevKit','ESP32-C3 Mini','ESP32-S3 DevKitC-1','ESP8266','ESP32-CAM','Arduino Uno','Arduino Nano','Arduino Mega 2560','Arduino Leonardo','Arduino Nano Every','Raspberry Pi Pico','Raspberry Pi Pico W','Raspberry Pi Pico 2')),
    frozenset(('SSD1306 OLED','SH1106 OLED','LCD1602 I2C','ST7789 TFT','ILI9341','TM1637','MAX7219')),
    frozenset(('BMP280','BME280','BME680')),
    frozenset(('DS18B20','DHT22')),
)

def resolve_conflicts(text, named, suggested):
    """Return inferred alternatives to suppress; never suppress named parts.

    Multiple-device requests and additional humidity requirements are exempt.
    """
    import re
    named, suggested = set(named), set(suggested)
    if re.search(r'\b(two|multiple|second|another|separate|both|dual|backup|redundant|transmitter|receiver|remote|compare)\b', text, re.I):
        return set()
    removed = set()
    for i, group in enumerate(GROUPS):
        if i >= 2 and re.search(r'\b(humidity|air quality|gas)\b', text, re.I):
            continue
        if named & group:
            removed.update((suggested & group) - named)
    return removed
