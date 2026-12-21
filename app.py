import streamlit as st
import pandas as pd
from pathlib import Path
from recommendation import recommend_components
from quantity import add_quantities, calculate_costs
from matcher import find_projects, ai_recommend_components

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

    algorithm = st.selectbox(
        "Recommendation engine",
        [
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
            st.write("**Inventory:**", inventory or "None")

            st.divider()

            st.subheader("Recommended components")

            if algorithm == "AI — TF-IDF & Cosine Similarity":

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

                suggested = add_quantities(project, recommendations)
                st.caption(
                    "Edit Quantity to match your design. The robotic hand example assumes "
                    "one servo and flex sensor per finger, five fingers by default, "
                    "and two boards for a wireless glove. Other parts usually start at one."
                )
                edited = st.data_editor(
                    suggested[["name", "quantity"]],
                    disabled=["name"],
                    hide_index=True,
                    width="stretch",
                    column_config={
                        "name": "Component",
                        "quantity": st.column_config.NumberColumn(
                            "Quantity", min_value=0, max_value=999,
                            step=1, required=True, format="%d"
                        ),
                    },
                )
                suggested["quantity"] = edited["quantity"]
                recommendations = calculate_costs(suggested)
                total = round(recommendations["subtotal"].sum(), 2)

                col1, col2 = st.columns(2)

                with col1:

                    st.metric(
                        "Component types",
                        int((recommendations["quantity"] > 0).sum())
                    )

                with col2:

                    st.metric(
                        "Estimated cost",
                        f"£{total:.2f}"
                    )

                st.dataframe(
                    recommendations[
                        ["name", "quantity", "price_gbp", "subtotal"]
                    ],
                    hide_index=True,
                    width="stretch",
                    column_config={
                        "name": "Component",
                        "quantity": "Qty",
                        "subtotal": st.column_config.NumberColumn("Subtotal", format="£%.2f"),
                        "price_gbp": st.column_config.NumberColumn(
                            "Unit price",
                            format="£%.2f"
                        )
                    }
                )

                if currency == "GBP":

                    remaining = budget - total

                    if remaining >= 0:

                        st.success(
                            f"Remaining budget: £{remaining:.2f}"
                        )

                    else:

                        st.error(
                            f"Over budget by £{abs(remaining):.2f}"
                        )

                else:

                    st.info(
                        "Prices are currently available in GBP only. "
                        "Currency conversion is under development."
                    )

                st.caption(
                    "Example prices in GBP. Review suggested quantities. "
                    "Inventory and electrical compatibility "
                    "have not yet been verified."
                )
# ---------------- COMPONENT CATALOGUE ----------------
