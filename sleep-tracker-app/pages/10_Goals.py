import datetime
import hmac

import streamlit as st
from postgrest.exceptions import APIError
from streamlit.errors import StreamlitSecretNotFoundError
from supabase import create_client

from gamification import render_daily_score


MISSING_TABLE_CODES = {"42P01", "PGRST205"}

st.set_page_config(page_title="Goals", page_icon="🎯", layout="wide")
st.title("🎯 Goals")
st.caption(
    "Write down what you want to accomplish. Completed goals stay in your "
    "history until you choose to delete them."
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
    with st.form("goals_login_form"):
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

try:
    goals = (
        supabase.table("personal_goals")
        .select("id, title, notes, target_date, completed_at, created_at")
        .order("created_at", desc=True)
        .limit(500)
        .execute()
        .data
    )
except APIError as exc:
    if exc.code not in MISSING_TABLE_CODES:
        raise
    st.error(
        "Goals storage is not set up yet. Run "
        "`supabase_migration_v11.sql` in the Supabase SQL Editor, then refresh."
    )
    st.stop()

with st.expander("Add a goal", expanded=not goals):
    with st.form("add_personal_goal_form"):
        title = st.text_input("Goal").strip()
        notes = st.text_area("Notes (optional)")
        has_target_date = st.checkbox("Add a target date")
        target_date = st.date_input("Target date", disabled=not has_target_date)
        add_goal = st.form_submit_button("Add goal", type="primary")

    if add_goal:
        if not title:
            st.error("Enter a goal.")
        else:
            supabase.table("personal_goals").insert(
                {
                    "title": title,
                    "notes": notes.strip(),
                    "target_date": str(target_date) if has_target_date else None,
                }
            ).execute()
            st.success("Goal added.")
            st.rerun()

active_goals = [goal for goal in goals if not goal["completed_at"]]
completed_goals = [goal for goal in goals if goal["completed_at"]]
st.metric("Active goals", len(active_goals))


def show_goals(goal_rows, completed):
    if not goal_rows:
        st.info("No completed goals yet." if completed else "No active goals yet.")
        return

    for goal in goal_rows:
        goal_id = goal["id"]
        with st.container(border=True):
            title_col, action_col = st.columns([4, 1])
            title_col.markdown(f"### {goal['title']}")
            action_label = "Reopen" if completed else "Mark complete"
            if action_col.button(
                action_label,
                key=f"goal_toggle_{goal_id}",
                use_container_width=True,
            ):
                if completed:
                    supabase.table("personal_goals").update(
                        {"completed_at": None}
                    ).eq("id", goal_id).execute()
                else:
                    supabase.table("personal_goals").update(
                        {
                            "completed_at": datetime.datetime.now(
                                datetime.timezone.utc
                            ).isoformat()
                        }
                    ).eq("id", goal_id).execute()
                st.rerun()

            if goal["notes"]:
                st.write(goal["notes"])
            if goal["target_date"]:
                st.caption(f"Target date: {goal['target_date']}")
            if completed:
                st.caption(f"Completed: {str(goal['completed_at'])[:10]}")

            confirm_delete = st.checkbox(
                "Confirm deletion",
                key=f"goal_delete_confirm_{goal_id}",
            )
            if st.button(
                "Delete goal",
                key=f"goal_delete_{goal_id}",
                disabled=not confirm_delete,
            ):
                supabase.table("personal_goals").delete().eq(
                    "id", goal_id
                ).execute()
                st.rerun()


st.subheader("Active")
show_goals(active_goals, completed=False)

with st.expander(f"Completed goals ({len(completed_goals)})"):
    show_goals(completed_goals, completed=True)
