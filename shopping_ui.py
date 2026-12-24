"""Presentation helpers for the shopping planner. Values are in cents."""
from html import escape
import streamlit as st
from scout_ui import artwork, go

BOX = """<svg viewBox="0 0 236 132" width="236" height="132">
<g stroke="#ff9952" stroke-width="2" fill="none">
<path d="M5 64h55l23-21h41M26 85h48l12-12h34M50 106h37l15-14h28"/>
<circle cx="5" cy="64" r="4"/><circle cx="26" cy="85" r="4"/><circle cx="50" cy="106" r="4"/>
<path d="M96 35l60-28 60 28-60 30Z" fill="#ff9e59"/>
<path d="M96 35l60 30v60L96 95Z" fill="#db5411"/>
<path d="M156 65l60-30v60l-60 30Z" fill="#a83c0a"/>
<path d="M119 24l16-7 60 29v23l-16 8V54Z" fill="#ffe1af" stroke="none"/>
<path d="M105 76l24 12v10l-24-12Z" fill="#182338" stroke="none"/>
</g></svg>"""


def header(rows=None, city="", region="Choose a project"):
    text = "Compare parts and delivery before you buy."
    if rows:
        text = f"{escape(str(city))} &nbsp; / &nbsp; {len(rows)} component types &nbsp; / &nbsp; {sum(r[2] for r in rows)} units needed"
    st.html(f"""<style>
    .order-head{{overflow:hidden;background:linear-gradient(112deg,#142139 52%,#342321);border:1px solid #344158;
        padding:24px 28px;border-radius:17px;position:relative}}
    .order-head .box{{position:absolute;right:4%;top:50%;transform:translateY(-50%)}}
    .order-head .copy{{width:69%;overflow-wrap:anywhere;color:#c5d2e5}}
    .order-head .title{{font-size:clamp(30px,3vw,44px);line-height:1.15;font-weight:750;color:#f6f8ff;letter-spacing:-.04em;margin:8px 0}}
    .quote-track{{display:flex;flex-wrap:wrap;gap:8px 24px;color:#bfcee5;font-size:15px;align-items:center}}
    .quote-track strong{{color:#ff9956}}
    .quote-track .status{{margin-left:auto;color:#f1f5f9;font-weight:600}}
    .order-winner{{padding:18px 22px;background:#162337;border-radius:12px;border-left:4px solid #ff812f}}
    .order-winner b{{font-size:28px;display:block;margin:4px 0}}
    .st-key-purchase [role=tab] p{{font-weight:650;font-size:16px}}
    .st-key-purchase [data-testid=stExpander]{{background:#101a2d;border-radius:12px}}
    .st-key-purchase [data-testid=stMetric]{{padding:12px 17px}}
    @media(max-width:950px){{.order-head .box{{display:none}}.order-head .copy{{width:100%}}
        .quote-track .status{{margin-left:0}}.st-key-purchase [role=tab] p{{font-size:14px}}}}
    </style>
    <div class="order-head"><div class="copy"><div class="cs-tag">CircuitScout AI &nbsp; / &nbsp; {escape(region)}</div>
    <div class="title" role="heading" aria-level="1">Online shopping</div>{text}</div>
    <div class="box" aria-hidden="true">{artwork(BOX)}</div></div>""")


def start_project():
    st.button("Open Project Builder →", type="primary", on_click=go, args=(1,))


def progress(selected, totals, status):
    priced = sum(item[-1] is not None for item in selected.values())
    shipped = sum(fee is not None for _,fee,_ in totals)
    st.html(f"""<div class="quote-track"><span><strong>{priced}/{len(selected)}</strong> parts priced</span>
    <span><strong>{shipped}/{len(totals)}</strong> delivery fees known</span>
    <span class="status">{escape(status)}</span></div>""")


def highlight(total, shipping, orders, money, mode):
    count = len(orders)
    st.html(f"""<div class="order-winner"><div class="cs-tag">Suggested basket · {escape(mode or "Lowest delivered cost")}</div>
    <b>{money(total)} delivered</b>{money(total-shipping)} in parts &nbsp; + &nbsp; {money(shipping)} delivery
    &nbsp; · &nbsp; {count} {'order' if count == 1 else 'orders'}</div>""")
