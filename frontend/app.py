"""
Kisan Saathi — Karnataka Farmer Scheme Assistant
Clean professional UI with language toggle
"""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st
from backend.rag_engine import generate_answer
from data.scheme_sources import SCHEME_SOURCES, CROP_TO_SCHEMES

st.set_page_config(
    page_title="Raitha Mitra AI",
    page_icon="🌾",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    [data-testid="stAppViewContainer"] { background: #f8faf8; }
    [data-testid="stSidebar"] { background: #ffffff; border-right: 1px solid #e0e0e0; }
    .app-header {
        background: linear-gradient(135deg, #1b5e20, #2e7d32, #43a047);
        padding: 1.5rem 2rem;
        border-radius: 12px;
        margin-bottom: 1rem;
        color: white;
    }
    .app-header h1 { margin: 0; font-size: 1.9rem; font-weight: 700; }
    .app-header p  { margin: 0.3rem 0 0; font-size: 0.95rem; opacity: 0.9; }
    .sample-btn button {
        background: #f1f8e9 !important;
        border: 1px solid #a5d6a7 !important;
        border-radius: 8px !important;
        color: #1b5e20 !important;
        font-size: 0.82rem !important;
        text-align: left !important;
    }
    .match-high { color: #2e7d32; font-weight: 600; font-size: 0.85rem; }
    .match-low  { color: #bf360c; font-weight: 600; font-size: 0.85rem; }
    .web-tag    { background: #fff8e1; border: 1px solid #ffa000; border-radius: 6px;
                  padding: 1px 7px; font-size: 0.78rem; color: #e65100; }
    .stChatMessage { border-radius: 10px !important; }
    h1, h2, h3 { color: #1b5e20; }
    .stSelectbox label, .stMultiSelect label, .stNumberInput label, .stRadio label
        { font-weight: 500; color: #2e2e2e; font-size: 0.88rem; }
</style>
""", unsafe_allow_html=True)

# ── Language state ────────────────────────────────────────────────────────────
if "language" not in st.session_state:
    st.session_state.language = "english"

lang = st.session_state.language
is_kn = lang == "kannada"

# ── UI text strings ───────────────────────────────────────────────────────────
UI = {
    "title":         ("🌾 Raitha Mitra AI",                  "🌾 ರೈತ ಮಿತ್ರ AI"),
    "subtitle":      ("AI Assistant for Karnataka Government schemes", "ಕರ್ನಾಟಕ ರೈತ ಯೋಜನೆ ಸಹಾಯಕ"),
    "profile":       ("Your Profile",                  "ನಿಮ್ಮ ವಿವರ"),
    "crop_label":    ("Crops you grow",                "ನೀವು ಬೆಳೆಯುವ ಬೆಳೆಗಳು"),
    "land_label":    ("Land size (acres)",             "ಭೂಮಿ (ಎಕರೆ)"),
    "community":     ("Community",                     "ಸಮುದಾಯ"),
    "ownership":     ("Land ownership",                "ಭೂ ಮಾಲೀಕತ್ವ"),
    "try_these":     ("Try these questions:",          "ಈ ಪ್ರಶ್ನೆಗಳನ್ನು ಪ್ರಯತ್ನಿಸಿ:"),
    "chat_title":    ("Ask about any Karnataka farming scheme", "ಯಾವುದೇ ಕರ್ನಾಟಕ ಕೃಷಿ ಯೋಜನೆ ಬಗ್ಗೆ ಕೇಳಿ"),
    "clear":         ("Clear chat",                    "ಚಾಟ್ ಅಳಿಸಿ"),
    "searching":     ("Searching schemes...",          "ಯೋಜನೆಗಳನ್ನು ಹುಡುಕುತ್ತಿದ್ದೇನೆ..."),
    "helplines":     ("Helplines",                     "ಸಹಾಯವಾಣಿ"),
    "schemes_db":    ("Schemes in Database",           "ಡೇಟಾಬೇಸ್‌ನಲ್ಲಿ ಯೋಜನೆಗಳು"),
    "sources":       ("Sources",                       "ಮೂಲಗಳು"),
    "footer":        ("Data from official Karnataka & Central Government portals. Always verify at your nearest Raitha Samparka Kendra (155333).",
                      "ಅಧಿಕೃತ ಕರ್ನಾಟಕ & ಕೇಂದ್ರ ಸರ್ಕಾರ ಪೋರ್ಟಲ್‌ಗಳಿಂದ ಮಾಹಿತಿ. ನಿಮ್ಮ ಹತ್ತಿರದ ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರದಲ್ಲಿ (155333) ಪರಿಶೀಲಿಸಿ."),
}

def t(key):
    return UI[key][1] if is_kn else UI[key][0]

# ── Header ────────────────────────────────────────────────────────────────────
col_h, col_lang = st.columns([5, 1])
with col_h:
    st.markdown(f"""
    <div class="app-header">
        <h1>{t('title')}</h1>
        <p>{t('subtitle')}</p>
    </div>
    """, unsafe_allow_html=True)
with col_lang:
    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("🇮🇳 ಕನ್ನಡ" if not is_kn else "🇬🇧 English", use_container_width=True):
        st.session_state.language = "kannada" if not is_kn else "english"
        st.rerun()

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown(f"### {t('profile')}")

    all_crops = sorted(CROP_TO_SCHEMES.keys())
    selected_crops = st.multiselect(
        t("crop_label"),
        options=all_crops + ["other"],
        default=[],
    )

    land_size = st.number_input(
        t("land_label"),
        min_value=0.0, max_value=500.0, value=2.0, step=0.5,
    )

    community_opts = {
        "General":   "general",
        "SC":        "sc_st",
        "ST":        "sc_st",
        "Minority":  "minority",
    } if not is_kn else {
        "ಸಾಮಾನ್ಯ":        "general",
        "ಪ.ಜಾತಿ (SC)":    "sc_st",
        "ಪ.ಪಂಗಡ (ST)":    "sc_st",
        "ಅಲ್ಪಸಂಖ್ಯಾತ":    "minority",
    }

    community_label = st.selectbox(t("community"), list(community_opts.keys()))
    community_val   = community_opts[community_label]

    ownership_opts = (
        ["Owned", "Leased", "Tenant"] if not is_kn
        else ["ಸ್ವಂತ", "ಗುತ್ತಿಗೆ", "ಗೇಣಿ"]
    )
    ownership = st.radio(t("ownership"), ownership_opts, horizontal=True)

    st.divider()
    st.markdown(f"#### {t('helplines')}")
    st.markdown("""
| | |
|--|--|
| Raitha Samparka Kendra | **155333** |
| Agriculture Helpline | **1800-180-1551** |
| PM-KISAN | **155261** |
| Crop Insurance | **1800-200-7710** |
| Coffee Board | **1800-425-3553** |
""")

    st.divider()
    st.markdown(f"#### {t('schemes_db')}")
    categories = sorted({s["category"] for s in SCHEME_SOURCES})
    for cat in categories:
        cat_schemes = [s for s in SCHEME_SOURCES if s["category"] == cat]
        with st.expander(f"{cat.replace('_',' ').title()} ({len(cat_schemes)})"):
            for s in cat_schemes:
                st.markdown(f"• **{s['scheme_name']}** — {s['full_name']}")

# ── Profile dict ──────────────────────────────────────────────────────────────
farmer_profile = {
    "state":           "karnataka",
    "crops":           selected_crops,
    "land_size_acres": land_size,
    "community":       community_val,
    "land_ownership":  ownership.split()[0].lower(),
    "language":        lang,
}

# ── Sample questions ──────────────────────────────────────────────────────────
SAMPLES_EN = [
    "I want to dig a bore well. What subsidies are available?",
    "What schemes are available for ragi farmers?",
    "I want to install drip irrigation for arecanut.",
    "My coffee plants are old. What help is there for replanting?",
    "I want to buy a tractor. I am a SC farmer.",
    "How do I apply for crop insurance for paddy?",
    "I want a farm pond to store rainwater. Any scheme?",
    "Solar pump subsidy — how to apply?",
]
SAMPLES_KN = [
    "ನನ್ನ ಜಮೀನಿನಲ್ಲಿ ಕೊಳವೆ ಬಾವಿ ತೋಡಲು ಸಬ್ಸಿಡಿ ಇದೆಯೇ?",
    "ರಾಗಿ ರೈತರಿಗೆ ಯಾವ ಯೋಜನೆ ಇದೆ?",
    "ಅಡಿಕೆ ಬೆಳೆಗೆ ಹನಿ ನೀರಾವರಿ ಸಬ್ಸಿಡಿ ಎಷ್ಟು?",
    "ಕಾಫಿ ಗಿಡಗಳು ಹಳೆಯದಾಗಿವೆ. ಮರು ನಾಟಿಗೆ ಸಹಾಯ ಇದೆಯೇ?",
    "SC ರೈತನಾಗಿದ್ದೇನೆ. ಟ್ರ್ಯಾಕ್ಟರ್ ಖರೀದಿಗೆ ಸಬ್ಸಿಡಿ ಬೇಕು.",
    "ಭತ್ತಕ್ಕೆ ಬೆಳೆ ವಿಮೆ ಹೇಗೆ ತೆಗೆದುಕೊಳ್ಳುವುದು?",
    "ಮಳೆ ನೀರು ಸಂಗ್ರಹಕ್ಕೆ ಕೃಷಿ ಹೊಂಡ ಯೋಜನೆ ಇದೆಯೇ?",
    "ಸೌರ ಪಂಪ್ ಸಬ್ಸಿಡಿ — ಹೇಗೆ ಅರ್ಜಿ ಸಲ್ಲಿಸಬೇಕು?",
]

samples = SAMPLES_KN if is_kn else SAMPLES_EN

# ── Chat area ─────────────────────────────────────────────────────────────────
c1, c2 = st.columns([5, 1])
with c1:
    st.markdown(f"#### {t('chat_title')}")
with c2:
    if st.button(t("clear"), use_container_width=True):
        st.session_state.messages = []
        st.rerun()

st.markdown(f"**{t('try_these')}**")
btn_cols = st.columns(4)
for i, q in enumerate(samples):
    with btn_cols[i % 4]:
        label = (q[:38] + "...") if len(q) > 38 else q
        if st.button(label, key=f"sq_{i}", use_container_width=True):
            st.session_state.pending_query = q

st.markdown("---")

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"], avatar="👨‍🌾" if msg["role"] == "user" else "🌾"):
        st.markdown(msg["content"])
        if msg.get("meta"):
            m = msg["meta"]
            mc1, mc2, mc3 = st.columns(3)
            with mc1:
                pct = int(m.get("confidence", 0) * 100)
                cls = "match-high" if pct >= 45 else "match-low"
                st.markdown(f"<span class='{cls}'>📊 {pct}% match</span>", unsafe_allow_html=True)
            with mc2:
                if m.get("used_web_fallback"):
                    st.markdown("<span class='web-tag'>🌐 Web searched</span>", unsafe_allow_html=True)
            with mc3:
                names = m.get("scheme_names", [])
                if names:
                    st.caption(", ".join(names[:3]))

# ── Chat input ────────────────────────────────────────────────────────────────
pending = st.session_state.pop("pending_query", None)
placeholder = "ಯಾವುದೇ ಕೃಷಿ ಯೋಜನೆ ಬಗ್ಗೆ ಕೇಳಿ..." if is_kn else "Ask about any farming scheme in Karnataka..."
query = st.chat_input(placeholder) or pending

if query:
    st.session_state.messages.append({"role": "user", "content": query})
    with st.chat_message("user", avatar="👨‍🌾"):
        st.markdown(query)

    with st.chat_message("assistant", avatar="🌾"):
        with st.spinner(t("searching")):
            result = generate_answer(query, farmer_profile)

        st.markdown(result["answer"])

        mc1, mc2, mc3 = st.columns(3)
        with mc1:
            pct = int(result["confidence"] * 100)
            cls = "match-high" if pct >= 45 else "match-low"
            st.markdown(f"<span class='{cls}'>📊 {pct}% match</span>", unsafe_allow_html=True)
        with mc2:
            if result["used_web_fallback"]:
                st.markdown("<span class='web-tag'>🌐 Web searched</span>", unsafe_allow_html=True)
        with mc3:
            if result["scheme_names"]:
                st.caption(", ".join(result["scheme_names"][:3]))

        if result.get("sources"):
            clean_sources = [s for s in result["sources"] if s]
            if clean_sources:
                with st.expander(t("sources")):
                    for s in clean_sources:
                        st.caption(s)

    st.session_state.messages.append({
        "role":    "assistant",
        "content": result["answer"],
        "meta": {
            "confidence":        result["confidence"],
            "used_web_fallback": result["used_web_fallback"],
            "scheme_names":      result["scheme_names"],
        },
    })

# ── Footer ────────────────────────────────────────────────────────────────────
st.divider()
st.markdown(f"""
<div style="text-align:center; color:#888; font-size:0.8rem; padding: 0.5rem;">
    🌾 Kisan Saathi &nbsp;·&nbsp; {t('footer')}
</div>
""", unsafe_allow_html=True)
