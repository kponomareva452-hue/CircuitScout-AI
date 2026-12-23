"""Plan purchases from retailer quotes. All arithmetic uses integer euro cents."""
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from urllib.parse import quote_plus

import pandas as pd
import streamlit as st
from basket_optimizer import planner
from shopping_ui import header, start_project, progress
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
    with st.container(key="purchase"):
        render_plan()


def render_plan():
    if "online_project" not in st.session_state:
        header()
        st.info("Analyse a project, then choose Plan online orders below your shopping list.")
        start_project()
        return
    parts, city, budget, currency = st.session_state["online_project"]
    rows = []
    for row in parts.itertuples():
        need = int(row.quantity) - int(st.session_state.stock.get(row.id, row.owned))
        if need > 0:
            rows.append((int(row.id), row.name, need))
    header(rows, city)
    if not rows:
        st.success("Your inventory covers this project.")
        start_project()
        return
    summary = st.container()
    offers, delivery, comparison = st.tabs(["Offers", "Delivery", "Compare baskets"])
    supported = {p[0] for p in PRODUCTS}
    count_supported = sum(name in supported for _,name,_ in rows)
    actions = offers.container(horizontal=True)
    if actions.button("Check retailer prices", type="primary", disabled=not count_supported):
        with offers:
            with st.spinner("Checking product codes, prices and stock…"):
                st.session_state["product_results"] = lookup(rows)
    if actions.button("Clear online quotes"):
        for key in list(st.session_state):
            if key.startswith("order_"):
                del st.session_state[key]
        st.rerun()
    offers.caption(f"Lookup covers {count_supported} of {len(rows)} parts. Review matches before using a price. "
                   "Results may be cached for 15 minutes. Amazon.fr and GoTronic prices are manual.")
    selected, current = {}, {}
    orders = defaultdict(list)
    offers.caption("Use one order number per shipment from a shop. Give separate sellers or deliveries different numbers.")
    for ident, name, need in rows:
        urls = links(name)
        with offers.expander(f"{name} · {need} needed", expanded=ident == rows[0][0]):
            show_matches(ident, name, need)
            st.caption("Search shops manually")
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

    with delivery:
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
        missing = [name for ident,name,need in rows if selected[ident][-1] is None]
        if missing:
            status = "Choose prices in Offers"
        elif total is None:
            status = "Add missing fees in Delivery"
        elif currency == "EUR":
            diff = cents(budget)-total
            status = money(abs(diff)) + (" left in budget" if diff>=0 else " over budget")
        else:
            status = "Budget comparison requires EUR"
        progress(selected, totals, status)
        if missing:
            st.caption("Missing prices · " + ", ".join(missing))
        if any(item["Component"] == "Delivery estimate" for item in export):
            st.caption("Includes a GoTronic delivery estimate. Confirm eligibility and fees at checkout.")
    with delivery:
        st.download_button("Download order plan (CSV)", pd.DataFrame(export).to_csv(
            index=False, float_format="%.2f",na_rep="").encode("utf-8-sig"),
            "CircuitScout-orders.csv",mime="text/csv")


    with comparison:
        planner(rows,selected,current,field,order_total,money,budget,currency)
    st.caption("Planning only. No orders are placed. Confirm stock, tax and delivery at checkout.")
