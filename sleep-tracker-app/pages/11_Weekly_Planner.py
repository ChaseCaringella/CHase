import datetime
import hmac
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st
from postgrest.exceptions import APIError
from streamlit.errors import StreamlitSecretNotFoundError
from supabase import create_client

from gamification import render_daily_score
from planner_features import (
    DEFAULT_WEEKLY_SCHEDULE,
    ORAL_HEALTH_ACTIONS,
    WORKOUT_OPTIONS,
    get_date_rows,
    get_week_dates,
)
from workout_tracker import SPLIT


DISPLAY_TIMEZONE = ZoneInfo("America/Los_Angeles")
MISSING_TABLE_CODES = {"42P01", "PGRST205"}
WEEKDAY_NAMES = (
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
)

st.set_page_config(page_title="Weekly Planner", page_icon="🗓️", layout="wide")
st.title("🗓️ Weekly Planner")
st.caption(
    "See your planned workout split and what is complete or still left across "
    "your daily trackers."
)

try:
    app_settings = st.secrets.get("app", {})
    supabase_settings = st.secrets.get("supabase", {})
except StreamlitSecretNotFoundError:
    st.error("Set the app password and Supabase credentials in Streamlit secrets first.")
    st.stop()

if not app_settings.get("password"):
    st.error("Set an app password in Streamlit secrets before using this private app.")
    st.stop()
if not supabase_settings.get("url") or not supabase_settings.get("key"):
    st.error("Add the Supabase URL and service-role key to Streamlit secrets first.")
    st.stop()

if not st.session_state.get("authenticated", False):
    with st.form("weekly_planner_login_form"):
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
today = datetime.datetime.now(DISPLAY_TIMEZONE).date()
selected_date = st.date_input("Choose a date in the week", value=today)
week_dates = get_week_dates(selected_date)
week_start = week_dates[0]
week_end = week_dates[-1]
st.caption(
    f"Week of {week_start.strftime('%B %-d')}–{week_end.strftime('%B %-d, %Y')}"
)

schedule = dict(DEFAULT_WEEKLY_SCHEDULE)
schedule_available = True
try:
    schedule_rows = (
        supabase.table("weekly_workout_schedule")
        .select("day_of_week, workout_day")
        .execute()
        .data
    )
    schedule.update(
        {int(row["day_of_week"]): row["workout_day"] for row in schedule_rows}
    )
except APIError as exc:
    if exc.code not in MISSING_TABLE_CODES:
        raise
    schedule_available = False

schedule_tab, week_tab = st.tabs(["Workout schedule", "Week at a glance"])
with schedule_tab:
    st.subheader("Weekly workout split")
    if not schedule_available:
        st.warning(
            "Run `supabase_migration_v12.sql` in the Supabase SQL Editor to "
            "save your schedule. The default split is shown for now."
        )
    else:
        st.caption(
            "Change any day to a different split or Rest. This schedule repeats "
            "each week."
        )
        with st.form("weekly_workout_schedule_form"):
            edited_schedule = {}
            for day_number, day_name in enumerate(WEEKDAY_NAMES):
                edited_schedule[day_number] = st.selectbox(
                    day_name,
                    WORKOUT_OPTIONS,
                    index=WORKOUT_OPTIONS.index(schedule[day_number]),
                    key=f"planner_schedule_{day_number}",
                )
            save_schedule = st.form_submit_button(
                "Save schedule",
                type="primary",
                use_container_width=True,
            )
        if save_schedule:
            supabase.table("weekly_workout_schedule").upsert(
                [
                    {"day_of_week": day_number, "workout_day": workout_day}
                    for day_number, workout_day in edited_schedule.items()
                ],
                on_conflict="day_of_week",
            ).execute()
            st.success("Weekly workout schedule saved.")
            st.rerun()


def fetch_week(table, columns, date_column):
    try:
        return (
            supabase.table(table)
            .select(columns)
            .gte(date_column, str(week_start))
            .lte(date_column, str(week_end))
            .limit(1000)
            .execute()
            .data
        )
    except APIError as exc:
        if exc.code in MISSING_TABLE_CODES:
            missing_sources.add(table)
            return None
        raise


def fetch_active(table, columns):
    try:
        return (
            supabase.table(table)
            .select(columns)
            .eq("active", True)
            .limit(500)
            .execute()
            .data
        )
    except APIError as exc:
        if exc.code in MISSING_TABLE_CODES:
            missing_sources.add(table)
            return None
        raise


missing_sources = set()
sleep_rows = fetch_week("sleep_logs", "log_date", "log_date")
gym_rows = fetch_week("gym_logs", "workout_date, day_type", "workout_date")
steps_rows = fetch_week("step_logs", "log_date, step_count", "log_date")
nutrition_rows = fetch_week(
    "nutrition_logs",
    "log_date, calories, protein_g, carbs_g, fat_g",
    "log_date",
)
skincare_rows = fetch_week(
    "skincare_logs",
    "routine_date, product_id, product_name, completed",
    "routine_date",
)
oral_health_rows = fetch_week(
    "oral_health_logs",
    "routine_date, action",
    "routine_date",
)
supplement_rows = fetch_week(
    "supplement_logs",
    "log_date, supplement_id, supplement_name, taken, dose",
    "log_date",
)
try:
    goals = (
        supabase.table("personal_goals")
        .select("id, title, target_date, completed_at")
        .limit(500)
        .execute()
        .data
    )
except APIError as exc:
    if exc.code not in MISSING_TABLE_CODES:
        raise
    missing_sources.add("personal_goals")
    goals = None

active_supplements = fetch_active(
    "supplements",
    "id, supplement_name, default_dose",
)
active_skincare_products = fetch_active(
    "skincare_products",
    "id, product_name, routine_period",
)

try:
    week_start_utc = datetime.datetime.combine(
        week_start, datetime.time.min, DISPLAY_TIMEZONE
    ).astimezone(datetime.timezone.utc)
    week_end_utc = datetime.datetime.combine(
        week_end + datetime.timedelta(days=1),
        datetime.time.min,
        DISPLAY_TIMEZONE,
    ).astimezone(datetime.timezone.utc)
    energy_rows = (
        supabase.table("energy_checkins")
        .select("recorded_at")
        .gte("recorded_at", week_start_utc.isoformat())
        .lt("recorded_at", week_end_utc.isoformat())
        .limit(1000)
        .execute()
        .data
    )
except APIError as exc:
    if exc.code not in MISSING_TABLE_CODES:
        raise
    missing_sources.add("energy_checkins")
    energy_rows = None

with week_tab:
    if missing_sources:
        readable = {
            "step_logs": "Steps",
            "nutrition_logs": "Nutrition",
            "supplements": "Supplements",
            "supplement_logs": "Supplement logs",
            "skincare_products": "Skincare",
            "skincare_logs": "Skincare logs",
            "oral_health_logs": "Dental Health",
            "energy_checkins": "Energy check-ins",
            "personal_goals": "Goals",
            "sleep_logs": "Sleep",
            "gym_logs": "Gym",
        }
        missing_labels = sorted({readable.get(table, table) for table in missing_sources})
        st.info(
            "Some tracker data is not connected yet: "
            + ", ".join(missing_labels)
            + ". Run the corresponding Supabase migrations to include it."
        )

    for day_number, date in enumerate(week_dates):
        day_name = WEEKDAY_NAMES[day_number]
        planned_workout = schedule[day_number]
        tasks = []

        day_sleep = get_date_rows(sleep_rows, "log_date", date)
        if sleep_rows is not None:
            tasks.append(("Sleep log", bool(day_sleep)))

        day_energy = []
        if energy_rows is not None:
            day_energy = [
                row
                for row in energy_rows
                if pd.to_datetime(row["recorded_at"], utc=True)
                .tz_convert(DISPLAY_TIMEZONE)
                .date()
                == date
            ]
            tasks.append(("Energy check-in", bool(day_energy)))

        if planned_workout != "Rest" and gym_rows is not None:
            day_workout = get_date_rows(gym_rows, "workout_date", date)
            actual_workouts = sorted(
                {row["day_type"] for row in day_workout if row.get("day_type")}
            )
            workout_label = f"Workout: {planned_workout}"
            if actual_workouts and planned_workout not in actual_workouts:
                workout_label += f" (logged: {', '.join(actual_workouts)})"
            tasks.append((workout_label, bool(day_workout)))

        if steps_rows is not None:
            day_steps = get_date_rows(steps_rows, "log_date", date)
            steps_done = bool(day_steps)
            steps_label = "Log steps"
            if day_steps:
                steps_label = f"Steps: {int(day_steps[0]['step_count']):,}"
            tasks.append((steps_label, steps_done))

        if nutrition_rows is not None:
            day_nutrition = get_date_rows(nutrition_rows, "log_date", date)
            tasks.append(("Log nutrition summary", bool(day_nutrition)))

        if active_supplements is not None and supplement_rows is not None:
            day_supplements = get_date_rows(supplement_rows, "log_date", date)
            logs_by_id = {
                row["supplement_id"]: row for row in day_supplements
            }
            for supplement in active_supplements:
                log = logs_by_id.get(supplement["id"])
                if log and log["taken"]:
                    label = f"Take {supplement['supplement_name']}"
                    if log.get("dose"):
                        label += f" · {log['dose']}"
                    tasks.append((label, True))
                elif log:
                    tasks.append(
                        (f"Take {supplement['supplement_name']}", False)
                    )
                else:
                    tasks.append(
                        (f"Log {supplement['supplement_name']}", False)
                    )

        if active_skincare_products is not None and skincare_rows is not None:
            day_skincare = get_date_rows(skincare_rows, "routine_date", date)
            skincare_by_id = {
                row["product_id"]: row
                for row in day_skincare
                if row.get("product_id") is not None
            }
            for product in active_skincare_products:
                log = skincare_by_id.get(product["id"])
                label = f"{product['routine_period']}: {product['product_name']}"
                tasks.append((label, bool(log and log["completed"])))

        if oral_health_rows is not None:
            day_oral_health = get_date_rows(
                oral_health_rows,
                "routine_date",
                date,
            )
            completed_actions = {row["action"] for row in day_oral_health}
            for action, label in ORAL_HEALTH_ACTIONS.items():
                tasks.append((label, action in completed_actions))

        if goals is not None:
            for goal in goals:
                target_date = goal.get("target_date")
                completed_at = goal.get("completed_at")
                target_text = str(target_date)[:10] if target_date else None
                completed_date = (
                    pd.to_datetime(completed_at, utc=True)
                    .tz_convert(DISPLAY_TIMEZONE)
                    .date()
                    .isoformat()
                    if completed_at
                    else None
                )
                if target_text == date.isoformat():
                    tasks.append(
                        (
                            f"Goal due: {goal['title']}",
                            bool(completed_at),
                        )
                    )
                elif completed_date == date.isoformat() and target_text != date.isoformat():
                    tasks.append((f"Completed goal: {goal['title']}", True))
                elif (
                    day_number == 0
                    and target_text
                    and target_text < week_start.isoformat()
                    and not completed_at
                ):
                    tasks.append((f"Overdue goal: {goal['title']}", False))

        done_count = sum(done for _, done in tasks)
        task_summary = (
            f"{done_count}/{len(tasks)} complete"
            if tasks
            else "No tracked tasks"
        )
        is_today = date == today
        header = (
            f"{day_name} · {date.strftime('%b %-d')}"
            f"{' · Today' if is_today else ''}"
            f" · {planned_workout} · {task_summary}"
        )
        with st.expander(header, expanded=is_today):
            if planned_workout != "Rest":
                st.markdown("**Planned exercises**")
                for exercise in SPLIT[planned_workout]:
                    st.markdown(f"- {exercise}")
            else:
                st.caption("Rest day")

            if tasks:
                st.markdown("**Daily checklist**")
                for label, done in tasks:
                    mark = "✅" if done else "⬜"
                    st.markdown(f"- {mark} {label}")
            else:
                st.caption("No tracker items are configured for this date.")
