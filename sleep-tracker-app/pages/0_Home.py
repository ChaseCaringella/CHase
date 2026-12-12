import hmac
import sys
from pathlib import Path

import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError
from supabase import create_client


APP_DIRECTORY = str(Path(__file__).resolve().parents[1])
if APP_DIRECTORY not in sys.path:
    sys.path.insert(0, APP_DIRECTORY)

from gamification import render_daily_score


st.set_page_config(page_title="Home", page_icon="🌊", layout="wide")
st.markdown(
    """
    <style>
    .stApp {
        background:
            radial-gradient(ellipse at 82% 4%, rgba(19, 108, 139, .18), transparent 34%),
            linear-gradient(180deg, #071a2b 0%, #061522 100%);
    }
    .block-container { padding-top: 2rem; padding-bottom: 4rem; }
    .dive-hero {
        position: relative;
        overflow: hidden;
        min-height: 270px;
        padding: 2.8rem 3rem;
        border: 1px solid rgba(106, 220, 237, .2);
        border-radius: 28px;
        background:
            radial-gradient(circle at 85% 22%, rgba(85, 226, 230, .17), transparent 25%),
            radial-gradient(circle at 72% 112%, rgba(19, 105, 139, .7), transparent 42%),
            linear-gradient(120deg, #0b2a40 0%, #0a4057 54%, #0d344a 100%);
        box-shadow: 0 24px 70px rgba(0, 0, 0, .22);
    }
    .dive-hero:after {
        content: "";
        position: absolute;
        width: 310px;
        height: 310px;
        right: 4%;
        top: 50%;
        transform: translateY(-42%);
        border: 1px solid rgba(137, 236, 241, .14);
        border-radius: 50%;
        box-shadow: 0 0 0 28px rgba(137, 236, 241, .035),
                    0 0 0 58px rgba(137, 236, 241, .025),
                    inset 0 0 48px rgba(137, 236, 241, .08);
        pointer-events: none;
    }
    .dive-hero > *:not(.dive-waves) { position: relative; z-index: 1; }
    .dive-waves {
        position: absolute;
        z-index: 0;
        right: 0;
        bottom: 0;
        left: 0;
        height: 104px;
        overflow: hidden;
        pointer-events: none;
    }
    .wave-layer {
        position: absolute;
        left: 0;
        bottom: -1px;
        width: 200%;
        height: 100%;
        animation: wave-travel 18s linear infinite;
    }
    .wave-back {
        bottom: 8px;
        opacity: .68;
        animation-duration: 25s;
        animation-direction: reverse;
    }
    .wave-front { opacity: .82; }
    .dive-hero:hover .wave-front { animation-duration: 5s; }
    .dive-hero:hover .wave-back { animation-duration: 7s; }
    @keyframes wave-travel {
        from { transform: translateX(0); }
        to { transform: translateX(-50%); }
    }
    @media (prefers-reduced-motion: reduce) {
        .wave-layer,
        .dive-hero:hover .wave-front,
        .dive-hero:hover .wave-back { animation: none; }
    }
    .hero-kicker {
        margin: 0 0 .9rem;
        color: #8be4e6;
        font-size: .75rem;
        font-weight: 700;
        letter-spacing: .19em;
        text-transform: uppercase;
    }
    .hero-title {
        max-width: 700px;
        margin: 0;
        color: #f0fbff;
        font-size: clamp(2.5rem, 5vw, 4.3rem);
        font-weight: 750;
        letter-spacing: -.055em;
        line-height: 1.02;
    }
    .hero-copy {
        max-width: 540px;
        margin: 1rem 0 0;
        color: #c1e1ea;
        font-size: 1.05rem;
        line-height: 1.65;
    }
    .section-eyebrow {
        margin: .4rem 0 .45rem;
        color: #72d6dd;
        font-size: .72rem;
        font-weight: 700;
        letter-spacing: .16em;
        text-transform: uppercase;
    }
    .section-heading {
        margin: 0;
        color: #eaf8fc;
        font-size: 1.55rem;
        font-weight: 650;
        letter-spacing: -.03em;
    }
    .tracker-card {
        min-height: 174px;
        padding: 1.35rem 1.4rem;
        border: 1px solid rgba(130, 195, 216, .14);
        border-radius: 20px;
        background: linear-gradient(145deg, rgba(15, 49, 70, .92), rgba(9, 33, 50, .92));
        transition: border-color .2s ease, transform .2s ease;
    }
    .tracker-icon { font-size: 1.4rem; }
    .tracker-title {
        margin: .8rem 0 .35rem;
        color: #e9f8fc;
        font-size: 1.04rem;
        font-weight: 650;
    }
    .tracker-copy {
        margin: 0;
        color: #a9c8d3;
        font-size: .87rem;
        line-height: 1.5;
    }
    .stButton > button {
        border-radius: 12px;
        font-weight: 650;
    }
    a[data-testid="stPageLink-NavLink"] {
        margin-top: .25rem;
        padding: .55rem .85rem;
        border: 1px solid rgba(112, 218, 228, .15);
        border-radius: 12px;
        background: rgba(11, 42, 64, .55);
        color: #b8e4ed;
        font-weight: 650;
        transition: border-color .2s ease, background .2s ease;
    }
    a[data-testid="stPageLink-NavLink"]:hover {
        border-color: rgba(112, 218, 228, .42);
        background: rgba(18, 68, 89, .78);
        color: #f0fbff;
    }
    div[data-testid="stForm"] {
        max-width: 520px;
        padding: 1.5rem;
        border: 1px solid rgba(130, 195, 216, .16);
        border-radius: 20px;
        background: rgba(9, 33, 50, .8);
    }
    @media (max-width: 700px) {
        .dive-hero { min-height: 240px; padding: 2rem 1.5rem; border-radius: 22px; }
        .dive-hero:after { right: -34%; opacity: .7; }
        .hero-copy { max-width: 94%; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <section class="dive-hero">
      <p class="hero-kicker">Your personal deep-sea quest</p>
      <h1 class="hero-title">A little progress.<br> A deeper dive.</h1>
      <p class="hero-copy">
        Make your everyday wellness habits feel like an expedition.
        Check in, collect your points, and see how far your consistency can take you.
      </p>
      <div class="dive-waves" aria-hidden="true">
        <svg class="wave-layer wave-back" viewBox="0 0 1200 104" preserveAspectRatio="none">
          <path fill="#55c9d6" d="M0 58 C75 18 225 18 300 58 C375 98 525 98 600 58 C675 18 825 18 900 58 C975 98 1125 98 1200 58 L1200 104 L0 104 Z"/>
        </svg>
        <svg class="wave-layer wave-front" viewBox="0 0 1200 104" preserveAspectRatio="none">
          <path fill="#68e0df" d="M0 50 C75 8 225 8 300 50 C375 92 525 92 600 50 C675 8 825 8 900 50 C975 92 1125 92 1200 50 L1200 104 L0 104 Z"/>
        </svg>
      </div>
    </section>
    """,
    unsafe_allow_html=True,
)

st.write("")
try:
    app_settings = st.secrets.get("app", {})
    supabase_settings = st.secrets.get("supabase", {})
except StreamlitSecretNotFoundError:
    st.error("Set up the app password and Supabase credentials in Streamlit secrets first.")
    st.stop()

if not app_settings.get("password"):
    st.error("Set an app password in Streamlit secrets before using this private app.")
    st.stop()
if not supabase_settings.get("url") or not supabase_settings.get("key"):
    st.error("Add the Supabase URL and service-role key to Streamlit secrets first.")
    st.stop()

if not st.session_state.get("authenticated", False):
    st.markdown(
        '<p class="section-eyebrow">Welcome aboard</p>'
        '<h2 class="section-heading">Unlock your dive</h2>',
        unsafe_allow_html=True,
    )
    with st.form("home_login_form"):
        entered_password = st.text_input("App password", type="password")
        login_submitted = st.form_submit_button("Log in", width="stretch")
    if login_submitted:
        if hmac.compare_digest(entered_password, app_settings["password"]):
            st.session_state["authenticated"] = True
            st.rerun()
        st.error("Incorrect password.")
    st.stop()


@st.cache_resource
def get_supabase_client(url, key):
    return create_client(url, key)


supabase = get_supabase_client(supabase_settings["url"], supabase_settings["key"])

st.markdown(
    '<p class="section-eyebrow">Today\'s expedition</p>',
    unsafe_allow_html=True,
)
render_daily_score(supabase)

st.write("")
st.markdown(
    '<p class="section-eyebrow">Choose your next checkpoint</p>'
    '<h2 class="section-heading">Explore your trackers</h2>',
    unsafe_allow_html=True,
)
trackers = [
    (
        "🌙", "Sleep Coach", "Log last night and follow your sleep trends.",
        "pages/1_Sleep_Coach.py",
    ),
    (
        "🏋️", "Gym Tracker", "Record a workout and build your strength history.",
        "pages/2_Gym_Tracker.py",
    ),
    (
        "🧴", "Skincare", "Keep your morning and evening routines on track.",
        "pages/3_Skincare.py",
    ),
    (
        "🤖", "AI Wellness Bot", "Ask thoughtful questions about your tracker data.",
        "pages/4_Wellness_Bot.py",
    ),
    (
        "📊", "Daily Overview", "See your habits, streaks, and recent progress.",
        "pages/5_Daily_Overview.py",
    ),
    (
        "🦷", "Dental Health", "Check off your brushing and between-teeth routine.",
        "pages/6_Oral_Health.py",
    ),
    (
        "👟", "Steps", "Check in on your movement and daily step goal.",
        "pages/7_Steps.py",
    ),
    (
        "💊", "Supplements", "Log today's supplements and keep your list handy.",
        "pages/8_Supplements.py",
    ),
    (
        "🥗", "Nutrition", "Keep a simple eye on your daily nutrition.",
        "pages/9_Nutrition.py",
    ),
    (
        "🎯", "Goals", "Set intentions and celebrate the milestones.",
        "pages/10_Goals.py",
    ),
    (
        "🗓️", "Weekly Planner", "See your weekly workouts and habit checkpoints.",
        "pages/11_Weekly_Planner.py",
    ),
]

for row_start in range(0, len(trackers), 3):
    columns = st.columns(3, gap="medium")
    for column, (icon, title, description, page_path) in zip(
        columns, trackers[row_start : row_start + 3]
    ):
        with column:
            st.markdown(
                f"""
                <article class="tracker-card">
                  <span class="tracker-icon">{icon}</span>
                  <h3 class="tracker-title">{title}</h3>
                  <p class="tracker-copy">{description}</p>
                </article>
                """,
                unsafe_allow_html=True,
            )
            st.page_link(page_path, label=f"Open {title}", icon=icon, width="stretch")

st.caption(
    "Every checkpoint counts. Your dive score celebrates consistency - "
    "it's a playful progress marker, not a health assessment."
)
