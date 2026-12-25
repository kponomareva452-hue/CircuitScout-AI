"""Project Builder presentation. All examples are editable and run locally."""
import streamlit as st
from prices import EXAMPLES, SYMBOLS

EXAMPLES_BY_NAME = {
    "Wireless robotic hand": "Build a robotic hand controlled by a wireless glove with five moving fingers",
    "Servo shopping list": "Only five SG90 servos and one PCA9685",
    "I²C address check": "Two MPU6050 sensors",
}
ENGINES = [
    "Hybrid AI — Recommended",
    "AI — TF-IDF & Cosine Similarity",
    "Rule-based — Keyword Matching",
]


def use_example():
    name = st.session_state.get("example_pick")
    if name:
        st.session_state.builder_description = EXAMPLES_BY_NAME[name]
        st.session_state.example_pick = None


def panel(number, title):
    st.html(f'<div class="build-step"><span>{number}</span>{title}</div>')


def project_form():
    st.html("""
    <style>
    .build-banner{position:relative;overflow:hidden;padding:26px 30px;background:linear-gradient(105deg,#131f34 48%,#232334);border:1px solid #31425a;border-radius:17px}
    .build-banner .title{letter-spacing:-.04em;font-size:clamp(32px,3.4vw,47px);font-weight:770;line-height:1.16;margin:9px 0}
    .build-banner .sub{color:#bac9dc;line-height:1.45;font-size:16px;max-width:65%}
    .build-banner .traces{position:absolute;right:0;top:0;width:30%;height:100%;background:radial-gradient(#596177 1px,transparent 1px) 0 0/16px 16px;mask-image:linear-gradient(90deg,transparent,black)}
    .traces i{position:absolute;right:0;width:67%;height:2px;background:#ff893d;top:49%}
    .traces i:first-child{top:26%;width:44%}.traces i:last-child{top:72%;width:52%}
    .traces i:before{content:"";position:absolute;top:-6px;left:-14px;width:10px;height:10px;border:2px solid #ff893d;border-radius:50%;background:#151f32;box-shadow:0 0 0 5px #ff893d20}
    .build-step{display:flex;align-items:center;gap:12px;font-size:21px;font-weight:700;letter-spacing:-.4px}
    .build-step span{font:600 13px monospace;letter-spacing:.5px;background:#3c2923;color:#ff9956;padding:7px 8px;border-radius:8px}
    .st-key-brief,.st-key-constraints{background:#101a2d;border-radius:16px;border:1px solid #293953;padding:22px}
    .st-key-samples button{padding:5px 11px;background:#17263d;border:1px solid #344763;border-radius:20px;min-height:32px}
    .st-key-samples button p{font-size:14px;color:#dce7f8}
    .st-key-samples button:hover{border-color:#ff893d}
    .st-key-start button{min-height:48px}
    .build-summary{background:#142137;border-radius:10px;padding:13px 17px;color:#c7d6ed;line-height:1.6;border-left:3px solid #ff812f}
    .build-summary strong{color:#ff9956}
    @media(max-width:720px){.build-banner .traces{display:none}.build-banner .sub{max-width:100%}.build-banner,.st-key-brief,.st-key-constraints{padding:16px}}
    </style>
    <div class="build-banner"><div class="cs-tag">CircuitScout AI &nbsp; / &nbsp; Design</div>
    <div class="title" role="heading" aria-level="1">Project Builder</div>
    <div class="sub">Turn a project idea or a list of parts into a shopping plan.</div>
    <div class="traces" aria-hidden="true"><i></i><i></i><i></i></div></div>
    """)
    left, right = st.columns([1.45, 1], vertical_alignment="top")
    with left.container(key="brief"):
        panel("01", "Your idea")
        project = st.text_area("Describe your project",
                               placeholder="I want to build a robotic hand controlled by a wireless glove…",
                               height=138, key="builder_description", persist_state="session")
        st.caption("Include quantities and any parts to avoid. Try “two SG90 servos without an MG996R”.")
        st.markdown("**Try an example**")
        samples = st.container(horizontal=True, key="samples", gap="small")
        st.caption("Choosing an example replaces the description. You can edit it before analysing.")
    with right.container(key="constraints"):
        panel("02", "Project settings")
        location = st.text_input("Your city", placeholder="Paris, France", key="builder_city", persist_state="session")
        a, b = st.columns([1.25, 1])
        budget = a.number_input("Maximum budget", min_value=1, value=50, key="builder_budget", persist_state="session")
        currency = b.selectbox("Currency", ["GBP", "EUR", "USD", "UAH"], key="builder_currency", persist_state="session")
        rate = 1.0
        if currency != "GBP":
            rate = st.number_input(f"{currency} per 1 GBP · editable example rate",
                                   min_value=0.0001, value=EXAMPLES[currency],
                                   format="%.4f", step=0.01, key=f"rate_{currency}", persist_state="session")
            st.caption("Example conversion only. Online orders use EUR.")
        st.session_state["catalogue_prices"] = (currency, rate)
        algorithm = st.selectbox("Recommendation engine", ENGINES, key="builder_engine", persist_state="session")
        st.caption({
            ENGINES[0]: "Combines named parts with similar projects and respects explicit exclusions.",
            ENGINES[1]: "Finds similar project descriptions using word overlap.",
            ENGINES[2]: "Looks for predefined keywords in your description.",
        }[algorithm])
    with st.container(key="start"):
        analyse = st.button("⚡ Analyse my project", type="primary", width="stretch")
    samples.pills("Example projects", list(EXAMPLES_BY_NAME), key="example_pick",
                  on_change=use_example, label_visibility="collapsed")
    return project, location, budget, currency, SYMBOLS[currency], rate, algorithm, analyse


def breakdown(parts, basket, warnings):
    units = int(parts.quantity.sum())
    needed = int(basket.quantity.sum()) if not basket.empty else 0
    count = len(warnings)
    st.html(f'<div class="build-summary"><strong>{units}</strong> required &nbsp; · &nbsp; '
            f'<strong>{units-needed}</strong> covered by inventory &nbsp; · &nbsp; '
            f'<strong>{needed}</strong> to buy &nbsp; · &nbsp; '
            f'<strong>{count}</strong> compatibility warning{"s" if count != 1 else ""}</div>')
