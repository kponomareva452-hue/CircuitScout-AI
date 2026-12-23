from pathlib import Path
from streamlit.testing.v1 import AppTest
from online_orders import quote, order_total
assert quote(5,2,3.50)==(3,1050)
assert order_total([1050,250],4)==(1300,400,1700)
assert order_total([17999],None,True)[1]==590
assert order_total([18000],None,True)[1]==0
assert order_total([1050],None)[2] is None
assert order_total([None],0)[2] is None
assert order_total([1050],0)[2]==1050
a=AppTest.from_file(str(Path(__file__).with_name("app.py")),default_timeout=45).run()
a.radio[0].set_value("⚡ Project Builder").run()
a.text_area[0].set_value("Only five SG90 servos and one PCA9685")
a.text_input[0].set_value("Paris")
a.selectbox[0].set_value("EUR")
a.button[0].click().run()
next(b for b in a.button if b.label=="Plan online orders").click().run()
assert not a.exception,a.exception
def inputs(label):
    return [w for w in a.number_input if w.label==label]
assert a.metric[2].value=="Pending"
inputs("Units / pack")[0].set_value(2).run()
inputs("€ / pack")[0].set_value(3.50).run()
inputs("€ / pack")[1].set_value(2.50).run()
inputs("Delivery €")[0].set_value(4.).run()
assert a.metric[2].value=="€17.00",a.metric
a.radio[0].set_value("🏠 Dashboard").run()
a.radio[0].set_value("🛒 Online shopping").run()
assert a.metric[2].value=="€17.00"
inputs("Order #")[1].set_value(2).run()
assert len(inputs("Delivery €"))==2 and a.metric[2].value=="Pending"
a.selectbox[0].set_value("GoTronic").run()
a.checkbox[0].check().run()
assert not a.exception
print("Pack sizes, shipping, missing costs, session, split orders and checkout estimates passed.")
inputs("€ / pack")[0].set_value(3.0).run()
assert not a.exception
assert any("€5.90" in m.value for m in a.markdown)
a.session_state["stock"]={4:5,6:1}
a.run()
assert a.success and "inventory covers" in a.success[0].value
print("GoTronic order estimate and inventory passed.")
