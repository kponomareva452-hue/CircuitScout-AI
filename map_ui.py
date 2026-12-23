"""Supplier Map presentation. Keep live shop names outside the HTML helpers."""
from html import escape
import streamlit as st
from scout_ui import artwork

PIN = """<svg width="222" height="132" viewBox="0 0 222 132" fill="none" stroke-linejoin="round">
<g stroke="#ffac69" stroke-width="1.7">
<path fill="#de5511" d="M22 60l55 16-11 47L7 104Z"/>
<path fill="#9c3915" d="M77 76l71-19 8 47-90 19Z"/>
<path fill="#e97428" d="M148 57l48 16 17 46-57-15Z"/>
<path d="M13 85l56 13 83-21 52 16M52 69l-12 44M169 65l13 46"/>
</g><ellipse cx="112" cy="93" rx="22" ry="6" fill="#331b27"/>
<path d="M112 92C103 81 77 53 77 38a35 35 0 1 1 70 0c0 18-27 44-35 54Z" stroke="#ffc18a" stroke-width="2" fill="#ff7825"/>
<circle cx="112" cy="38" r="20" fill="#122036"/><path d="M117 22l-17 19h11l-5 14 18-20h-11Z" fill="#ff923b"/>
</svg>"""


def header():
    st.html(f"""<style>
    .sc-map-banner{{display:flex;align-items:center;justify-content:space-between;padding:15px 28px;background:linear-gradient(110deg,#142139 53%,#362526);border:1px solid #33425a;border-radius:17px}}
    .sc-map-name{{font-weight:770;font-size:clamp(32px,3vw,44px);line-height:1.15;letter-spacing:-.04em;margin:8px 0}}
    .sc-map-note{{color:#becde4;font-size:16px;line-height:1.5}}
    .sc-origin{{font-size:15px;color:#bfcee5;overflow-wrap:anywhere}}
    .sc-origin b{{color:#f3f6ff}}
    .sc-dot{{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px;background:#58abff}}
    .sc-map-stat{{display:flex;gap:14px 26px;flex-wrap:wrap;font-size:15px;color:#bbcadf}}
    .sc-map-stat b{{color:#ff994f}}
    [class*="st-key-retailer_"]{{padding:17px;background:#111c30;border:1px solid #2a3950;border-radius:15px}}
    [class*="st-key-retailer_"] [data-testid=stText]{{font-family:inherit;font-size:15px;overflow-wrap:anywhere}}
    .st-key-area_controls{{background:#111c30;border:1px solid #2a3950;border-radius:15px;padding:17px}}
    .st-key-area_controls [data-testid=stCaptionContainer] p{{font-size:13px}}
    @media(max-width:930px){{.sc-pin{{display:none}}.sc-map-banner{{padding:20px}}}}
    </style>
    <div class="sc-map-banner"><div><div class="cs-tag">CircuitScout AI &nbsp; / &nbsp; Local shops</div>
    <div class="sc-map-name" role="heading" aria-level="1">Supplier Map</div>
    <div class="sc-map-note">Find nearby electronics shops and check which ones might carry your parts.</div>
    </div><div class="sc-pin" aria-hidden="true">{artwork(PIN)}</div></div>""")


def origin_line(label, point):
    st.html(f'<div class="sc-origin"><span class="sc-dot"></span>Starting point &nbsp; <b>{escape(label)}</b> &nbsp; {point[0]:.5f}, {point[1]:.5f}</div>')


def stats(shops):
    likely = sum(s["score"] >= 2 for s in shops)
    local = sum("source" not in s for s in shops)
    distance = min((shop["km"] for shop in shops), default=None)
    nearest = f"{distance:.2f} km" if distance is not None else "—"
    st.html(f"""<div class="sc-map-stat"><span><b>{likely}</b> likely suppliers</span>
    <span><b>{nearest}</b> nearest match</span><span><b>{local}</b> saved shops</span>
    <span><b>{len(shops)-local}</b> OpenStreetMap listings</span></div>""")


def compass(shops, origin):
    """Show approximate bearings with the same direct distances as the shop list."""
    from math import radians, sin, cos, atan2, degrees
    lat, lon = map(radians,origin)
    labels = ["N","NE","E","SE","S","SW","W","NW"]
    nearest = sorted(enumerate(shops,1), key=lambda item:item[1]["km"])[:8]
    scale = max(nearest[-1][1]["km"],0.01)
    lines = []
    for number, shop in nearest:
        end = radians(float(shop["lat"]))
        delta = radians(float(shop["lon"]))-lon
        angle = degrees(atan2(sin(delta)*cos(end),
                            cos(lat)*sin(end)-sin(lat)*cos(end)*cos(delta)))
        distance = shop["km"]
        direction = labels[int(((angle+22.5)%360)//45)] if distance>=0.005 else "Here"
        colour = "#cb7cff" if "source" in shop else "#ff914b"
        lines.append(f'''<div style="margin:12px 0 16px">
        <div style="display:flex;gap:12px;justify-content:space-between;font-size:15px">
        <span style="overflow-wrap:anywhere">{number}. {escape(shop["name"])}</span>
        <b style="white-space:nowrap">{distance:.2f} km · {direction}</b></div>
        <div style="height:5px;border-radius:4px;background:#283957;margin-top:6px">
        <div style="width:{100*distance/scale:.3f}%;height:100%;border-radius:4px;background:{colour}"></div></div></div>''')
    st.caption("Up to eight nearest matches. Compass directions and distances are straight-line estimates from the blue point. Numbers match the shop list.")
    st.html("".join(lines))
