"""Detect additional functional requirements in project descriptions."""
import re

FEATURES = {
    'removable_storage': (r'\b(memory card|sd card|microsd|removable (?:data )?storage)\b', 'MicroSD Module', ['MicroSD Module']),
    'sound_feedback': (r'\b(buzzer|sound feedback|audio feedback|audible feedback|beep(?:s|ing)?)\b', 'Passive Buzzer', ['Passive Buzzer']),
    'ambient_light': (r'\b(lux|ambient light|light intensity)\b', 'BH1750', ['BH1750', 'TSL2591']),
    'real_time_clock': (r'\b(real[- ]time clock|rtc|offline clock)\b', 'DS3231', ['DS3231']),
    'rotary_input': (r'\b(rotary knob|rotary encoder|rotary input)\b', 'Rotary Encoder', ['Rotary Encoder', 'Potentiometer']),
    'oled_display': (r'\boled\b', 'SSD1306 OLED', ['SSD1306 OLED', 'SH1106 OLED']),
    'humidity': (r'\bhumidity\b', 'DHT22', ['DHT22', 'BME280', 'BME680', 'SHT31']),
}


def detect_features(text):
    """Return independently detected functional requirements."""
    detected = {}
    for feature, (pattern, _, _) in FEATURES.items():
        match = re.search(pattern, text, re.I)
        if match:
            detected[feature] = match.group()
    return detected


def recommend_features(text, existing, excluded=None):
    """Suggest components for requirements not already covered."""
    selected = set(existing)
    excluded = set(excluded or [])
    recommendations = {}
    for feature, evidence in detect_features(text).items():
        _, preferred, alternatives = FEATURES[feature]
        if selected.intersection(alternatives) or preferred in excluded:
            continue
        recommendations[preferred] = f'Functional requirement: {evidence}'
        selected.add(preferred)
    return recommendations
