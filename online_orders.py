"""Plan purchases from retailer quotes. All arithmetic uses integer euro cents."""
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from urllib.parse import quote_plus

import pandas as pd
import streamlit as st
from basket_optimizer import planner
from product_prices import PRODUCTS, lookup, show_matches

STORES = ["Amazon.fr", "GoTronic", "Letmeknow"]
RATE_SOURCE = "https://www.gotronic.fr/art-fusible-rapide-1-6-a-5499.htm"
RATE = "Mainland France · Colissimo without signature (estimate)"


def cents(value):
    if value is None:
        return None
    return int((Decimal(str(value))*100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def money(value):
    return "Pending" if value is None else f"€{value/100:,.2f}"


def quote(required, size, price):
    packs = (required + size - 1) // size
    return packs, None if price is None else packs * cents(price)


def order_total(lines, delivery, estimate=False):
    subtotal = None if None in lines else sum(lines)
    fee = cents(delivery)
    if estimate:
        fee = None if subtotal is None else (0 if subtotal >= 18000 else 590)
    total = None if subtotal is None or fee is None else subtotal + fee
    return subtotal, fee, total


def links(name):
    term = quote_plus(name)
    return {
        "Amazon.fr": "https://www.amazon.fr/s?k=" + term,
        "GoTronic": "https://www.google.com/search?q=site%3Agotronic.fr+" + term,
        "Letmeknow": "https://www.google.com/search?q=site%3Aletmeknow.fr+" + term,
    } | {store:url for part,store,sku,note,url in PRODUCTS if part == name}


def field(widget, label, key, initial, **kwargs):
    # Keep quotes when Streamlit discards widgets after switching pages.
    saved = st.session_state.setdefault("order_quotes", {})
    k = "order_" + str(key)
    if k not in st.session_state:
        st.session_state[k] = saved.get(key, initial)
    value = widget(label, key=k, **kwargs)
    saved[key] = value
    return value


def show_orders():
    st.title("Online shopping")
    st.caption("France · EUR • Plan only. Check stock, tax and delivery at checkout. No orders are placed.")
    if "online_project" not in st.session_state:
        st.info("In Project Builder, analyse a project and select Plan online orders below the shopping list.")
        return
    parts, city, budget, currency = st.session_state["online_project"]
    rows = []
    for row in parts.itertuples():
        need = int(row.quantity) - int(st.session_state.stock.get(row.id, row.owned))
        if need > 0:
            rows.append((int(row.id), row.name, need))
    if not rows:
        st.success("Your inventory covers this project.")
        return
    st.text(f"{city} · {len(rows)} component types · {sum(r[2] for r in rows)} units needed")
    supported = {p[0] for p in PRODUCTS}
    count_supported = sum(name in supported for _,name,_ in rows)
    st.caption(f"Price lookup available for {count_supported} of {len(rows)} component types. "
               "Checks selected French product pages. Amazon.fr and GoTronic use manual quotes.")
    actions = st.container(horizontal=True)
    if actions.button("Check retailer prices", type="primary", disabled=not count_supported):
        with st.spinner("Checking product codes, prices and stock…"):
            st.session_state["product_results"] = lookup(rows)
    st.caption("Review each match before choosing Use price. Lookups are cached for 15 minutes. "
               "Saved quotes stay unchanged until you replace or clear them. Delivery is separate.")
    if actions.button("Clear online quotes"):
        for key in list(st.session_state):
            if key.startswith("order_"):
                del st.session_state[key]
        st.rerun()
    summary = st.container()
    comparison = st.container()
    selected, current = {}, {}
    orders = defaultdict(list)
    st.subheader("Choose your offers")
    st.caption("Open a component to review prices. Use the same order number for parts shipped together by one shop. "
               "For separate Amazon sellers or deliveries, use different numbers.")
    for ident, name, need in rows:
        urls = links(name)
        with st.expander(f"{name} · {need} needed", expanded=ident == rows[0][0]):
            show_matches(ident, name, need)
            col = st.container(horizontal=True)
            for store, url in list(urls.items())[:3]:
                col.link_button(store + " ↗", url)
            a,b,c,d = st.columns([2,1,1,1.4])
            store = field(a.selectbox, "Shop", ("shop",ident), STORES[0], options=list(urls))
            order = field(b.number_input, "Order #", ("order",ident,store), 1, min_value=1, step=1)
            key = (ident,store,order)
            size = field(c.number_input, "Units / pack", ("size",key), 1, min_value=1, step=1)
            price = field(d.number_input, "€ / pack", ("price",key,size), None,
                          min_value=0.0, step=0.01, placeholder="Enter price")
            selected[ident] = (store,order,size,price)
            count, cost = quote(need,size,price)
            st.write(f"{count} pack(s) · {count*size} units · {count*size-need} spare · {money(cost)}")
            orders[(store,order)].append({"Shop":store,"Order":order,"Component":name,
                "Needed":need,"Pack size":size,"Packs":count,"Pack EUR":price,
                "cost":cost,"Search or product":urls[store]})

    st.subheader("Delivery by order")
    st.caption("Enter the full shipping quote once per order. Use 0 for confirmed free delivery. "
               "Blank means unknown. Confirm shipping at checkout.")
    export, totals = [], []
    for (store, number), items in orders.items():
        key = (store,number,tuple((r["Component"],r["Packs"],r["Pack size"],r["cost"]) for r in items))
        with st.container(border=True):
            st.markdown(f"**{store} · Order {number}**")
            st.caption(" · ".join(i["Component"] for i in items))
            estimate = False
            if store == "GoTronic":
                estimate = field(st.checkbox, RATE, ("estimate",store,number), False)
                st.caption(f"[Delivery terms]({RATE_SOURCE}) · €5.90 below €180, free from €180. "
                           "Only use for eligible mainland France orders. Confirm at checkout.")
            if store == "Letmeknow":
                st.caption("[Delivery terms](https://letmeknow.fr/fr/content/1-livraison) · Check your basket for the fee.")
            shipping = None if estimate else field(st.number_input, "Delivery €", ("ship",key), None,
                                                   min_value=0.0, step=0.01, placeholder="Enter checkout quote")
            sub, fee, total = order_total([r["cost"] for r in items], shipping, estimate)
            current[key] = fee
            totals.append((sub,fee,total))
            st.write(f"Parts {money(sub)} · Delivery {money(fee)} · Order total **{money(total)}**")
            for item in items:
                line = item.pop("cost")
                export.append({**item,"Line EUR":None if line is None else line/100})
            export.append({"Shop":store,"Order":number,
                           "Component":"Delivery estimate" if estimate else "Delivery",
                           "Line EUR":None if fee is None else fee/100})
    with summary:
        def combine(index):
            values = [t[index] for t in totals]
            return None if None in values else sum(values)
        total = combine(2)
        for col, label, idx in zip(st.columns(3), ["Parts","Delivery","Delivered total"], range(3)):
            col.metric(label, money(combine(idx)))
        if total is None:
            st.info("Complete the missing pack prices and delivery quotes to see your full cost.")
        elif currency == "EUR":
            diff = cents(budget)-total
            st.write(f"**{money(abs(diff))}** " + ("remaining in your budget" if diff>=0 else "over budget"))
        else:
            st.caption("Choose EUR in Project Builder to compare your budget. No currency conversion is applied.")
        st.download_button("Download order plan (CSV)", pd.DataFrame(export).to_csv(
            index=False, float_format="%.2f",na_rep="").encode("utf-8-sig"),
            "CircuitScout-orders.csv",mime="text/csv")


    with comparison:
        planner(rows,selected,current,field,order_total,money,budget,currency)
