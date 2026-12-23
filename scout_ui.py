"""Presentation and navigation for CircuitScout. No network or pricing logic."""
import streamlit as st
from base64 import b64encode


def artwork(svg):
    svg = svg.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ', 1)
    data = b64encode(svg.encode()).decode("ascii")
    return f'<img alt="" src="data:image/svg+xml;base64,{data}">'

PAGES = ["🏠 Dashboard", "⚡ Project Builder", "📦 Component Catalogue",
         "🛒 Online shopping", "📍 Supplier Map", "🧰 My Inventory"]


def go(index):
    st.session_state.navigation = PAGES[index]


def board():
    """Draw a small development board with two headers and a central IC."""
    parts = []
    for x in (16, 264):
        for y in range(16, 192, 16):
            parts.append(f'<circle cx="{x}" cy="{y}" r="5" fill="#121d30" stroke="#ffc28b" stroke-width="2"/>')
    for i in range(8):
        for flip in ("", "translate(280 208) rotate(180)"):
            parts.append(f'''<g transform="{flip}">
            <path d="M25 {32+i*16} h{18+abs(4-i)*4} L84 {69+i*10} H104" fill="none" stroke="#ff9e59" stroke-width="2"/>
            <rect x="91" y="{66+i*10}" width="16" height="5" fill="#dbe4ed"/>
            <rect x="{102+i*10}" y="57" width="5" height="14" fill="#dbe4ed"/>
            </g>''')
    for x in (43, 62, 194, 213):
        parts.append(f'<rect x="{x}" y="16" width="12" height="21" rx="2" fill="#243248" stroke="#ffdfb6" stroke-width="2"/>')
    return f'''<svg viewBox="0 0 480 320" width="100%" aria-hidden="true">
    <g transform="matrix(.96 .49 -.89 .57 199 30)">
    <rect width="280" height="208" rx="14" y="12" fill="#863611" stroke="#e7631c" stroke-width="3"/>
    <rect width="280" height="208" rx="14" fill="#d65310" stroke="#ffad6e" stroke-width="3"/>
    <rect x="6" y="6" width="268" height="196" rx="10" stroke="#ffb479" fill="none"/>
    {''.join(parts)}
    <rect x="101" y="63" width="79" height="82" rx="5" fill="#050c16"/>
    <rect x="101" y="57" width="79" height="82" rx="5" fill="#182339" stroke="#64748b"/>
    <circle cx="110" cy="66" r="3" fill="#8496ac"/>
    <path d="M148 70 l-30 32 h19 l-7 24 31-34 h-19Z" fill="#ff812f"/>
    <path d="M107 0 v37 h64 V0" stroke="#ffc190" stroke-width="2" fill="#b64410"/>
    <path d="M112 30 V7 h10 v19 h10 V7 h10 v19 h10 V7 h10 v24" stroke="#ffc190" stroke-width="3" fill="none"/>
    <rect x="111" y="171" width="58" height="45" rx="4" fill="#a8b8cb"/>
    <rect x="111" y="205" width="58" height="15" rx="6" fill="#152135" stroke="#dae1ec" stroke-width="4"/>
    <rect x="122" y="211" width="36" height="3" fill="#c1ccdc"/>
    </g></svg>'''


def navigation():
    st.html("""<style>
    [data-testid="stMainBlockContainer"]{max-width:1160px;padding-top:4.4rem;padding-bottom:4rem}
    [data-testid="stSidebar"]{background:#0e1728;border-right:1px solid #223048}
    [data-testid="stSidebar"] [role=radiogroup]{gap:6px}
    [data-testid="stSidebar"] [role=radiogroup] label{min-width:100%;padding:10px 12px;border-radius:9px;margin:0;width:100%;color:#b7c5db}
    [data-testid="stSidebar"] [role=radiogroup] label:hover{background:#1b273d}
    [data-testid="stSidebar"] [role=radiogroup] label:has(input:checked){background:#39241e;box-shadow:inset 3px 0 #ff792b}
    [data-testid="stSidebar"] [role=radiogroup] label:has(input:checked) p{color:#ff9955;font-weight:650}
    [data-testid="stSidebar"] [role=radiogroup] label:focus-within{outline:2px solid #ffa369}
    [data-testid="stSidebar"] [role=radiogroup] label>span+div>div:first-child:has(+[data-testid="stMarkdownContainer"]){display:none}
    [data-testid="stSidebar"] [role=radiogroup] p{font-size:15px;word-spacing:2px}
    .cs-brand{display:flex;align-items:center;font-size:23px;font-weight:750;letter-spacing:-.7px;gap:8px;margin-bottom:24px}
    .cs-board img{width:100%;display:block}
    .cs-brand span,.cs-hero em{color:#ff842f;font-style:normal}
    .cs-tag{font:600 11px/1.5 monospace;letter-spacing:1.55px;color:#ff9956;text-transform:uppercase}
    .cs-hero{position:relative;overflow:hidden;padding:38px;border:1px solid #32425b;border-radius:20px;
    background:radial-gradient(ellipse at 82% 55%,#472b2499,transparent 42%),radial-gradient(#344259 1px,transparent 1px) 0 0/19px 19px,#101b2e}
    .cs-hero:before{content:"";position:absolute;inset:0;background:linear-gradient(90deg,#101b2e 25%,#101b2ee0 47%,transparent 80%)}
    .cs-copy{position:relative;width:58%;z-index:1}
    .cs-head{font-size:clamp(34px,4vw,56px);font-weight:780;line-height:1.04;letter-spacing:-.045em;margin:19px 0}
    .cs-note{font-size:16px;line-height:1.55;color:#bbc9dd;max-width:440px}
    .cs-board{position:absolute;width:43%;top:50%;right:2%;transform:translateY(-50%);filter:drop-shadow(0 18px 14px #04081299)}
    [data-testid="stMetric"],[class*="st-key-tool_"]{background:#111c2f;border:1px solid #26344c;border-radius:14px;padding:16px}
    [data-testid="stMetricValue"]{font-weight:700;letter-spacing:-.03em}
    .cs-counts{display:flex;gap:28px;flex-wrap:wrap;font-size:15px;color:#aabbd1}
    .cs-counts b{color:#fafcff;margin-right:5px}
    .cs-tool{color:#b8c6dc;line-height:1.5;min-height:4.5em;font-size:15px}
    [data-testid="stBaseButton-primary"]{background:#ff8029;color:#111827;border-color:#ff8029;font-weight:700}
    [data-testid="stBaseButton-primary"]:hover{background:#ff9a54;color:#101827}
    @media(max-width:820px){.cs-board{display:none}.cs-copy{width:100%}.cs-hero{padding:24px}.cs-tool{min-height:0}.cs-counts{gap:12px}}
    </style>""")
    with st.sidebar:
        logo = artwork('''<svg width="35" height="35" viewBox="0 0 36 36">
        <rect width="36" height="36" rx="10" fill="#ff8029"/><path d="M22 4 8 20h9l-3 12 14-17h-9Z" fill="#101827"/>
        </svg>''')
        st.html(f'''<div class="cs-brand">{logo}<div>CircuitScout <span>AI</span></div></div><div class="cs-tag">Workspace</div>''')
        page = st.radio("Navigation", PAGES, key="navigation", label_visibility="collapsed")
        st.divider()
        st.caption("Built for ForgeHacks 2026")
    return page


def dashboard(components):
    st.html(f'''<div class="cs-hero"><div class="cs-copy">
    <div class="cs-tag">CircuitScout AI &nbsp; / &nbsp; Electronics planner</div>
    <div class="cs-head" role="heading" aria-level="1">From idea to<br><em>shopping list.</em></div>
    <div class="cs-note">Describe your build. Find the parts you need, check for conflicts and compare costs including delivery.</div>
    </div><div class="cs-board">{artwork(board())}</div></div>''')
    a, b = st.columns(2)
    a.button("Start a project  →", type="primary", on_click=go, args=(1,), width="stretch")
    b.button("Browse components", on_click=go, args=(2,), width="stretch")
    st.subheader("Your workspace")
    tools = [(3, "Compare online offers and see what each basket costs with delivery."),
             (4, "Find local electronics shops and check how far they are from you."),
             (5, "Track the parts you own so they come off your shopping list.")]
    for col, (idx, note) in zip(st.columns(3), tools):
        with col.container(key=f"tool_{idx}"):
            st.markdown(f"**{PAGES[idx]}**")
            st.html(f'<div class="cs-tool">{note}</div>')
            st.button({3:"Plan orders",4:"Explore map",5:"Edit inventory"}[idx],
                      on_click=go, args=(idx,), width="stretch")
    st.html(f'''<div class="cs-counts"><span><b>{len(components)}</b> components</span>
    <span><b>{components.category.nunique()}</b> categories</span>
    <span><b>{components.interface.nunique()}</b> interfaces</span></div>''')
    with st.expander("Components by category"):
        st.bar_chart(components.category.value_counts(), color="#FF6B00")
