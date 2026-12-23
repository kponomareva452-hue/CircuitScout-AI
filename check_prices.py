"""Offline checks. Run with --live to also check public product pages."""
import sys
from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from product_prices import PRODUCTS, read_offer, availability, lookup

html = """<script type="application/ld+json">{"@type":"Product","sku":"Lmk:30","offers":{"priceCurrency":"EUR","price":"3.50","availability":"https://schema.org/InStock"}}</script><span data-stock="5"></span><span data-stock="5"></span>"""
assert read_offer(html,"Lmk:30") == (3.5,"InStock",5)
for bad in (html.replace("EUR","GBP"),html.replace("Lmk:30","chip"),""):
    try:
        read_offer(bad,"Lmk:30")
    except ValueError:
        continue
    raise AssertionError("Mismatched product accepted")
assert not availability((3.5,"InStock",1,"sample"),5)[1]
assert not availability((3.5,"OutOfStock",5,"sample"),1)[1]
assert not availability(None,1)[1]

a=AppTest.from_file(str(Path(__file__).with_name("app.py")),default_timeout=45).run()
a.radio[0].set_value("⚡ Project Builder").run()
a.text_area[0].set_value("Only five SG90 servos and one PCA9685")
a.text_input[0].set_value("Paris")
a.selectbox[0].set_value("EUR")
a.button[0].click().run()
def click(label):
    next(b for b in a.button if b.label==label).click().run()
    assert not a.exception, a.exception
click("Plan online orders")
data = {PRODUCTS[0]:(11.9,"OutOfStock",0,"sample"),PRODUCTS[1]:(7.5,"InStock",4,"sample"),
        PRODUCTS[2]:None,PRODUCTS[3]:(3.50,"InStock",5,"sample")}
with patch("online_orders.lookup",return_value=data):
    click("Check retailer prices")
assert len([b for b in a.button if b.label=="Use price"])==2
for i in [0,1]:
    [b for b in a.button if b.label=="Use price"][i].click().run()
    assert not a.exception,a.exception
assert a.metric[0].value=="€25.00",a.metric
assert a.metric[2].value=="Pending"
assert len([n for n in a.number_input if n.label=="Delivery €"])==2
print("Matching, stock, price transfer, separate delivery fees and missing prices passed.")
if "--live" in sys.argv:
    for p,result in lookup([(0,p[0],1) for p in PRODUCTS]).items():
        print(p[0],p[1],result or "Unavailable")
