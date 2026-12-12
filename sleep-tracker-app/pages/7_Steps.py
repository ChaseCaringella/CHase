import datetime
import hmac
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st
from postgrest.exceptions import APIError
from streamlit.errors import StreamlitSecretNotFoundError
from supabase import create_client

from gamification import render_daily_score


DISPLAY_TIMEZONE = ZoneInfo("America/Los_Angeles")
MISSING_TABLE_CODES = {"42P01", "PGRST205"}

st.set_page_config(page_title="Steps", page_icon="👟", layout="centered")
st.title("👟 Steps")
st.caption("Record your daily step count and review previous days.")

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
    with st.form("steps_login_form"):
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
selected_date = st.date_input("Date", value=today)

try:
    saved_entry = (
        supabase.table("step_logs")
        .select("log_date, step_count")
        .eq("log_date", str(selected_date))
        .limit(1)
        .execute()
        .data
    )
    history = (
        supabase.table("step_logs")
        .select("log_date, step_count")
        .order("log_date", desc=True)
        .limit(365)
        .execute()
        .data
    )
except APIError as exc:
    if exc.code not in MISSING_TABLE_CODES:
        raise
    st.error(
        "Steps storage is not set up yet. Run "
        "`supabase_migration_v9.sql` in the Supabase SQL Editor, then refresh."
    )
    st.stop()

current_steps = int(saved_entry[0]["step_count"]) if saved_entry else 0
if saved_entry:
    st.caption(f"Saved count for {selected_date}: {current_steps:,} steps.")

with st.form(f"steps_form_{selected_date}"):
    step_count = st.number_input(
        "Steps walked",
        min_value=0,
        value=current_steps,
        step=500,
        key=f"steps_count_{selected_date}",
    )
    save_steps = st.form_submit_button("Save steps", type="primary")

if save_steps:
    supabase.table("step_logs").upsert(
        {"log_date": str(selected_date), "step_count": int(step_count)},
        on_conflict="log_date",
    ).execute()
    st.success(f"Saved {int(step_count):,} steps for {selected_date}.")
    st.rerun()

st.subheader("Recent step counts")
if history:
    history_df = pd.DataFrame(history).rename(
        columns={"log_date": "Date", "step_count": "Steps"}
    )
    st.dataframe(history_df, use_container_width=True, hide_index=True)
else:
    st.info("No step counts logged yet.")
