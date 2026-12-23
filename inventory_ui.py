"""CircuitScout inventory, local browser storage and portable CSV backups."""
import csv
import io
import json
from html import escape

import streamlit as st
from prices import SYMBOLS, unit_cents
from scout_ui import artwork


# The browser owns the persistent copy. No shared inventory file on the server.
_bridge = st.components.v2.component("circuitscout_inventory_v1", js="""
export default function ({data, parentElement, setStateValue}) {
    const key = "CircuitScout.stock.v1";
    const note = document.createElement('div');
    note.style.cssText = "font:13px/1.5 sans-serif;color:#b8c6dc";
    parentElement.replaceChildren(note);
    try {
        const existing = localStorage.getItem(key);
        if (!data.ready) {
            note.textContent = "Loading inventory…";
            setStateValue("loaded", {raw: existing});
            return;
        }
        if (data.blocked) {
            note.textContent = "Session only · stored inventory unavailable";
            return;
        }
        if (existing !== data.previous && existing !== data.payload) {
            note.textContent = "Inventory changed elsewhere. Reload before editing.";
            note.style.color = "#ffb06a";
            return;
        }
        if (existing !== data.payload) localStorage.setItem(key, data.payload);
        note.textContent = "Inventory saved in this browser";
    } catch (e) {
        note.textContent = "Session only · export a CSV to keep your stock";
        note.style.color = "#ffb06a";
        if (!data.ready) setStateValue("loaded", {error:true});
    }
}
""")


def unpack(raw, ids):
    if raw is None:
        return {}
    if not isinstance(raw, str) or len(raw)>50000:
        raise ValueError
    obj = json.loads(raw)
    if not isinstance(obj, dict):
        raise ValueError
    valid = {str(i) for i in ids}
    if any(k not in valid or type(v) is not int or not 0 <= v <= 999 for k,v in obj.items()):
        raise ValueError
    return {int(k):v for k,v in obj.items()}


def sync_stock(components):
    state = st.session_state
    ready = "stock_previous" in state
    payload = json.dumps({str(int(i)):int(q) for i,q in state.stock.items() if q}, sort_keys=True)
    data = dict(ready=ready, previous=state.get("stock_previous"), payload=payload,
                blocked=state.get("stock_blocked",False))
    result = _bridge(data=data, key="stock_browser", on_loaded_change=lambda: None)
    if ready:
        state.stock_previous = payload
    elif result.loaded is not None:
        source = result.loaded
        try:
            if not isinstance(source, dict) or "raw" not in source:
                raise ValueError
            loaded = unpack(source["raw"], components.id)
            loaded.update({i:q for i,q in state.stock.items() if q})
            state.stock = loaded
            state.stock_previous = source["raw"]
        except (ValueError,TypeError,RecursionError):
            state.stock_previous = None
            state.stock_blocked = True
        state.pop("project_parts_base", None)
        state.pop("project_parts", None)
        state.pop("stock_editor_base", None)
        state.stock_version = state.get("stock_version",0)+1
        st.rerun()


def read_csv(content, components):
    if len(content)>100000:
        raise ValueError("Choose a CSV smaller than 100 KB.")
    reader = csv.DictReader(io.StringIO(content.decode("utf-8-sig")), strict=True)
    if reader.fieldnames != ["Component","Owned"]:
        raise ValueError("The CSV needs two columns in this order — Component,Owned")
    ids = {row.name.casefold():row.id for row in components.itertuples()}
    result = {}
    for n,row in enumerate(reader,2):
        name = (row["Component"] or "").strip().casefold()
        amount = (row["Owned"] or "").strip()
        if None in row or name not in ids or ids[name] in result:
            raise ValueError(f"Row {n} has an unknown or duplicate part or extra columns.")
        if not amount.isdecimal() or len(amount)>3:
            raise ValueError(f"Enter a whole number from 0 to 999 in row {n}.")
        result[ids[name]] = int(amount)
    if not result:
        raise ValueError("There are no quantities to import.")
    return result


def export_csv(rows):
    return rows[["name","owned"]].rename(columns={"name":"Component","owned":"Owned"}).to_csv(
        index=False).encode("utf-8-sig")


def apply_edits(key, ids):
    for index, edits in st.session_state[key]["edited_rows"].items():
        if "owned" in edits and edits["owned"] is not None:
            st.session_state.stock[ids[int(index)]] = int(edits["owned"])


def render_editor(rows):
    search, category = st.columns([1.7,1])
    query = search.text_input("Search inventory", placeholder="SG90, ESP32, sensor…").strip()
    group = category.selectbox("Category", ["All"] + sorted(rows.category.unique()))
    only_owned = st.toggle("Owned only")
    if query:
        rows = rows[(rows.name + " " + rows.category + " " + rows.keywords).str.contains(
            query,case=False,regex=False,na=False)]
    if group != "All":
        rows = rows[rows.category == group]
    if only_owned:
        rows = rows[rows.owned>0]
    state = st.session_state
    ids = tuple(rows.id)
    if state.get("stock_editor_ids") != ids or "stock_editor_base" not in state:
        state.stock_editor_ids = ids
        state.stock_version = state.get("stock_version",0)+1
        state.stock_editor_base = rows[["name","category","owned"]].reset_index(drop=True)
    if not ids:
        st.info("No parts match. Clear your search or turn off Owned only to add parts.")
        return
    key = f"inventory_grid_{state.stock_version}"
    st.caption(f"{len(ids)} results · Edit Owned and press Enter. Use 0 to remove a part from stock.")
    st.data_editor(state.stock_editor_base, key=key, hide_index=True, width="stretch",
        height=min(388,38+35*len(ids)), disabled=["name","category"],
        column_config={"name":"Component","category":"Category",
                       "owned":st.column_config.NumberColumn("Owned",required=True,
                                                           min_value=0,max_value=999,step=1)},
        on_change=apply_edits, args=(key,ids))


def transfer(rows):
    st.subheader("Back up your inventory")
    st.caption("The CSV includes every catalogue part, even when filters are active. It also works on another device.")
    st.download_button("Download inventory CSV", export_csv(rows), "CircuitScout-inventory.csv",
                       mime="text/csv",type="primary")
    st.divider()
    st.subheader("Import quantities")
    st.caption("Use the exported format. Only rows in your file change. A zero clears that part.")
    file = st.file_uploader("Inventory CSV", type=["csv"], key=f"load_stock_{st.session_state.get('upload_id',0)}")
    if not file:
        return
    try:
        updates = read_csv(file.getvalue(), rows)
    except (ValueError, csv.Error) as exc:
        st.error(str(exc))
        return
    preview = rows.loc[rows.id.isin(updates), ["id","name","owned"]].copy()
    preview["New quantity"] = preview.id.map(updates)
    preview = preview[preview.owned != preview["New quantity"]]
    if preview.empty:
        st.info("These quantities already match your inventory.")
        return
    st.dataframe(preview.drop(columns="id").rename(columns={"name":"Component","owned":"Current"}),
                 hide_index=True)
    if st.button(f"Apply changes to {len(preview)} component types",type="primary"):
        st.session_state.stock.update(updates)
        st.session_state.pop("stock_editor_base",None)
        st.session_state.upload_id = st.session_state.get("upload_id",0)+1
        st.session_state.stock_imported = len(preview)
        st.rerun()


def inventory(components):
    rows = components.copy()
    rows["owned"] = rows.id.map(st.session_state.stock).fillna(0).astype(int)
    held = rows[rows.owned>0]
    currency, rate = st.session_state.get("catalogue_prices",("GBP",1.0))
    amount = sum(unit_cents(r.price_gbp,rate)*r.owned for r in held.itertuples())
    drawers = artwork("""<svg width="176" height="118" viewBox="0 0 176 118">
    <g stroke="#ffb16e" stroke-width="1.6" stroke-linejoin="round">
    <path d="M24 24L61 6h105l-37 18Z" fill="#ffae69"/>
    <path d="M129 24l37-18v85l-37 19Z" fill="#99401b"/>
    <rect x="24" y="24" width="105" height="86" rx="3" fill="#241f26"/>
    """ + "".join(f'<rect x="{x}" y="{y}" width="43" height="21" rx="3" fill="#e86116"/><path d="M{x+14} {y+5}h15v4h-15Z" fill="#172135" stroke="none"/>' for x in (31,79) for y in (31,57,83)) + '</g></svg>')
    st.html(f"""<style>
    .stock-head{{display:flex;align-items:center;justify-content:space-between;padding:18px 30px;background:linear-gradient(110deg,#142139 48%,#362525);border:1px solid #33425a;border-radius:17px}}
    .stock-title{{font-weight:760;font-size:clamp(32px,3vw,44px);line-height:1.2;letter-spacing:-.04em;margin:8px 0}}
    .stock-copy{{color:#becde4;font-size:16px}}
    @media(max-width:850px){{.stock-art{{display:none}}.stock-head{{padding:20px}}}}
    </style><div class="stock-head"><div><div class="cs-tag">CircuitScout AI &nbsp; / &nbsp; Workshop</div>
    <div class="stock-title" role="heading" aria-level="1">My Inventory</div>
    <div class="stock-copy">Track your parts and leave what you already own off the shopping list.</div></div>
    <div class="stock-art" aria-hidden="true">{drawers}</div></div>""")
    if st.session_state.get("stock_blocked"):
        st.warning("Browser storage unavailable or unreadable. Download a CSV before leaving.")
    if st.session_state.pop("stock_imported",0):
        st.success("Inventory updated from CSV.")
    a,b,c = st.columns(3)
    a.metric("Component types",len(held))
    b.metric("Total units",int(held.owned.sum()))
    c.metric("Estimated value",f"{SYMBOLS[currency]}{amount/100:,.2f}")
    st.caption("All inventory · Catalogue estimates only. Quantities are saved in this browser for this site when storage is available.")
    edit, chart, backup = st.tabs(["Parts","Breakdown","Import & export"])
    with edit:
        render_editor(rows)
    with chart:
        if held.empty:
            st.info("Enter quantities in Parts to see the breakdown.")
        else:
            st.markdown("**Units by category**")
            counts = held.groupby("category").owned.sum().sort_values(ascending=False)
            largest = int(counts.max())
            for name,count in counts.items():
                st.progress(int(count)/largest, text=f"{name} · {int(count)}")
            st.caption("Bar lengths are relative to the largest category.")
    with backup:
        transfer(rows)
