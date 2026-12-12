import datetime
import hmac
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st
from postgrest.exceptions import APIError
from streamlit.errors import StreamlitSecretNotFoundError
from supabase import create_client

from gamification import render_daily_score
from oral_health import (
    ORAL_HEALTH_ACTIONS,
    calculate_oral_health_progress,
    get_due_actions,
)


DISPLAY_TIMEZONE = ZoneInfo("America/Los_Angeles")
INTERDENTAL_METHODS = [
    "Floss",
    "Floss picks",
    "Interdental brush",
    "Water flosser",
    "Other",
]
MISSING_TABLE_CODES = {"42P01", "PGRST205"}
DEFAULT_PREFERENCES = {
    "morning_brush_reminder_enabled": True,
    "evening_brush_reminder_enabled": True,
    "interdental_cleaning_reminder_enabled": True,
    "morning_reminder_time": "08:00:00",
    "evening_reminder_time": "21:00:00",
    "interdental_reminder_time": "20:30:00",
    "interdental_method": "Floss",
    "morning_cue": "After getting ready",
    "evening_cue": "Before getting into bed",
    "interdental_cue": "Keep supplies by your toothbrush",
}

st.set_page_config(page_title="Dental Health", page_icon="🦷", layout="centered")
st.title("🦷 Dental Health")
st.caption(
    "Small, repeatable habits: brush twice daily for two minutes and clean "
    "between your teeth daily. Follow your dentist's personalized advice."
)

try:
    app_settings = st.secrets.get("app", {})
    supabase_settings = st.secrets.get("supabase", {})
except StreamlitSecretNotFoundError:
    st.error(
        "Set the app password and Supabase credentials in Streamlit secrets first."
    )
    st.stop()

if not app_settings.get("password"):
    st.error(
        "Set an app password in Streamlit secrets before using this private tracker."
    )
    st.stop()
if not supabase_settings.get("url") or not supabase_settings.get("key"):
    st.error("Add the Supabase URL and service-role key to Streamlit secrets first.")
    st.stop()

if not st.session_state.get("authenticated", False):
    with st.form("oral_health_login_form"):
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
now = datetime.datetime.now(DISPLAY_TIMEZONE)
today = now.date()

try:
    logs = (
        supabase.table("oral_health_logs")
        .select("id, routine_date, action, completed_at, interdental_method")
        .order("routine_date", desc=True)
        .limit(500)
        .execute()
        .data
    )
    saved_preferences = (
        supabase.table("oral_health_preferences")
        .select(
            "morning_brush_reminder_enabled, evening_brush_reminder_enabled, "
            "interdental_cleaning_reminder_enabled, morning_reminder_time, "
            "evening_reminder_time, "
            "interdental_reminder_time, interdental_method, morning_cue, "
            "evening_cue, interdental_cue"
        )
        .eq("id", 1)
        .execute()
        .data
    )
except APIError as exc:
    if exc.code not in MISSING_TABLE_CODES:
        raise
    st.error(
        "Dental Health storage is not set up yet. Run "
        "`supabase_migration_v7.sql` in the Supabase SQL Editor, then refresh."
    )
    st.stop()

preferences = {
    **DEFAULT_PREFERENCES,
    **(saved_preferences[0] if saved_preferences else {}),
}
today_logs = [
    row for row in logs if str(row["routine_date"])[:10] == str(today)
]
completed_actions = {row["action"] for row in today_logs}

today_tab, progress_tab, preferences_tab = st.tabs(
    ["Today", "Progress", "Reminders & cues"]
)


@st.fragment(run_every="60s")
def show_due_reminders():
    current_time = datetime.datetime.now(DISPLAY_TIMEZONE)
    current_date = current_time.date()
    current_actions = {
        row["action"]
        for row in logs
        if str(row["routine_date"])[:10] == str(current_date)
    }
    due_actions = get_due_actions(preferences, current_actions, current_time)
    if not due_actions:
        st.caption(
            "In-app reminders check once a minute while this page is open. "
            "They cannot notify you while it is closed."
        )
        return

    cue_keys = {
        "morning_brush": "morning_cue",
        "evening_brush": "evening_cue",
        "interdental_cleaning": "interdental_cue",
    }
    for action in due_actions:
        st.info(
            f"Whenever you're ready: **{ORAL_HEALTH_ACTIONS[action]}**. "
            f"Your cue: {preferences[cue_keys[action]]}."
        )


with today_tab:
    st.caption(
        "Log the habit with one tap. Missed check-ins are just information, "
        "not a failed streak."
    )
    show_due_reminders()

    method = st.selectbox(
        "Between-teeth cleaning method",
        INTERDENTAL_METHODS,
        index=INTERDENTAL_METHODS.index(preferences["interdental_method"]),
    )
    action_columns = st.columns(3)
    action_cues = {
        "morning_brush": preferences["morning_cue"],
        "evening_brush": preferences["evening_cue"],
        "interdental_cleaning": preferences["interdental_cue"],
    }

    for column, action in zip(action_columns, ORAL_HEALTH_ACTIONS):
        label = ORAL_HEALTH_ACTIONS[action]
        is_complete = action in completed_actions
        column.markdown(f"**{label}**")
        column.caption(action_cues[action] or "Choose a cue in Reminders & cues.")
        button_label = (
            f"Undo {label.lower()}" if is_complete else f"Log {label.lower()}"
        )
        if column.button(
            button_label,
            key=f"oral_health_action_{action}",
            type="primary" if not is_complete else "secondary",
            width="stretch",
        ):
            if is_complete:
                (
                    supabase.table("oral_health_logs")
                    .delete()
                    .eq("routine_date", str(today))
                    .eq("action", action)
                    .execute()
                )
            else:
                entry = {
                    "routine_date": str(today),
                    "action": action,
                    "completed_at": now.isoformat(),
                    "interdental_method": (
                        method if action == "interdental_cleaning" else None
                    ),
                }
                (
                    supabase.table("oral_health_logs")
                    .upsert(entry, on_conflict="routine_date,action")
                    .execute()
                )
            st.rerun()

    with st.expander("Optional two-minute brushing timer"):
        st.html(
            """
            <div style="font: 16px system-ui; display: flex; gap: 16px; align-items: center;">
              <button id="start" type="button" style="padding: 10px 16px; cursor: pointer;">
                Start timer
              </button>
              <span id="time" role="timer" aria-live="polite">2:00</span>
            </div>
            <script>
              const start = document.getElementById("start");
              const display = document.getElementById("time");
              let interval;
              start.addEventListener("click", () => {
                clearInterval(interval);
                let remaining = 120;
                start.disabled = true;
                const update = () => {
                  display.textContent =
                    `${Math.floor(remaining / 60)}:${String(remaining % 60).padStart(2, "0")}`;
                  if (remaining <= 0) {
                    clearInterval(interval);
                    start.disabled = false;
                    display.textContent = "Done";
                    return;
                  }
                  remaining -= 1;
                };
                update();
                interval = setInterval(update, 1000);
              });
            </script>
            """,
            unsafe_allow_javascript=True,
        )

    if today_logs:
        st.caption(
            "Logged today: "
            + ", ".join(ORAL_HEALTH_ACTIONS[action] for action in completed_actions)
        )
    else:
        st.caption("Nothing logged yet today. Start with whichever action feels easiest.")

with progress_tab:
    st.subheader("Weekly progress")
    week_progress = calculate_oral_health_progress(logs, today, 7)
    week_columns = st.columns(3)
    for column, action in zip(week_columns, ORAL_HEALTH_ACTIONS):
        count = week_progress["action_counts"][action]
        column.metric(ORAL_HEALTH_ACTIONS[action], f"{count}/7 days")

    st.subheader("Last 30 days")
    month_progress = calculate_oral_health_progress(logs, today, 30)
    month_columns = st.columns(3)
    for column, action in zip(month_columns, ORAL_HEALTH_ACTIONS):
        count = month_progress["action_counts"][action]
        column.metric(ORAL_HEALTH_ACTIONS[action], f"{count}/30 days")

    daily_progress = pd.DataFrame(month_progress["daily"]).rename(
        columns={"date": "Date", "completed": "Habits logged"}
    )
    st.bar_chart(daily_progress.set_index("Date"), y="Habits logged")
    st.caption(
        "These are habit check-ins, not a measure of dental health. Consistency "
        "can improve over time without needing a perfect streak."
    )

    if logs:
        history = pd.DataFrame(logs)
        history["Date"] = pd.to_datetime(history["routine_date"]).dt.date
        history["Action"] = history["action"].map(ORAL_HEALTH_ACTIONS)
        history["Logged at"] = pd.to_datetime(
            history["completed_at"], utc=True
        ).dt.tz_convert(DISPLAY_TIMEZONE)
        st.subheader("Recent check-ins")
        st.dataframe(
            history[["Date", "Action", "Logged at", "interdental_method"]]
            .rename(columns={"interdental_method": "Method"})
            .head(30),
            width="stretch",
            hide_index=True,
        )
        st.download_button(
            "Download dental health log CSV",
            data=history.to_csv(index=False),
            file_name="dental_health_logs.csv",
            mime="text/csv",
        )
    else:
        st.info("Your progress will appear after your first check-in.")

with preferences_tab:
    st.subheader("Choose your reminders and cues")
    st.caption(
        "Times use Pacific time. Prompts are shown when you open this page "
        "after the selected time; no push notifications are sent."
    )
    with st.form("oral_health_preferences_form"):
        reminder_columns = st.columns(3)
        morning_enabled = reminder_columns[0].checkbox(
            "Remind me to brush in the morning",
            value=preferences["morning_brush_reminder_enabled"],
        )
        morning_time = reminder_columns[0].time_input(
            "Morning reminder time",
            datetime.time.fromisoformat(preferences["morning_reminder_time"]),
            disabled=not morning_enabled,
        )
        evening_enabled = reminder_columns[1].checkbox(
            "Remind me to brush in the evening",
            value=preferences["evening_brush_reminder_enabled"],
        )
        evening_time = reminder_columns[1].time_input(
            "Evening reminder time",
            datetime.time.fromisoformat(preferences["evening_reminder_time"]),
            disabled=not evening_enabled,
        )
        interdental_enabled = reminder_columns[2].checkbox(
            "Remind me to clean between teeth",
            value=preferences["interdental_cleaning_reminder_enabled"],
        )
        interdental_time = reminder_columns[2].time_input(
            "Between-teeth reminder time",
            datetime.time.fromisoformat(preferences["interdental_reminder_time"]),
            disabled=not interdental_enabled,
        )
        saved_method = st.selectbox(
            "Preferred between-teeth method",
            INTERDENTAL_METHODS,
            index=INTERDENTAL_METHODS.index(preferences["interdental_method"]),
        )
        morning_cue = st.text_input(
            "Morning cue",
            preferences["morning_cue"],
            max_chars=120,
            help="For example: after getting ready.",
        ).strip()
        evening_cue = st.text_input(
            "Evening cue",
            preferences["evening_cue"],
            max_chars=120,
            help="For example: before getting into bed.",
        ).strip()
        interdental_cue = st.text_input(
            "Between-teeth cleaning cue",
            preferences["interdental_cue"],
            max_chars=120,
            help="For example: keep supplies beside your toothbrush.",
        ).strip()
        save_preferences = st.form_submit_button("Save reminders and cues")

    if save_preferences:
        updated_preferences = {
            "id": 1,
            "morning_brush_reminder_enabled": morning_enabled,
            "evening_brush_reminder_enabled": evening_enabled,
            "interdental_cleaning_reminder_enabled": interdental_enabled,
            "morning_reminder_time": morning_time.strftime("%H:%M"),
            "evening_reminder_time": evening_time.strftime("%H:%M"),
            "interdental_reminder_time": interdental_time.strftime("%H:%M"),
            "interdental_method": saved_method,
            "morning_cue": morning_cue,
            "evening_cue": evening_cue,
            "interdental_cue": interdental_cue,
        }
        (
            supabase.table("oral_health_preferences")
            .upsert(updated_preferences, on_conflict="id")
            .execute()
        )
        st.success("Your reminders and cues are saved.")
        st.rerun()
