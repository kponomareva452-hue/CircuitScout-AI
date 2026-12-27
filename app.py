from builder_ui import project_form, panel, breakdown
from scout_ui import navigation, dashboard
import streamlit as st
import pandas as pd
from pathlib import Path
from html import escape
from recommendation import recommend_components
from quantity import add_quantities
from prices import SYMBOLS, EXAMPLES, unit_cents, inventory_breakdown, shopping_list, shopping_csv
from matcher import find_projects, ai_recommend_components
from hybrid import hybrid_recommend
from explanations import show_reasons
from compatibility import check_compatibility
from voltage import check_voltage

# ---------------- PAGE CONFIGURATION ----------------

st.set_page_config(
    page_title="CircuitScout AI",
    page_icon="⚡",
    layout="wide"
)


# ---------------- DATABASE ----------------

DATA_PATH = Path(__file__).parent / "data" / "components.csv"

components = pd.read_csv(DATA_PATH)


# ---------------- INVENTORY ----------------

if "stock" not in st.session_state:
    st.session_state.stock = {}


def show_savings(reused, currency):
    """Keep the breakdown visible and wrap each part within narrow screens."""
    symbol = SYMBOLS[currency]
    st.markdown("#### Savings by component")
    st.caption("Only the units used in this project count towards savings.")
    items = []
    for part in reused.itertuples(index=False):
        items.append(f"""
        <li style="padding:0.6rem 0;border-top:1px solid #8794a555">
            <div style="display:flex;flex-wrap:wrap;justify-content:space-between;gap:0.25rem 1rem">
                <strong style="overflow-wrap:anywhere;min-width:0">{escape(str(part.name))}</strong>
                <strong>{symbol}{part.saved:.2f} {currency} saved</strong>
            </div>
            <div style="display:flex;flex-wrap:wrap;gap:0.2rem 1rem;font-size:0.9rem">
                <span>Required {int(part.required)}</span>
                <span>Owned {int(part.owned)}</span>
                <span>Used from stock {int(part.used)}</span>
            </div>
        </li>""")
    st.html('<ul style="list-style:none;padding:0;margin:0">' + "".join(items) + "</ul>")


def edit_stock(parts, key):
    """Keep the editor's starting values fixed while Streamlit reruns."""
    base_key = key + "_base"
    if base_key not in st.session_state:
        st.session_state[base_key] = st.session_state.stock.copy()

    rows = parts.copy()
    rows["owned"] = rows["id"].map(st.session_state[base_key]).fillna(0).astype(int)
    columns = ["name", "owned"]
    if "quantity" in rows:
        columns.insert(1, "quantity")

    edited = st.data_editor(
        rows[columns],
        key=key,
        disabled=["name"],
        hide_index=True,
        width="stretch",
        column_config={
            "name": "Component",
            "quantity": st.column_config.NumberColumn(
                "Required", min_value=0, max_value=999, step=1, required=True
            ),
            "owned": st.column_config.NumberColumn(
                "Owned", min_value=0, max_value=999, step=1, required=True
            ),
        },
    )
    for column in columns[1:]:
        rows[column] = edited[column].astype(int)

    # Update only displayed components, keeping unrelated stock intact.
    st.session_state.stock.update(zip(rows["id"], rows["owned"]))
    return rows


def open_project_map(parts, location, currency, rate):
    st.session_state["map_prices"] = (currency, rate)
    # Keep required quantities separate so later inventory edits still count.
    st.session_state["map_project"] = (parts.copy(), location.strip())
    from city_search import locate
    st.session_state["city_query"] = location.strip()
    locate(location)
    st.session_state["navigation"] = "📍 Supplier Map"


def project_list_on_map():
    if "map_project" not in st.session_state:
        return
    required, city = st.session_state["map_project"]
    current = required.copy()
    current["owned"] = current["id"].map(st.session_state.stock).fillna(0).astype(int)
    currency, rate = st.session_state.get("map_prices", ("GBP", 1.0))
    symbol = SYMBOLS[currency]
    items, cost, _ = shopping_list(current, rate)
    summary = f"{int(items.quantity.sum())} units · {symbol}{cost:.2f} estimated" if not items.empty else "Already owned"
    with st.expander(f"Project shopping list · {summary}"):

        st.text(f"Project location · {city}")
        st.caption("Check the starting point below, then search OpenStreetMap for shops.")
        if items.empty:
            st.success("Your inventory covers this project.")
        else:
            units = int(items["quantity"].sum())
            st.write(f"**To buy · {units} {'unit' if units == 1 else 'units'}** · {symbol}{cost:.2f} estimated")
            st.dataframe(
                items[["name", "quantity", "subtotal"]],
                hide_index=True, width="stretch",
                column_config={"name": "Component", "quantity": "To buy",
                               "subtotal": st.column_config.NumberColumn("Estimate", format=symbol + "%.2f")},
            )
            st.download_button("Download shopping list (CSV)",
                               shopping_csv(items, currency),
                               "CircuitScout-shopping-list.csv", mime="text/csv")
            if currency != "GBP":
                st.caption(f"Estimate rate · 1 GBP = {rate:g} {currency} · not live")
            st.caption("Catalogue estimates only. Confirm availability and prices with each shop.")
        if st.button("Remove list from map"):
            del st.session_state["map_project"]
            st.rerun()


def open_online(parts, location, budget, currency):
    st.session_state["online_project"] = (parts.copy(), location.strip(), budget, currency)
    st.session_state["navigation"] = "🛒 Online shopping"


# ---------------- SIDEBAR ----------------

page = navigation()
stock_slot = st.sidebar.container()

if page != "⚡ Project Builder":
    st.session_state.pop("project_parts_base", None)


# ---------------- DASHBOARD ----------------

if page == "🏠 Dashboard":

    dashboard(components)

# ---------------- PROJECT BUILDER ----------------

elif page == "⚡ Project Builder":

    project, location, budget, currency, symbol, rate, algorithm, analyse = project_form()

    # Keep results visible when an edit triggers a Streamlit rerun.
    request = (project, location, algorithm)
    if st.session_state.get("last_request") != request:
        st.session_state.pop("project_parts_base", None)
        st.session_state.pop("project_parts", None)
        st.session_state.pop("builder_quantities", None)
    if analyse:
        st.session_state["last_request"] = request
    elif st.session_state.get("last_request") != request:
        st.session_state.pop("last_request", None)

    if st.session_state.get("last_request") == request:

        if not project.strip():
            st.warning("Please describe your project.")

        elif not location.strip():
            st.warning("Please enter your city.")

        else:
            panel("03", "Recommended components")

            trace = {"reasons": {}}
            if algorithm == "Hybrid AI — Recommended":
                recommendations = hybrid_recommend(project, trace=trace)
                request = trace["request"]
                excluded = trace["excluded"]
                if excluded:

                    st.info(
                        "Excluded components: "
                        + ", ".join(sorted(excluded))
                    )

            elif algorithm == "AI — TF-IDF & Cosine Similarity":
                recommendations = ai_recommend_components(project, trace=trace)

                matches = find_projects(project)

                if not matches.empty:

                    best_match = matches.iloc[0]

                    similarity = best_match["similarity"]

                    st.markdown("#### Project similarity")

                    st.progress(float(min(similarity, 1.0)))

                    st.write(
                        f"Cosine similarity: {similarity:.3f}"
                    )

                    st.caption(
                        "Similarity measures text overlap, "
                        "not recommendation accuracy."
                    )

                    with st.expander("View similar projects"):

                        for row in matches.itertuples():

                            st.write(
                                f"**{row.similarity:.3f}** — "
                                f"{row.description}"
                            )

            else:

                recommendations = recommend_components(
                    project, components, reasons=trace["reasons"]
                )

            if recommendations.empty:

                st.info(
                    "No suitable components found. "
                    "Try describing your project in more detail."
                )

            else:

                show_reasons(recommendations, trace)

                quantity_text = (
                    request
                    if algorithm == "Hybrid AI — Recommended"
                    else project
                )

                suggested = add_quantities(
                    quantity_text,
                    recommendations
                )
                
                st.caption("Edit Required and Owned, then press Enter. Quantities sync with My Inventory.")
                if "hand" in project.lower():
                    st.caption("The hand example assumes one servo and flex sensor per finger and two boards for a wireless glove.")
                summary = st.empty()
                # Rebuild the editor with current inventory after leaving this page.
                # Only required quantities belong to the project, keyed by catalogue ID.
                if "project_parts_base" not in st.session_state:
                    required = st.session_state.get("builder_quantities", {})
                    suggested["quantity"] = (
                        suggested["id"].map(required).fillna(suggested["quantity"]).astype(int)
                    )
                parts = edit_stock(suggested, "project_parts")
                st.session_state["builder_quantities"] = dict(zip(parts["id"], parts["quantity"]))
                warnings = check_compatibility(parts)
                lines, total, saved = inventory_breakdown(parts, rate)
                basket = lines[lines["quantity"] > 0]
                with summary.container():
                    breakdown(parts, basket, warnings)

                panel("04", "Electrical compatibility")

                if warnings:
                    for warning in warnings:
                        st.warning(warning)
                else:
                    st.info("No conflicts detected by current rules.")

                st.caption(
                    "Checks selected I²C address and signal voltage conflicts. "
                    "Full electrical compatibility is not yet verified."
                )

                with st.expander("⚡ Voltage compatibility checker"):

                    receiver = st.selectbox(
                        "Receiving microcontroller",
                        ["ESP32 DevKit"]
                    )

                    signal_voltage = st.number_input(
                        "Incoming signal voltage (V)",
                        min_value=0.0,
                        max_value=24.0,
                        value=5.0,
                        step=0.1
                    )

                    result = check_voltage(receiver, signal_voltage)

                    if result.startswith("Warning"):
                        st.error(result)

                    else:
                        st.info(result)

                    st.caption(
                        "Checks the maximum input voltage only. "
                        "Full electrical compatibility is not verified."
                    )
                
                panel("05", "Shopping list")
                col1, col2, col3 = st.columns(3)
                col1.metric("Before inventory", f"{symbol}{total + saved:.2f}")
                col2.metric("Saved", f"{symbol}{saved:.2f}")
                col3.metric("Parts estimate", f"{symbol}{total:.2f}")

                reused = lines[lines["used"] > 0]
                if not reused.empty:
                    show_savings(reused, currency)

                if basket.empty:
                    st.success("You have all the listed parts.")
                else:
                    st.dataframe(
                        basket[["name", "quantity", "unit_price", "subtotal"]],
                        hide_index=True,
                        width="stretch",
                        column_config={
                            "name": "Component",
                            "quantity": "To buy",
                            "unit_price": st.column_config.NumberColumn("Unit price", format=symbol + "%.2f"),
                            "subtotal": st.column_config.NumberColumn("Subtotal", format=symbol + "%.2f"),
                        },
                    )

                if not basket.empty:
                    online, nearby = st.columns(2)
                    online.button("Plan online orders", type="primary", width="stretch",
                              on_click=open_online, args=(parts, location, budget, currency))
                    nearby.button("Find suppliers for this list", width="stretch",
                              on_click=open_project_map, args=(parts, location, currency, rate))
                    st.download_button("Download shopping list (CSV)", shopping_csv(basket, currency),
                                       file_name="CircuitScout-shopping-list.csv", mime="text/csv")
                    st.caption("Plan online orders in GBP for the UK or EUR for France, or use the Supplier Map for local shops.")

                remaining = round(budget - total, 2)
                if remaining >= 0:
                    st.success(f"Remaining budget: {symbol}{remaining:.2f}")
                else:
                    st.error(f"Over budget by {symbol}{abs(remaining):.2f}")
                st.caption(f"Estimated parts in {currency}. Delivery excluded. Check stock and compatibility.")
                from project_plan import project_plan
                st.download_button(
                    "Download printable project plan (HTML)",
                    project_plan(project, parts, budget, currency, rate, warnings),
                    file_name="CircuitScout-plan.html", mime="text/html",
                )
                st.caption("Open the file in your browser and choose Print → Save as PDF. Includes your project description and inventory for these parts.")

# ---------------- COMPONENT CATALOGUE ----------------


elif page == "📦 Component Catalogue":

    from catalogue_ui import catalogue
    catalogue(components)


elif page == "🛒 Online shopping":
    from online_orders import show_orders
    show_orders()


# ---------------- SUPPLIER MAP ----------------

elif page == "📍 Supplier Map":

    from supplier_map import show_supplier_map
    show_supplier_map(project_list_on_map)


# ---------------- MY INVENTORY ----------------

elif page == "🧰 My Inventory":

    from inventory_ui import inventory
    inventory(components)


from inventory_ui import sync_stock
with stock_slot:
    sync_stock(components)

