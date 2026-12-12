import datetime
import hmac
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st
from postgrest.exceptions import APIError
from streamlit.errors import StreamlitSecretNotFoundError
from supabase import create_client

from gamification import render_daily_score
from nutrition_tracker import parse_mfp_summary


DISPLAY_TIMEZONE = ZoneInfo("America/Los_Angeles")
MISSING_TABLE_CODES = {"42P01", "PGRST205"}

st.set_page_config(page_title="Nutrition", page_icon="🥗", layout="centered")
st.title("🥗 Nutrition")
st.caption(
    "Paste a MyFitnessPal daily summary to save calories, protein, carbs, and fat."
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
    with st.form("nutrition_login_form"):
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
log_date = st.date_input("Date", value=today)

try:
    saved_entry = (
        supabase.table("nutrition_logs")
        .select("log_date, calories, protein_g, carbs_g, fat_g")
        .eq("log_date", str(log_date))
        .limit(1)
        .execute()
        .data
    )
    history = (
        supabase.table("nutrition_logs")
        .select("log_date, calories, protein_g, carbs_g, fat_g")
        .order("log_date", desc=True)
        .limit(365)
        .execute()
        .data
    )
except APIError as exc:
    if exc.code not in MISSING_TABLE_CODES:
        raise
    st.error(
        "Nutrition storage is not set up yet. Run "
        "`supabase_migration_v10.sql` in the Supabase SQL Editor, then refresh."
    )
    st.stop()

if saved_entry:
    row = saved_entry[0]
    st.info(
        f"Saved for this date: {float(row['calories']):,.0f} kcal · "
        f"{float(row['protein_g']):g} g protein · "
        f"{float(row['carbs_g']):g} g carbs · {float(row['fat_g']):g} g fat."
    )

st.markdown(
    "Paste a daily summary containing **Calories**, **Protein**, "
    "**Carbs/Carbohydrates**, and **Fat**. Only the parsed totals are stored."
)
pasted_summary = st.text_area(
    "MyFitnessPal daily summary",
    height=180,
    placeholder=(
        "Calories: 2,100\n"
        "Protein: 130 g\n"
        "Carbs: 240 g\n"
        "Fat: 70 g"
    ),
)

parsed_totals = None
if pasted_summary.strip():
    try:
        parsed_totals = parse_mfp_summary(pasted_summary)
    except ValueError as exc:
        st.warning(str(exc))

if parsed_totals:
    st.subheader(f"Parsed totals for {log_date}")
    calories_col, protein_col, carbs_col, fat_col = st.columns(4)
    calories_col.metric("Calories", f"{parsed_totals['calories']:,.0f} kcal")
    protein_col.metric("Protein", f"{parsed_totals['protein_g']:g} g")
    carbs_col.metric("Carbs", f"{parsed_totals['carbs_g']:g} g")
    fat_col.metric("Fat", f"{parsed_totals['fat_g']:g} g")

if st.button(
    "Save nutrition totals",
    type="primary",
    use_container_width=True,
    disabled=not parsed_totals,
):
    supabase.table("nutrition_logs").upsert(
        {"log_date": str(log_date), **parsed_totals},
        on_conflict="log_date",
    ).execute()
    st.success(f"Saved nutrition totals for {log_date}.")
    st.rerun()

st.subheader("Recent nutrition")
if history:
    history_df = pd.DataFrame(history).rename(
        columns={
            "log_date": "Date",
            "calories": "Calories",
            "protein_g": "Protein (g)",
            "carbs_g": "Carbs (g)",
            "fat_g": "Fat (g)",
        }
    )
    st.dataframe(
        history_df,
        use_container_width=True,
        hide_index=True,
    )
else:
    st.info("No nutrition summaries saved yet.")
