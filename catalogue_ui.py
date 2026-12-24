"""Browse catalogue data without fetching retailer information."""
from html import escape
from math import ceil
import streamlit as st
from scout_ui import artwork
from prices import SYMBOLS, unit_cents

PAGE_SIZE = 6
SORTS = ["Catalogue order", "Name A–Z", "Price low to high", "Price high to low"]
FILTERS = ("cat_search", "cat_category", "cat_interface", "cat_sort", "cat_owned")


def icon(category):
    motor = '<circle cx="24" cy="24" r="13"/><path d="M24 7v5m0 24v5M7 24h5m24 0h5M18 29V19l6 7 6-7v10"/>'
    chip = '<rect x="11" y="11" width="26" height="26" rx="4"/><path d="M26 16l-8 10h7l-2 6 8-11h-7z" fill="#ff8c43" stroke="none"/>' + ''.join(f'<path d="M{i} 6v5m0 26v5M6 {i}h5m26 0h5"/>' for i in [17,24,31])
    shapes = {
        "Power": '<rect x="5" y="13" width="35" height="22" rx="4"/><path d="M43 20v8M11 24h8m9-4v8m-4-4h8"/>',
        "Timing": '<circle cx="24" cy="24" r="17"/><path d="M24 13v11l8 5M24 7v3M7 24h3m28 0h3M24 38v3"/>',
        "Communication": '<circle cx="24" cy="18" r="3"/><path d="M24 21v19M16 40h16M17 11q-7 7 0 14m14-14q7 7 0 14M12 6q-12 12 0 24M36 6q12 12 0 24"/>',
        "Logic": '<path d="M13 10h10a14 14 0 0 1 0 28H13ZM4 17h9M4 31h9M41 24h4"/><circle cx="39" cy="24" r="2"/>',
        "Expansion": '<path d="M10 24h12V10h14m-14 14h14M22 24v14h14"/><circle cx="7" cy="24" r="3"/>' + ''.join(f'<circle cx="39" cy="{y}" r="3"/>' for y in (10,24,38)),
        "Converter": '<path d="M5 16h34l-7-7m7 7-7 7M43 32H9l7-7m-7 7 7 7"/>',
        "Servo motor": '<rect x="9" y="20" width="30" height="18" rx="3"/><path d="M6 24h3m30 0h3M20 20v-6h8v6M11 11h26"/><circle cx="24" cy="11" r="3" fill="#162137"/>',
        "Sensor": '<circle cx="24" cy="24" r="4" fill="#ff8c43"/><path d="M16 16q-8 8 0 16m16-16q8 8 0 16M11 11q-13 13 0 26m26-26q13 13 0 26"/>',
        "Display": '<rect x="6" y="10" width="36" height="25" rx="3"/><path d="M18 40h12m-6-5v5M11 24h7l4-8 5 13 3-5h7"/>',
        "Lighting": '<path d="M18 32c0-6-6-7-6-14a12 12 0 0 1 24 0c0 7-6 8-6 14ZM19 37h10m-8 4h6"/>',
        "Input": '<circle cx="24" cy="24" r="13"/><path d="M24 17v14m-7-7h14"/>',
        "Audio": '<path d="M7 19h8l10-9v28l-10-9H7zM31 17q8 7 0 14m5-19q13 12 0 24"/>',
        "Passive component": '<path d="M3 24h8l4-9 6 18 6-18 6 18 4-9h8"/>',
        "Storage": '<path d="M11 41V16l10-10h16v35zM23 11v9m5-9v9m5-9v9"/>',
        "Prototyping": '<path d="M10 14v20h28V14M24 14v20"/><circle cx="10" cy="10" r="4"/><circle cx="24" cy="10" r="4"/><circle cx="38" cy="10" r="4"/>',
    }
    shape = shapes.get(category, motor if category.endswith("motor") else chip)
    return artwork(f'<svg width="48" height="48" viewBox="0 0 48 48" stroke="#ff914b" stroke-width="2.1" fill="none" stroke-linecap="round" stroke-linejoin="round">{shape}</svg>')


def reset():
    for key, value in zip(FILTERS, ["", "All", "All", SORTS[0], False]):
        st.session_state[key] = value
    st.session_state.cat_page = 0


def turn(step):
    st.session_state.cat_page += step


def prepare(components, rate):
    frame = components.copy()
    frame["interface"] = frame["interface"].fillna("Not listed").replace("None", "Not listed")
    frame["owned"] = frame.id.map(st.session_state.stock).fillna(0).astype(int)
    frame["unit_price"] = frame.price_gbp.map(lambda price: unit_cents(price, rate)/100)
    return frame


def interfaces(label):
    return [label] if label == "Not listed" else label.split()


def select(frame, query, category, interface, sort, owned):
    words = frame[["name", "category", "keywords", "interface"]].fillna("").agg(" ".join, axis=1)
    for term in query.replace("²", "2").split():
        frame = frame.loc[words.loc[frame.index].str.contains(term, case=False, regex=False)]
    if category != "All":
        frame = frame[frame.category == category]
    if interface != "All":
        frame = frame[frame.interface.map(lambda value: interface in interfaces(value)).astype(bool)]
    if owned:
        frame = frame[frame.owned > 0]
    if sort == SORTS[1]:
        return frame.sort_values("name", key=lambda series: series.str.lower())
    if sort in SORTS[2:]:
        return frame.sort_values("unit_price", ascending=sort == SORTS[2], kind="stable")
    return frame


def table(rows, symbol):
    st.dataframe(rows[["name","category","interface","owned","unit_price"]],
        hide_index=True, width="stretch", column_config={
            "name":"Component", "category":"Category", "interface":"Interface",
            "owned":"Owned", "unit_price":st.column_config.NumberColumn("Estimate", format=symbol+"%.2f")})


@st.dialog("Component details")
def details(row, symbol):
    st.subheader(row.name)
    st.write(f"{row.category} · {row.interface}")
    st.caption("Catalogue keywords")
    st.write("  ·  ".join(row.keywords.split()))
    st.write(f"Unit estimate **{symbol}{row.unit_price:.2f}**")
    st.caption("Check the exact module and datasheet for voltage limits and pin layout.")
    with st.form(f"inventory_{row.id}"):
        qty = st.number_input("Quantity owned", min_value=0, max_value=999, step=1, value=int(row.owned))
        st.caption("Updates My Inventory in this browser.")
        if st.form_submit_button("Save to inventory", type="primary"):
            st.session_state.stock[row.id] = qty
            st.rerun()


def cards(frame, symbol):
    pages = ceil(len(frame)/PAGE_SIZE)
    page = min(max(st.session_state.get("cat_page",0),0),pages-1)
    st.session_state.cat_page = page
    for i, row in enumerate(frame.iloc[page*PAGE_SIZE:(page+1)*PAGE_SIZE].itertuples()):
        if i%3 == 0:
            columns = st.columns(3)
        with columns[i%3].container(key=f"part_{row.id}"):
            st.html(f"""<div class="part-line"><div class="part-icon">{icon(row.category)}</div>
            <div class="part-cost">{symbol}{row.unit_price:.2f}</div></div>
            <div class="part-name">{escape(row.name)}</div>
            <div class="part-cat">{escape(row.category)}</div>
            <div class="part-line"><span>{escape(row.interface)}</span><span>{row.owned} owned</span></div>""")
            if st.button("View details", key=f"details_{row.id}", width="stretch"):
                details(row, symbol)
    if pages > 1:
        with st.container(horizontal=True, vertical_alignment="center", horizontal_alignment="center"):
            st.button("← Previous", on_click=turn, args=(-1,), disabled=page==0)
            st.caption(f"Page {page+1} of {pages}")
            st.button("Next →", on_click=turn, args=(1,), disabled=page==pages-1)


def catalogue(components):
    currency, rate = st.session_state.get("catalogue_prices", ("GBP",1.0))
    symbol = SYMBOLS[currency]
    frame = prepare(components, rate)
    st.html(f"""<style>
    .cat-head{{background:linear-gradient(100deg,#152139 57%,#352622);border:1px solid #33425a;border-radius:16px;padding:24px 28px;display:flex;align-items:center;justify-content:space-between}}
    .cat-title{{font-size:clamp(28px,3vw,44px);line-height:1.15;font-weight:750;margin:8px 0;letter-spacing:-.04em}}
    .cat-art{{display:flex;gap:12px;transform:rotate(-9deg)}}
    .cat-art div,.part-icon{{border:1px solid #67402e;background:#2c2426;border-radius:12px;display:grid;place-items:center}}
    .cat-art div{{width:66px;height:66px}}
    .cat-art div:nth-child(2){{transform:translateY(-10px)}}
    [class*="st-key-part_"]{{background:#111c30;border:1px solid #2a3950;border-radius:16px;padding:17px}}
    [class*="st-key-part_"]:hover{{border-color:#b06436}}
    .part-line{{display:flex;justify-content:space-between;align-items:center;color:#b9c9de;font-size:14px;gap:5px}}
    .part-cost{{font-size:21px;font-weight:700;color:#ff9955}}
    .part-icon img{{width:40px;height:40px}}
    .part-name{{font-size:21px;font-weight:700;margin:11px 0 1px;letter-spacing:-.4px}}
    .part-cat{{color:#a7b9d1;font-size:15px;margin-bottom:12px}}
    @media(max-width:1100px){{.cat-art{{display:none}}}}
    </style><div class="cat-head"><div><div class="cs-tag">CircuitScout AI &nbsp; / &nbsp; Library</div>
    <div class="cat-title" role="heading" aria-level="1">Component Catalogue</div>
    <div class="part-line">{len(frame)} components · {frame.category.nunique()} categories · {currency} estimates</div></div>
    <div class="cat-art" aria-hidden="true">{''.join('<div>'+icon(c)+'</div>' for c in ['Sensor','Microcontroller','Servo motor'])}</div></div>""")
    a,b,c = st.columns([1.5,1,1])
    query = a.text_input("Search components", placeholder="ESP32, motion, servo…", key=FILTERS[0])
    category = b.selectbox("Category", ["All"]+sorted(frame.category.unique()), key=FILTERS[1])
    choices = {label for name in frame.interface for label in interfaces(name)}
    interface = c.selectbox("Interface", ["All"]+sorted(choices), key=FILTERS[2])
    with st.container(horizontal=True, vertical_alignment="center"):
        sort = st.selectbox("Sort by", SORTS, key=FILTERS[3], label_visibility="collapsed", width=195)
        owned = st.toggle("Owned only", key=FILTERS[4])
        st.button("Reset filters", on_click=reset)
    criteria = (query, category, interface, sort, owned)
    if st.session_state.get("cat_filters") != criteria:
        st.session_state.cat_page = 0
        st.session_state.cat_filters = criteria
    results = select(frame, *criteria)
    note = f" · 1 GBP = {rate:g} {currency}" if currency != "GBP" else ""
    st.caption(f"{len(results)} of {len(frame)} components · Example prices{note} · No live stock check")
    if results.empty:
        st.info("No matches. Try a shorter search or reset the filters.")
        return
    grid, listing, comparison = st.tabs(["Cards", "Table", "Compare"])
    with grid:
        cards(results, symbol)
    with listing:
        table(results, symbol)
    with comparison:
        names = st.multiselect("Choose up to four parts from the full catalogue", sorted(frame.name), max_selections=4)
        if names:
            table(frame.set_index("name").loc[names].reset_index(), symbol)
        else:
            st.caption("Try SG90 and MG996R to compare their catalogue prices and interfaces.")
