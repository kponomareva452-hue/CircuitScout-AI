"""Small curated catalogue. Only fetch fixed public product URLs."""
import json
import re
from decimal import Decimal
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor

import requests
import streamlit as st

# Catalogue item, retailer, product identifier, review note, URL
PRODUCTS = [
    ('PCA9685', 'Letmeknow', 'Lmk:4076', '16-channel PWM servo board', 'https://letmeknow.fr/fr/autres/4076-module-pilote-pwm-pca9685-16-voies-pour-servos-12-bits-i2c--642613990073.html'),
    ('PCA9685', 'HackSpark', 'ECRACSPWM', '16-channel PWM servo board R2', 'https://hackspark.fr/fr/outils-de-dev/1822-16-channel-12bit-pwm-servo-drive-i2c-pca9685-r2.html'),
    ('PCA9685', 'ElectroProto', 'PCA9685-16PWM', '16-channel PWM module', 'https://electro-proto.fr/modules-gestion-moteurs-et-puissance/196-module-pca9685-16-voies-pwm-12-bits-controlable-par-i2c-5905323231351.html?PageSpeed=noscript'),
    ('SG90', 'Letmeknow', 'Lmk:30', 'One 180° micro servo', 'https://letmeknow.fr/fr/moteurs-et-servo-moteurs/30-micro-servo-moteur-sg90-nano-4894479459935.html'),
    ('ESP32 DevKit', 'Letmeknow', 'Lmk:1620', 'Check the 30-pin layout. It differs from a 38-pin DevKit.', 'https://letmeknow.fr/fr/accueil/1620-carte-de-developement-esp32-wroom-3760415510668.html'),
    ('Flex Sensor', 'Letmeknow', 'Adafruit:1070', 'Short flex sensor. Check length and resistance.', 'https://letmeknow.fr/fr/mouvements-et-positions/2893-adafruit-capteur-de-flexion-court-0701851959270.html'),
    ('Jumper Wires', 'Letmeknow', 'Lmk:1383', 'One kit of 65 male-to-male wires. Check connector ends.', 'https://letmeknow.fr/fr/cablages/1383-kit-de-jumpers-male-male-6905752962641.html'),
]


def read_offer(html, sku):
    scripts = re.findall(r"""<script[^>]*type=["']application/ld\+json["'][^>]*>(.*?)</script>""",
                         html, re.I | re.S)
    for script in scripts:
        try:
            item = json.loads(script)
        except ValueError:
            continue
        if not isinstance(item, dict) or item.get("@type") != "Product" or item.get("sku") != sku:
            continue
        offer = item.get("offers")
        if not isinstance(offer, dict) or offer.get("priceCurrency") != "EUR":
            continue
        raw = str(offer.get("price", ""))
        if not re.fullmatch(r"[0-9]{1,6}(?:[.][0-9]{1,2})?", raw) or Decimal(raw) <= 0:
            continue
        status = str(offer.get("availability", "")).split("/")[-1]
        stocks = re.findall(r'data-stock="([0-9]+)"', html)
        stock = int(stocks[0]) if len(set(stocks)) == 1 else None
        return float(raw), status, stock
    raise ValueError("No matching SKU and EUR price")


@st.cache_data(ttl=900, max_entries=32, show_spinner=False)
def fetch_one(product):
    if product not in PRODUCTS:
        raise ValueError("Unknown catalogue entry")
    url = product[-1]
    result = requests.get(url, timeout=(5, 10), headers={"User-Agent":
        "CircuitScout-AI/1.0 (https://github.com/kponomareva452-hue/CircuitScout-AI)"})
    result.raise_for_status()
    price, status, stock = read_offer(result.content.decode("utf-8", "replace"), product[2])
    return price, status, stock, datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def lookup(rows):
    required = {name for _, name, _ in rows}
    jobs = [p for p in PRODUCTS if p[0] in required]
    def get(p):
        try:
            return p, fetch_one(p)
        except (requests.RequestException, ValueError):
            return p, None
    with ThreadPoolExecutor(max_workers=3) as pool:
        return dict(pool.map(get, jobs))


def availability(result, need):
    if not result:
        return "Price unavailable", False
    price, status, stock, _ = result
    if status == "OutOfStock" or stock == 0:
        return "Out of stock", False
    if status != "InStock":
        return "Availability unconfirmed", False
    if stock is None:
        return "Listed in stock · check quantity", False
    if stock < need:
        return f"Only {stock} listed · need {need}", False
    return f"{stock} listed", True


def apply_price(ident, store, price):
    saved = st.session_state.setdefault("order_quotes", {})
    order = saved.get(("order", ident, store), 1)
    group = (ident, store, order)
    for key, value in [(("shop", ident),store), (("size",group),1), (("price",group,1),price)]:
        saved[key] = value
        st.session_state["order_" + str(key)] = value


def show_matches(ident, name, need):
    results = st.session_state.get("product_results")
    if results is None:
        return
    matches = [(p,r) for p,r in results.items() if p[0] == name]
    if not matches:
        st.caption("No price lookup for this item. Compare offers manually below.")
    for p,r in sorted(matches, key=lambda x:(not availability(x[1],need)[1], x[1][0] if x[1] else 0)):
        _, store, sku, note, url = p
        status, ok = availability(r, need)
        line, action = st.columns([3,1])
        price = f" · €{r[0]:.2f} each" if r else ""
        line.markdown(f"[{store} ↗]({url}){price} · {status}")
        line.caption(note + (f" · Checked {r[3]}" if r else ""))
        if ok:
            action.button("Use price", key=f"use_{ident}_{store}", on_click=apply_price,
                          args=(ident,store,r[0]), help="Replace this row with this offer. Each pack counts as one catalogue unit.")
