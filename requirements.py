"""Conservative functional extraction; independent of project similarity."""
import re
# Each entry maps a function to evidence and catalogue alternatives (preferred first).
FUNCTIONS = {
 'mass': (r'\b(?:mass|weigh(?:ing|t)?|load cell)\b', ('HX711',)),
 'acceleration': (r'\b(?:acceleration|accelerometer|step counter|pedometer)\b', ('ADXL345','LSM6DS3','MPU6050')),
 'current': (r'\b(?:measure|monitor|read|log|record)\b.{0,45}\b(?:current|power consumption)\b', ('INA219','INA226')),
 'magnetic angle': (r'\bmagnetic\b.{0,30}\b(?:dial|angle|shaft)\b|\bangle\b.{0,30}\bmagnetic\b', ('AS5600',)),
 'analog acquisition': (r'\b(?:analog|analogue)\b.{0,35}\b(?:signals|inputs|channels)\b|\bhigh resolution adc\b', ('ADS1115',)),
 'analog output': (r'\b(?:analog|analogue)\b.{0,25}\b(?:output|voltage)\b|\bdac\b', ('MCP4725',)),
 'gpio expansion': (r'\b(?:gpio expander|extra (?:digital )?(?:inputs|pins)|expand.{0,20}(?:gpio|inputs))\b', ('MCP23017','PCF8574')),
 'position': (r'\b(?:gps|satellite coordinates)\b', ('NEO-6M',)),
 'heading': (r'\b(?:compass|magnetic heading)\b', ('BNO055',)),
 'tilt': (r'\b(?:tilt|spirit level)\b', ('MPU6050','ADXL345','LSM6DS3')),
 'distance': (r'\b(?:distance|ultrasonic|range finding)\b', ('HC-SR04','VL53L0X','VL53L1X')),
 'light measurement': (r'\b(?:lux|illuminance|brightness|light intensity)\b', ('BH1750','TSL2591','Photoresistor')),
 'humidity': (r'\bhumidity\b', ('SHT31','DHT22','BME280','BME680')),
 'temperature': (r'\btemperature\b', ('DS18B20','DHT22','SHT31','BME280','BME680')),
 'air quality': (r'\b(?:air quality|gas resistance)\b', ('BME680',)),
 'storage': (r'\b(?:log(?:ging)?|record|save)\b.{0,45}\b(?:card|readings|data|storage)\b|\b(?:memory card|sd card|removable storage|record acceleration)\b', ('MicroSD Module',)),
 'timekeeping': (r'\b(?:timestamp(?:ed|s)?|real[- ]time clock|rtc|offline clock)\b', ('DS3231',)),
 'sound': (r'\b(?:audible|beep(?:s|ing)?|buzzer|sound feedback|audio feedback)\b', ('Passive Buzzer',)),
 'rotary input': (r'\b(?:rotary (?:calibration|control|knob|encoder|input)|rotating knob)\b', ('Rotary Encoder',)),
 'display': (r'\b(?:display|readout|screen|show|indicator)\b', ('SSD1306 OLED','SH1106 OLED','ILI9341','ST7789 TFT','LCD1602 I2C','TM1637','MAX7219')),
}
BOARDS = {'Arduino Uno','Arduino Nano','Arduino Nano Every','Arduino Leonardo','Arduino Mega 2560','ESP32 DevKit','ESP32-C3 Mini','ESP32-S3 DevKitC-1','ESP32-CAM','ESP8266','Raspberry Pi Pico','Raspberry Pi Pico W','Raspberry Pi Pico 2'}

def extract_requirements(text):
    return {key: m.group() for key,(pattern,_) in FUNCTIONS.items() if (m:=re.search(pattern,text,re.I))}

def select_requirements(text, named, suggested, excluded, catalogue):
    """Return a reason map, or None to retain the existing hybrid result.
    Only replace retrieval for clearly identified measurement functions and no named parts.
    """
    req=extract_requirements(text)
    named=set(named); suggested=set(suggested); excluded=set(excluded); catalogue=set(catalogue)
    primary=set(req)-{'storage','timekeeping','sound','rotary input','display'}
    if named or not primary:
        return None
    # Preserve specialised multi-function templates when the ontology cannot cover them.
    if re.search(r'\b(?:robot|glove|greenhouse|weather station|pet|gesture|rfid|colour|color|joystick|motor|lamp|lighting|pressure)\b',text,re.I):
        return None
    selected={}
    for key in req:
        choices=[p for p in FUNCTIONS[key][1] if p in catalogue and p not in excluded]
        if set(choices)&selected.keys(): continue
        if not choices: return None
        # Keep a suitable retrieved part, but never unrelated retrieved parts.
        choice=next((p for p in choices if p in suggested),choices[0])
        selected[choice]='Functional requirement: '+req[key]
    board_options=['Arduino Uno','Raspberry Pi Pico','ESP32 DevKit']
    if 'position' in req or 'heading' in req or 'humidity' in req or 'tilt' in req: board_options=['ESP32 DevKit','Raspberry Pi Pico','Arduino Uno']
    if 'acceleration' in req and re.search(r'\b(?:step counter|pedometer)\b',text,re.I): board_options=['ESP32-C3 Mini']+board_options
    if re.search(r'\b(?:wifi|wi-fi|wireless|bluetooth)\b',text,re.I): board_options=['ESP32 DevKit','ESP32-C3 Mini','Raspberry Pi Pico W']
    available=[p for p in board_options if p in catalogue and p not in excluded]
    if not available: return None
    selected[available[0]]='Controller for detected functions'
    if 'Jumper Wires' in catalogue and 'Jumper Wires' not in excluded: selected['Jumper Wires']='Prototype connections'
    return selected
