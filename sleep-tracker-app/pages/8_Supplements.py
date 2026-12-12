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

st.set_page_config(page_title="Supplements", page_icon="💊", layout="wide")
st.title("💊 Supplements")
st.caption("Manage your list and record your daily doses.")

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
    with st.form("supplements_login_form"):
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

try:
    supplements = (
        supabase.table("supplements")
        .select("id, supplement_name, default_dose")
        .eq("active", True)
        .order("supplement_name")
        .execute()
        .data
    )
    history = (
        supabase.table("supplement_logs")
        .select("log_date, supplement_name, taken, dose")
        .order("log_date", desc=True)
        .limit(500)
        .execute()
        .data
    )
except APIError as exc:
    if exc.code not in MISSING_TABLE_CODES:
        raise
    st.error(
        "Supplement storage is not set up yet. Run "
        "`supabase_migration_v10.sql` in the Supabase SQL Editor, then refresh."
    )
    st.stop()

daily_tab, history_tab, manage_tab = st.tabs(
    ["Daily log", "History", "Manage supplements"]
)

with daily_tab:
    log_date = st.date_input("Date", value=today, key="supplement_log_date")
    try:
        saved_logs = (
            supabase.table("supplement_logs")
            .select("supplement_id, taken, dose")
            .eq("log_date", str(log_date))
            .execute()
            .data
        )
    except APIError as exc:
        if exc.code not in MISSING_TABLE_CODES:
            raise
        st.error(
            "Supplement storage is not set up yet. Run "
            "`supabase_migration_v10.sql` in the Supabase SQL Editor, then refresh."
        )
        st.stop()
    logs_by_supplement = {
        row["supplement_id"]: row for row in saved_logs
    }

    if not supplements:
        st.info("Add supplements in Manage supplements to create your daily checklist.")
    else:
        with st.form(f"supplement_log_form_{log_date}"):
            log_entries = []
            for supplement in supplements:
                supplement_id = supplement["id"]
                previous_log = logs_by_supplement.get(supplement_id, {})
                name_col, dose_col, taken_col = st.columns([3, 3, 2])
                name_col.markdown(f"**{supplement['supplement_name']}**")
                dose = dose_col.text_input(
                    "Dose",
                    value=previous_log.get(
                        "dose", supplement["default_dose"]
                    ),
                    key=f"supplement_dose_{log_date}_{supplement_id}",
                )
                taken = taken_col.checkbox(
                    "Taken",
                    value=bool(previous_log.get("taken", False)),
                    key=f"supplement_taken_{log_date}_{supplement_id}",
                )
                log_entries.append(
                    {
                        "log_date": str(log_date),
                        "supplement_id": supplement_id,
                        "supplement_name": supplement["supplement_name"],
                        "taken": taken,
                        "dose": dose.strip(),
                    }
                )
            save_log = st.form_submit_button(
                "Save supplement log",
                type="primary",
                use_container_width=True,
            )

        if save_log:
            supabase.table("supplement_logs").upsert(
                log_entries,
                on_conflict="log_date,supplement_id",
            ).execute()
            st.success(f"Saved supplement log for {log_date}.")
            st.rerun()

with history_tab:
    if history:
        history_df = pd.DataFrame(history).rename(
            columns={
                "log_date": "Date",
                "supplement_name": "Supplement",
                "taken": "Taken",
                "dose": "Dose",
            }
        )
        st.dataframe(
            history_df,
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("No supplement logs saved yet.")

with manage_tab:
    st.subheader("Add a supplement")
    with st.form("add_supplement_form"):
        supplement_name = st.text_input("Supplement name").strip()
        default_dose = st.text_input(
            "Usual dose",
            placeholder="For example, 1 capsule or 5 g",
        ).strip()
        add_supplement = st.form_submit_button("Add supplement")

    if add_supplement:
        if not supplement_name:
            st.error("Enter a supplement name.")
        else:
            supabase.table("supplements").insert(
                {
                    "supplement_name": supplement_name,
                    "default_dose": default_dose,
                }
            ).execute()
            st.success(f"Added {supplement_name}.")
            st.rerun()

    st.subheader("Current supplements")
    if supplements:
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Supplement": row["supplement_name"],
                        "Usual dose": row["default_dose"],
                    }
                    for row in supplements
                ]
            ),
            use_container_width=True,
            hide_index=True,
        )
        supplement_ids = [row["id"] for row in supplements]
        selected_id = st.selectbox(
            "Supplement to archive",
            supplement_ids,
            format_func=lambda supplement_id: next(
                row["supplement_name"]
                for row in supplements
                if row["id"] == supplement_id
            ),
        )
        if st.button("Archive selected supplement"):
            supabase.table("supplements").update({"active": False}).eq(
                "id", selected_id
            ).execute()
            st.success("Supplement archived. Its history is preserved.")
            st.rerun()
    else:
        st.info("Your supplement list is empty. Add your first supplement above.")
