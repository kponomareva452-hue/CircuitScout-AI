"""Offline basket checks. These are sample prices and stock counts."""
from unittest.mock import patch
from pathlib import Path
from streamlit.testing.v1 import AppTest
from product_prices import PRODUCTS
from basket_optimizer import Offer, group, compare, choices

a = Offer(1,"Board",1,"A",1,1,1000)
b = Offer(2,"Servo",5,"A",1,2,300)
c = Offer(2,"Servo",5,"B",1,5,700)
assert b.packs == 3 and b.cost == 900
plans = [(x,group(x)) for x in [(a,b),(a,c)]]
fees = {k: (300 if k[0]=="A" else 400) for _,o in plans for k in o}
assert compare(plans,fees,"Lowest delivered cost")[0][1] == 2200
assert not compare(plans,{},"Lowest delivered cost")
fees[next(k for k in fees if k[0]=="B")] = 0
assert compare(plans,fees,"Lowest delivered cost")[0][1] == 2000
assert compare(plans,fees,"Fewest orders")[0][1] == 2200
assert compare(plans,fees,"Balanced",300)[0][1] == 2200
assert len(group([a,Offer(2,"Servo",5,"A",2,1,400)]))==2
for status,stock in [("InStock",1),("OutOfStock",5),("InStock",None)]:
    _,missing=choices([(4,"SG90",5)],{4:("Letmeknow",1,1,3.5)},
                      {PRODUCTS[3]:(3.50,status,stock,"sample")},{})
    assert missing == ["SG90"]

app=AppTest.from_file(str(Path(__file__).with_name("app.py")),default_timeout=45).run()
def click(label):
    next(b for b in app.button if b.label==label).click().run()
    assert not app.exception, app.exception
app.radio[0].set_value("⚡ Project Builder").run()
app.text_area[0].set_value("Only five SG90 servos and one PCA9685")
app.text_input[0].set_value("Paris")
app.selectbox[0].set_value("EUR")
click("⚡ Analyse my project")
click("Plan online orders")
data = {PRODUCTS[0]:(11.9,"OutOfStock",0,"sample"),PRODUCTS[1]:(7.5,"InStock",4,"sample"),
        PRODUCTS[2]:(6.99,"InStock",5,"sample"),PRODUCTS[3]:(3.50,"InStock",5,"sample")}
with patch("online_orders.lookup",return_value=data):
    click("Check retailer prices")
assert not any(b.label=="Apply suggested basket" for b in app.button)
for w in app.number_input:
    if w.label.endswith("shipping €"):
        w.set_value({"Letmeknow":3., "HackSpark":2., "ElectroProto":6.}[w.label.split()[0]])
app.run()
click("Apply suggested basket")
assert app.metric[2].value == "€30.00",app.metric
assert [x.value for x in app.selectbox]==["Letmeknow","HackSpark"]
assert not app.exception
print("Optimiser passed. Five servos and a controller cost €30.00 delivered in the offline test.")
