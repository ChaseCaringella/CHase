import datetime
import hmac
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st
from postgrest.exceptions import APIError
from streamlit.errors import StreamlitSecretNotFoundError
from supabase import create_client

from gamification import get_streak_treasure, render_daily_score
from wellness_analytics import calculate_streak, screen_time_sleep_insight


st.set_page_config(page_title="Daily Overview", page_icon="📊", layout="wide")
st.title("📊 Daily Overview")
st.caption("A combined view of today's activity, goals, streaks, and associations.")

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
    with st.form("overview_login_form"):
        entered_password = st.text_input("App password", type="password")
        login_submitted = st.form_submit_button("Log in")
    if login_submitted:
        if hmac.compare_digest(entered_password, app_settings["password"]):
            st.session_state["authenticated"] = True
            st.rerun()
        st.error("Incorrect password.")
    st.stop()


@st.cache_resource
def get_supabase_client():
    return create_client(supabase_settings["url"], supabase_settings["key"])


supabase = get_supabase_client()
render_daily_score(supabase)
display_timezone = ZoneInfo("America/Los_Angeles")
today = datetime.datetime.now(display_timezone).date()

goal_tab, overview_tab = st.tabs(["Goals", "Today's Overview"])

def fetch(table, columns, order=None):
    try:
        query = supabase.table(table).select(columns)
        if order:
            query = query.order(order, desc=True)
        return query.limit(500).execute().data
    except APIError as exc:
        if exc.code in {"42P01", "PGRST205"}:
            return None
        raise


with goal_tab:
    st.subheader("Personal goals")
    goal_keys = {
        "sleep_hours": "Sleep target (hours)",
        "gym_days_week": "Gym days per week",
        "skincare_products": "Skincare products completed per day",
    }

    saved_goals = fetch("app_goals", "goal_key, goal_value")
    saved_values = {
        row["goal_key"]: float(row["goal_value"])
        for row in (saved_goals or [])
        if row.get("goal_key")
    }

    with st.form("goal_settings"):
        sleep_goal = st.number_input(
            goal_keys["sleep_hours"],
            7.0,
            12.0,
            float(saved_values.get("sleep_hours", 8.0)),
            0.5,
        )
        gym_goal = st.number_input(
            goal_keys["gym_days_week"],
            0,
            7,
            int(saved_values.get("gym_days_week", 4)),
            1,
        )
        skincare_goal = st.number_input(
            goal_keys["skincare_products"],
            0,
            30,
            int(saved_values.get("skincare_products", 2)),
            1,
        )
        steps_goal = st.number_input(
            "Daily steps target",
            0,
            100000,
            int(saved_values.get("steps_per_day", 10000)),
            500,
        )
        saved = st.form_submit_button("Save goals", use_container_width=True)

    if saved:
        goal_rows = [
            {"goal_key": "sleep_hours", "goal_value": float(sleep_goal)},
            {"goal_key": "gym_days_week", "goal_value": int(gym_goal)},
            {"goal_key": "skincare_products", "goal_value": int(skincare_goal)},
            {"goal_key": "steps_per_day", "goal_value": int(steps_goal)},
        ]
        try:
            supabase.table("app_goals").upsert(goal_rows, on_conflict="goal_key").execute()
            st.success("Goals saved.")
            st.rerun()
        except APIError as exc:
            if exc.code in {"42P01", "PGRST205"}:
                st.error("Run supabase_migration_v6.sql in Supabase, then refresh.")
            else:
                raise

with overview_tab:
    sleep_rows = fetch(
        "sleep_logs",
        "log_date, bedtime, wake_time, latency_mins, wake_after_sleep_mins, "
        "sleep_score, screen_time_mins",
        "log_date",
    )
    gym_rows = fetch("gym_logs", "workout_date, exercise", "workout_date")
    energy_rows = fetch("energy_checkins", "recorded_at, energy_level", "recorded_at")
    skincare_rows = fetch(
        "skincare_logs",
        "routine_date, routine_period, completed",
        "routine_date",
    )
    step_rows = fetch("step_logs", "log_date, step_count", "log_date")
    supplement_rows = fetch(
        "supplement_logs",
        "log_date, supplement_name, taken",
        "log_date",
    )
    nutrition_rows = fetch(
        "nutrition_logs",
        "log_date, calories, protein_g, carbs_g, fat_g",
        "log_date",
    )
    oral_health_rows = fetch(
        "oral_health_logs",
        "routine_date, action",
        "routine_date",
    )

    saved_goals = fetch("app_goals", "goal_key, goal_value")
    saved_values = {
        row["goal_key"]: float(row["goal_value"])
        for row in (saved_goals or [])
        if row.get("goal_key")
    }
    sleep_goal = saved_values.get("sleep_hours", 8.0)
    gym_goal = int(saved_values.get("gym_days_week", 4))
    skincare_goal = int(saved_values.get("skincare_products", 2))
    steps_goal = int(saved_values.get("steps_per_day", 10000))

    latest_sleep = (sleep_rows or [])[0] if sleep_rows else None
    if latest_sleep:
        st.metric("Latest sleep score", f"{latest_sleep['sleep_score']}/100")
    else:
        st.metric("Latest sleep score", "—")

    today_sleep = (
        [row for row in (sleep_rows or []) if str(row["log_date"])[:10] == str(today)]
    )
    today_gym = (
        [row for row in (gym_rows or []) if str(row["workout_date"])[:10] == str(today)]
    )
    today_skincare = (
        [
            row
            for row in (skincare_rows or [])
            if str(row["routine_date"])[:10] == str(today)
        ]
        if skincare_rows
        else []
    )
    today_steps = (
        [
            row
            for row in (step_rows or [])
            if str(row["log_date"])[:10] == str(today)
        ]
        if step_rows
        else []
    )
    today_supplements = [
        row
        for row in (supplement_rows or [])
        if str(row["log_date"])[:10] == str(today)
    ]
    today_nutrition = [
        row
        for row in (nutrition_rows or [])
        if str(row["log_date"])[:10] == str(today)
    ]

    m1, m2, m3, m4, m5 = st.columns(5)
    sleep_duration = 0.0
    if today_sleep:
        row = today_sleep[-1]
        bedtime = datetime.datetime.strptime(row["bedtime"], "%H:%M")
        wake_time = datetime.datetime.strptime(row["wake_time"], "%H:%M")
        if wake_time < bedtime:
            wake_time += datetime.timedelta(days=1)
        time_in_bed = (wake_time - bedtime).total_seconds() / 60
        sleep_duration = max(
            0.0,
            (
                time_in_bed
                - float(row["latency_mins"])
                - float(row["wake_after_sleep_mins"])
            )
            / 60,
        )
    m1.metric(
        "Sleep",
        f"{sleep_duration:.1f}h" if today_sleep else "Not yet",
        (
            f"{sleep_duration - sleep_goal:+.1f}h vs goal"
            if today_sleep
            else f"Goal: {sleep_goal:g}h"
        ),
    )

    workout_done = bool(today_gym)
    week_start = today - datetime.timedelta(days=today.weekday())
    week_workouts = {
        str(row["workout_date"])[:10]
        for row in (gym_rows or [])
        if week_start
        <= datetime.date.fromisoformat(str(row["workout_date"])[:10])
        <= today
    }
    m2.metric(
        "Gym",
        "Logged" if workout_done else "Not yet",
        f"{len(week_workouts)} / {gym_goal} this week",
    )

    completed_skincare = sum(1 for row in today_skincare if row["completed"])
    m3.metric(
        "Skincare",
        f"{completed_skincare} completed",
        f"Goal: {skincare_goal} products",
    )

    today_energy = []
    for row in energy_rows or []:
        recorded_at = pd.to_datetime(row["recorded_at"], utc=True)
        if recorded_at.tz_convert(display_timezone).date() == today:
            today_energy.append(row)
    m4.metric(
        "Energy",
        f"{today_energy[0]['energy_level']}/100" if today_energy else "—",
        f"{len(today_energy)} check-in(s)",
    )
    if step_rows is None:
        m5.metric("Steps", "Not set up")
    elif today_steps:
        step_count = int(today_steps[0]["step_count"])
        m5.metric(
            "Steps",
            f"{step_count:,}",
            f"{step_count - steps_goal:+,} vs {steps_goal:,} goal",
        )
    else:
        m5.metric("Steps", "Not logged", f"Goal: {steps_goal:,}")
    if step_rows is None:
        st.caption("Steps appears here after you run `supabase_migration_v9.sql`.")

    st.divider()
    st.subheader("Nutrition")
    if nutrition_rows is None:
        st.caption(
            "Nutrition appears here after you run `supabase_migration_v10.sql`."
        )
    elif today_nutrition:
        nutrition = today_nutrition[0]
        n1, n2, n3, n4 = st.columns(4)
        n1.metric("Calories", f"{float(nutrition['calories']):,.0f} kcal")
        n2.metric("Protein", f"{float(nutrition['protein_g']):g} g")
        n3.metric("Carbs", f"{float(nutrition['carbs_g']):g} g")
        n4.metric("Fat", f"{float(nutrition['fat_g']):g} g")
    else:
        st.info("No nutrition summary saved for today yet.")

    if supplement_rows is None:
        st.caption(
            "Supplements appear here after you run `supabase_migration_v10.sql`."
        )
    elif today_supplements:
        taken_supplements = sum(
            1 for row in today_supplements if row["taken"]
        )
        st.metric(
            "Supplements taken",
            f"{taken_supplements}/{len(today_supplements)}",
        )
    else:
        st.caption("No supplement checklist saved for today yet.")

    if oral_health_rows is None:
        st.caption(
            "Dental Health appears here after you run `supabase_migration_v7.sql`."
        )
    else:
        today_oral_actions = {
            row["action"]
            for row in oral_health_rows
            if str(row["routine_date"])[:10] == str(today)
        }
        with st.container(border=True):
            st.subheader("Dental health")
            st.metric("Habits logged today", f"{len(today_oral_actions)}/3")
            st.caption(
                "Morning brush · evening brush · clean between teeth. "
                "Check in from the Dental Health page."
            )

    st.divider()
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Streaks")
        sleep_dates = [row["log_date"] for row in (sleep_rows or [])]
        gym_dates = [row["workout_date"] for row in (gym_rows or [])]
        sleep_streak = calculate_streak(sleep_dates, today)
        gym_streak = calculate_streak(gym_dates, today)
        st.metric(
            "Sleep logging streak",
            f"{sleep_streak} days",
        )
        st.metric(
            "Gym workout streak",
            f"{gym_streak} days",
        )
        skincare_by_date = {}
        for row in (skincare_rows or []):
            date = str(row["routine_date"])[:10]
            skincare_by_date[date] = skincare_by_date.get(date, 0) + int(
                bool(row["completed"])
            )
        skincare_streak_dates = [
            date
            for date, count in skincare_by_date.items()
            if skincare_goal > 0 and count >= skincare_goal
        ]
        skincare_streak = calculate_streak(skincare_streak_dates, today)
        st.metric(
            "Skincare goal streak",
            f"{skincare_streak} days",
        )
        treasure_tracker = get_streak_treasure(
            {
                "Sleep logging": sleep_streak,
                "Gym workout": gym_streak,
                "Skincare goal": skincare_streak,
            }
        )
        if treasure_tracker:
            st.success(
                f"🏴‍☠️ Rare Treasure unlocked · 7-day {treasure_tracker.lower()} streak!"
            )

    with c2:
        st.subheader("Pattern watch")
        insight = screen_time_sleep_insight(sleep_rows or [])
        if insight:
            st.info(insight["text"])
        else:
            st.caption(
                "Not enough balanced sleep records yet. At least three nights "
                "below 60 screen minutes and three nights at 60+ are needed."
            )
