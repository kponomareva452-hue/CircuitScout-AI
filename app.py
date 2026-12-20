import streamlit as st
import pandas as pd
from pathlib import Path
from recommendation import recommend_components

# ---------------- PAGE CONFIGURATION ----------------

st.set_page_config(
    page_title="CircuitScout AI",
    page_icon="⚡",
    layout="wide"
)


# ---------------- DATABASE ----------------

DATA_PATH = Path(__file__).parent / "data" / "components.csv"

components = pd.read_csv(DATA_PATH)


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
            "📍 Supplier Map",
            "🧰 My Inventory"
        ]
    )

    st.divider()

    st.caption("Version 0.1.0")
    st.caption("ForgeHacks 2026")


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

    inventory = st.text_input(
        "Components you already own",
        placeholder="ESP32, Arduino Uno, SG90..."
    )

    st.divider()

    analyse = st.button(
        "⚡ Analyse my project",
        type="primary",
        width="stretch"
    )

    if analyse:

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
            st.write("**Inventory:**", inventory or "None")
            
            st.divider()

            st.subheader("Recommended components")

            recommendations = recommend_components(
                project,
                components
            )

            if recommendations.empty:

                st.info(
                    "No matching components found. "
                    "Try describing your project in more detail."
                )

            else:

                st.metric(
                    "Suggested components",
                    len(recommendations)
                )

                st.dataframe(
                    recommendations[
                        ["name", "category", "price_gbp"]
                    ],
                    hide_index=True,
                    width="stretch"
                )

                st.caption(
                    "Initial suggestions using keyword matching. "
                    "Compatibility has not yet been verified."
                )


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

    st.metric("Components found", len(filtered))

    st.dataframe(
        filtered[["name", "category", "interface", "price_gbp"]],
        hide_index=True,
        width="stretch",
        column_config={
            "name": "Component",
            "category": "Category",
            "interface": "Interface",
            "price_gbp": st.column_config.NumberColumn(
                "Example price",
                format="£%.2f"
            )
        }
    )


# ---------------- SUPPLIER MAP ----------------

elif page == "📍 Supplier Map":

    st.title("Supplier Map")

    st.info("Supplier map is under development.")


# ---------------- MY INVENTORY ----------------

elif page == "🧰 My Inventory":

    st.title("My Inventory")

    st.info("Inventory management is under development.")