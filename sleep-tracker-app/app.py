import sys
from pathlib import Path

import streamlit as st


APP_DIRECTORY = str(Path(__file__).resolve().parent)
if APP_DIRECTORY not in sys.path:
    sys.path.insert(0, APP_DIRECTORY)


home_page = st.Page(
    "pages/0_Home.py",
    title="Home",
    icon="🌊",
    default=True,
)
sleep_coach_page = st.Page(
    "pages/1_Sleep_Coach.py",
    title="Sleep Coach",
    icon="🌙",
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
daily_overview_page = st.Page(
    "pages/5_Daily_Overview.py",
    title="Daily Overview",
    icon="📊",
)
steps_page = st.Page(
    "pages/7_Steps.py",
    title="Steps",
    icon="👟",
)
supplements_page = st.Page(
    "pages/8_Supplements.py",
    title="Supplements",
    icon="💊",
)
nutrition_page = st.Page(
    "pages/9_Nutrition.py",
    title="Nutrition",
    icon="🥗",
)
goals_page = st.Page(
    "pages/10_Goals.py",
    title="Goals",
    icon="🎯",
)
weekly_planner_page = st.Page(
    "pages/11_Weekly_Planner.py",
    title="Weekly Planner",
    icon="🗓️",
)
oral_health_page = st.Page(
    "pages/6_Oral_Health.py",
    title="Dental Health",
    icon="🦷",
)

page = st.navigation(
    {
        "Overview": [
            home_page,
            daily_overview_page,
        ],
        "Plan": [
            weekly_planner_page,
            goals_page,
        ],
        "Trackers": [
            sleep_coach_page,
            gym_tracker_page,
            steps_page,
            nutrition_page,
            supplements_page,
            skincare_page,
            oral_health_page,
        ],
        "Insights": [
            wellness_bot_page,
        ],
    }
)
page.run()
