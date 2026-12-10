import streamlit as st


sleep_coach_page = st.Page(
    "pages/1_Sleep_Coach.py",
    title="Sleep Coach",
    icon="🌙",
    default=True,
)
gym_tracker_page = st.Page(
    "pages/2_Gym_Tracker.py",
    title="Gym Tracker",
    icon="🏋️",
)
skincare_page = st.Page(
    "pages/3_Skincare.py",
    title="Skincare",
    icon="🧴",
)
wellness_bot_page = st.Page(
    "pages/4_Wellness_Bot.py",
    title="AI Wellness Bot",
    icon="🤖",
)

page = st.navigation(
    [sleep_coach_page, gym_tracker_page, skincare_page, wellness_bot_page]
)
page.run()
