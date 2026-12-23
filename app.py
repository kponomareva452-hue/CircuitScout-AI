import streamlit as st
import pandas as pd
from pathlib import Path
from recommendation import recommend_components
from quantity import add_quantities
from prices import SYMBOLS, EXAMPLES, unit_cents, shopping_list, shopping_csv
from matcher import find_projects, ai_recommend_components
from hybrid import hybrid_recommend, split_request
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
    with st.container(border=True):
        st.subheader("Project shopping list")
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

with st.sidebar:

    st.title("⚡ CircuitScout AI")

    st.caption("Electronic Component Assistant")

    st.divider()

    page = st.radio(
        "Navigation",
        [
            "🏠 Dashboard",
            "⚡ Project Builder",
            "📦 Component Catalogue",
            "🛒 Online shopping",
            "📍 Supplier Map",
            "🧰 My Inventory"
        ],
        key="navigation",
    )

    st.divider()

    st.caption("Version 0.1.0")
    st.caption("ForgeHacks 2026")


if page != "🧰 My Inventory":
    st.session_state.pop("inventory_base", None)
if page != "⚡ Project Builder":
    st.session_state.pop("project_parts_base", None)
    st.session_state.pop("last_request", None)


# ---------------- DASHBOARD ----------------

if page == "🏠 Dashboard":

    st.title("Dashboard")

    st.write("Welcome to CircuitScout AI")

    st.divider()

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "Components",
            len(components)
        )

    with col2:
        st.metric(
            "Categories",
            components["category"].nunique()
        )

    with col3:
        st.metric(
            "Interfaces",
            components["interface"].nunique()
        )

    st.divider()

    st.subheader("Components by category")

    category_counts = components["category"].value_counts()

    st.bar_chart(
        category_counts,
        color="#FF6B00"
    )


# ---------------- PROJECT BUILDER ----------------

elif page == "⚡ Project Builder":

    st.title("⚡ CircuitScout AI")

    st.subheader("From your idea to the right components.")

    st.write(
        "Find compatible electronic components, "
        "compare prices and discover local suppliers."
    )

    st.divider()

    st.header("Let's build your project")

    project = st.text_area(
        "Describe your project",
        placeholder="I want to build a robotic hand with five servo motors...",
        height=150
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        location = st.text_input(
            "Your city",
            placeholder="Cambridge, UK"
        )

    with col2:
        budget = st.number_input(
            "Maximum budget",
            min_value=1,
            value=50
        )

    with col3:
        currency = st.selectbox(
            "Currency",
            ["GBP", "EUR", "USD", "UAH"]
        )

    symbol = SYMBOLS[currency]
    rate = 1.0
    if currency != "GBP":
        rate = st.number_input(f"{currency} per 1 GBP · editable example rate",
                               min_value=0.0001, value=EXAMPLES[currency],
                               format="%.4f", step=0.01, key=f"rate_{currency}")
        st.caption("This rate is for estimates only. Enter your own rate for a more accurate comparison.")
    st.session_state["catalogue_prices"] = (currency, rate)

    st.caption("After analysing, enter your stock in Owned or use My Inventory.")

    st.divider()

    algorithm = st.selectbox(
        "Recommendation engine",
        [
            "Hybrid AI — Recommended",
            "AI — TF-IDF & Cosine Similarity",
            "Rule-based — Keyword Matching"
        ]
    )

    analyse = st.button(
        "⚡ Analyse my project",
        type="primary",
        width="stretch"
    )

    # Keep results visible when an edit triggers a Streamlit rerun.
    request = (project, location, algorithm)
    if st.session_state.get("last_request") != request:
        st.session_state.pop("project_parts_base", None)
        st.session_state.pop("project_parts", None)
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
            st.success("Project information received!")

            st.subheader("Project summary")

            st.write("**Project:**", project)
            st.write("**Location:**", location)
            st.write("**Budget:**", budget, currency)


            st.divider()

            st.subheader("Recommended components")

            if algorithm == "Hybrid AI — Recommended":

                recommendations = hybrid_recommend(project)

                request, excluded = split_request(project)

                st.success("Hybrid analysis completed")

                if excluded:

                    st.info(
                        "Excluded components: "
                        + ", ".join(sorted(excluded))
                    )

            elif algorithm == "AI — TF-IDF & Cosine Similarity":
                recommendations = ai_recommend_components(
                    project
                )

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
                    project,
                    components
                )

            if recommendations.empty:

                st.info(
                    "No suitable components found. "
                    "Try describing your project in more detail."
                )

            else:

                quantity_text = (
                    request
                    if algorithm == "Hybrid AI — Recommended"
                    else project
                )

                suggested = add_quantities(
                    quantity_text,
                    recommendations
                )
                
                st.caption(
                    "Edit Quantity to match your design. The robotic hand example assumes "
                    "one servo and flex sensor per finger, five fingers by default, "
                    "and two boards for a wireless glove. Other parts usually start at one."
                )
                st.caption("Enter what you already have in Owned. Press Enter to apply an edit. Stock lasts for this session.")
                parts = edit_stock(suggested, "project_parts")

                st.subheader("Electrical compatibility")

                warnings = check_compatibility(parts)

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
                
                basket, total, saved = shopping_list(parts, rate)

                st.subheader("Shopping list")
                col1, col2, col3 = st.columns(3)
                col1.metric("Before inventory", f"{symbol}{total + saved:.2f}")
                col2.metric("Saved", f"{symbol}{saved:.2f}")
                col3.metric("Parts estimate", f"{symbol}{total:.2f}")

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
                    st.button("Plan online orders", type="primary", width="stretch",
                              on_click=open_online, args=(parts, location, budget, currency))
                    st.button("Find suppliers for this list",
                              on_click=open_project_map, args=(parts, location, currency, rate))
                    st.caption("Plan online orders in euros or use the Supplier Map for local shops.")

                remaining = round(budget - total, 2)
                if remaining >= 0:
                    st.success(f"Remaining budget: {symbol}{remaining:.2f}")
                else:
                    st.error(f"Over budget by {symbol}{abs(remaining):.2f}")
                st.caption(f"Estimated parts in {currency}. Delivery excluded. Check stock and compatibility.")
# ---------------- COMPONENT CATALOGUE ----------------


elif page == "📦 Component Catalogue":

    st.header("Component catalogue")

    st.caption("Example prices for development purposes")

    search = st.text_input(
        "Search components",
        placeholder="ESP32, servo, sensor..."
    )

    categories = ["All"] + sorted(
        components["category"].unique().tolist()
    )

    selected_category = st.selectbox(
        "Filter by category",
        categories
    )

    filtered = components.copy()

    if search.strip():
        search = search.strip()

        filtered = filtered[
            filtered["name"].str.contains(
                search, case=False, regex=False
            )
            |
            filtered["keywords"].str.contains(
                search, case=False, regex=False
            )
        ]

    if selected_category != "All":
        filtered = filtered[
            filtered["category"] == selected_category
        ]

    currency, rate = st.session_state.get("catalogue_prices", ("GBP", 1.0))
    symbol = SYMBOLS[currency]
    filtered = filtered.copy()
    filtered["unit_price"] = filtered["price_gbp"].map(lambda p: unit_cents(p, rate) / 100)
    if currency != "GBP":
        st.caption(f"Example conversion · 1 GBP = {rate:g} {currency} · not live")
    st.metric("Components found", len(filtered))

    st.dataframe(
        filtered[["name", "category", "interface", "unit_price"]],
        hide_index=True,
        width="stretch",
        column_config={
            "name": "Component",
            "category": "Category",
            "interface": "Interface",
            "unit_price": st.column_config.NumberColumn(
                "Example price",
                format=symbol + "%.2f"
            )
        }
    )


elif page == "🛒 Online shopping":
    from online_orders import show_orders
    show_orders()


# ---------------- SUPPLIER MAP ----------------

elif page == "📍 Supplier Map":

    from supplier_map import show_supplier_map
    project_list_on_map()
    show_supplier_map()


# ---------------- MY INVENTORY ----------------

elif page == "🧰 My Inventory":

    st.title("My Inventory")

    st.caption("Enter your quantities and press Enter. Stock is shared with Project Builder for this session only. Refreshing the browser resets it.")
    stock_table = edit_stock(components, "inventory")
    st.metric("Component types in stock", int((stock_table["owned"] > 0).sum()))



