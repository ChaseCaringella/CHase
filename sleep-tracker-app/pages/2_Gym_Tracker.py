import datetime
import hmac

import pandas as pd
import plotly.express as px
import streamlit as st
from postgrest.exceptions import APIError
from streamlit.errors import StreamlitSecretNotFoundError
from supabase import create_client

from gamification import render_daily_score
from workout_tracker import SPLIT, calculate_set_metrics


def mark_workout_draft_dirty():
    st.session_state["gym_draft_dirty"] = True


ALL_EXERCISES = sorted(
    {exercise for exercises in SPLIT.values() for exercise in exercises}
)
EXERCISE_CHOICES = ["Use split exercise", "Custom exercise", *ALL_EXERCISES]

st.set_page_config(page_title="Gym Tracker", page_icon="🏋️", layout="wide")
st.title("🏋️ Gym Tracker")
st.caption(
    "Log your workout split, track volume and estimated strength, and download "
    "a CSV backup. Estimates are training metrics, not medical advice."
)

try:
    app_settings = st.secrets.get("app", {})
    supabase_settings = st.secrets.get("supabase", {})
except StreamlitSecretNotFoundError:
    st.error(
        "Set up the app password and Supabase credentials in Streamlit secrets first."
    )
    st.stop()

if not app_settings.get("password"):
    st.error(
        "Set an app password in Streamlit secrets before using this private tracker."
    )
    st.stop()
if not supabase_settings.get("url") or not supabase_settings.get("key"):
    st.error(
        "Add the Supabase URL and service-role key to Streamlit secrets first."
    )
    st.stop()

if not st.session_state.get("authenticated", False):
    with st.form("gym_login_form"):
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

if not st.session_state.get("gym_draft_loaded", False):
    try:
        saved_drafts = (
            supabase.table("gym_workout_drafts")
            .select("draft_data, updated_at")
            .eq("id", 1)
            .limit(1)
            .execute()
            .data
        )
        if saved_drafts:
            saved_draft = saved_drafts[0]
            draft_data = saved_draft["draft_data"]
            st.session_state["workout_day"] = draft_data["workout_day"]
            st.session_state["workout_date"] = datetime.date.fromisoformat(
                draft_data["workout_date"]
            )
            st.session_state["weight_unit"] = draft_data["weight_unit"]
            for exercise_key, exercise_data in draft_data["exercises"].items():
                replacement_key = f"replacement_{exercise_key}"
                custom_key = f"custom_exercise_{exercise_key}"
                sets_key = f"sets_{exercise_key}"
                st.session_state[replacement_key] = exercise_data["replacement"]
                st.session_state[custom_key] = exercise_data["custom_exercise"]
                st.session_state[sets_key] = exercise_data["set_count"]
                for set_number, set_data in enumerate(exercise_data["sets"], 1):
                    st.session_state[
                        f"weight_{exercise_key}_{set_number}"
                    ] = set_data["weight"]
                    st.session_state[
                        f"reps_{exercise_key}_{set_number}"
                    ] = set_data["reps"]
                    st.session_state[
                        f"rpe_{exercise_key}_{set_number}"
                    ] = set_data["rpe"]
            st.session_state["gym_draft_recovered"] = True
        st.session_state["gym_draft_storage_available"] = True
    except APIError as exc:
        if exc.code not in {"42P01", "PGRST205"}:
            raise
        st.session_state["gym_draft_storage_available"] = False
    st.session_state["gym_draft_loaded"] = True
st.session_state.setdefault("gym_draft_dirty", False)

log_tab, dashboard_tab = st.tabs(["Log Workout", "Progress & History"])

with log_tab:
    st.subheader("Record a training session")
    if not st.session_state["gym_draft_storage_available"]:
        st.warning(
            "Workout autosave is not set up yet. Run "
            "supabase_migration_v8.sql in your Supabase SQL Editor. "
            "You can still save workouts manually."
        )
    elif st.session_state.get("gym_draft_recovered", False):
        st.caption(
            "Recovered your unsaved workout draft. Changes save automatically."
        )
    else:
        st.caption("Changes to your workout save automatically as a draft.")

    workout_day = st.selectbox(
        "Workout",
        list(SPLIT),
        key="workout_day",
        on_change=mark_workout_draft_dirty,
    )
    workout_date = st.date_input(
        "Workout date",
        datetime.date.today(),
        key="workout_date",
        on_change=mark_workout_draft_dirty,
    )
    weight_unit = st.selectbox(
        "Weight unit",
        ["lb", "kg"],
        key="weight_unit",
        on_change=mark_workout_draft_dirty,
    )
    st.caption(
        "Set count 0 skips an exercise. You can replace any split movement with "
        "another listed exercise or enter a custom name."
    )

    entries = []
    missing_custom_exercises = []
    draft_exercises = {}
    for exercise_index, split_exercise in enumerate(SPLIT[workout_day]):
        exercise_key = f"{workout_day}_{exercise_index}"
        with st.expander(split_exercise, expanded=exercise_index == 0):
            replacement = st.selectbox(
                "Exercise",
                EXERCISE_CHOICES,
                key=f"replacement_{exercise_key}",
                on_change=mark_workout_draft_dirty,
            )
            if replacement == "Use split exercise":
                exercise = split_exercise
            elif replacement == "Custom exercise":
                exercise = st.text_input(
                    "Custom exercise name",
                    key=f"custom_exercise_{exercise_key}",
                    on_change=mark_workout_draft_dirty,
                ).strip()
            else:
                exercise = replacement

            set_count = st.number_input(
                "Sets completed",
                min_value=0,
                max_value=10,
                value=3,
                step=1,
                key=f"sets_{exercise_key}",
                on_change=mark_workout_draft_dirty,
            )
            if not exercise and set_count:
                missing_custom_exercises.append(split_exercise)
            draft_sets = []
            for set_number in range(1, int(set_count) + 1):
                st.markdown(f"**Set {set_number}**")
                weight_col, reps_col, rpe_col = st.columns(3)
                weight = weight_col.number_input(
                    f"Weight ({weight_unit})",
                    min_value=0.1,
                    value=45.0,
                    step=2.5,
                    key=f"weight_{exercise_key}_{set_number}",
                    on_change=mark_workout_draft_dirty,
                )
                reps = reps_col.number_input(
                    "Reps",
                    min_value=1,
                    max_value=100,
                    value=8,
                    step=1,
                    key=f"reps_{exercise_key}_{set_number}",
                    on_change=mark_workout_draft_dirty,
                )
                rpe = rpe_col.number_input(
                    "RPE (1-10)",
                    min_value=1.0,
                    max_value=10.0,
                    value=8.0,
                    step=0.5,
                    key=f"rpe_{exercise_key}_{set_number}",
                    on_change=mark_workout_draft_dirty,
                )
                draft_sets.append(
                    {
                        "weight": float(weight),
                        "reps": int(reps),
                        "rpe": float(rpe),
                    }
                )
                volume, estimated_1rm = calculate_set_metrics(
                    float(weight), int(reps)
                )
                entries.append(
                    {
                        "workout_date": str(workout_date),
                        "day_type": workout_day,
                        "exercise": exercise,
                        "set_number": set_number,
                        "weight": round(float(weight), 2),
                        "weight_unit": weight_unit,
                        "reps": int(reps),
                        "rpe": float(rpe),
                        "volume": volume,
                        "est_1rm": estimated_1rm,
                    }
                )
            draft_exercises[exercise_key] = {
                "replacement": replacement,
                "custom_exercise": (
                    st.session_state.get(f"custom_exercise_{exercise_key}", "")
                    if replacement == "Custom exercise"
                    else ""
                ),
                "set_count": int(set_count),
                "sets": draft_sets,
            }

    if (
        st.session_state["gym_draft_storage_available"]
        and st.session_state["gym_draft_dirty"]
    ):
        draft_data = {
            "workout_day": workout_day,
            "workout_date": str(workout_date),
            "weight_unit": weight_unit,
            "exercises": draft_exercises,
        }
        try:
            (
                supabase.table("gym_workout_drafts")
                .upsert(
                    {
                        "id": 1,
                        "draft_data": draft_data,
                        "updated_at": datetime.datetime.now(
                            datetime.timezone.utc
                        ).isoformat(),
                    },
                    on_conflict="id",
                )
                .execute()
            )
            st.session_state["gym_draft_dirty"] = False
            st.session_state["gym_draft_recovered"] = False
        except APIError as exc:
            if exc.code not in {"42P01", "PGRST205"}:
                raise
            st.session_state["gym_draft_storage_available"] = False
            st.error(
                "Could not autosave this workout. Run "
                "supabase_migration_v8.sql in your Supabase SQL Editor; "
                "your current entries are still available in this session."
            )

    if st.button("Save workout", type="primary", use_container_width=True):
        if missing_custom_exercises:
            st.error(
                "Enter a name for each custom exercise with completed sets."
            )
        elif not entries:
            st.warning("Enter at least one set before saving.")
        else:
            try:
                supabase.table("gym_logs").insert(entries).execute()
                if st.session_state["gym_draft_storage_available"]:
                    supabase.table("gym_workout_drafts").delete().eq(
                        "id", 1
                    ).execute()
                    st.session_state["gym_draft_recovered"] = False
                session_volume = sum(row["volume"] for row in entries)
                st.success(
                    f"Saved {len(entries)} sets for {workout_day}. "
                    f"Total volume: {session_volume:,.1f} "
                    f"{weight_unit} × reps."
                )
                st.rerun()
            except APIError as exc:
                if exc.code in {"42P01", "PGRST205"}:
                    st.error(
                        "The workout table is not set up yet. Run "
                        "supabase_migration_v4.sql in your Supabase SQL Editor, "
                        "then refresh this page."
                    )
                else:
                    raise

with dashboard_tab:
    try:
        records = (
            supabase.table("gym_logs")
            .select(
                "id, workout_date, day_type, exercise, set_number, weight, "
                "weight_unit, reps, rpe, volume, est_1rm"
            )
            .order("workout_date", desc=True)
            .execute()
            .data
        )
    except APIError as exc:
        if exc.code not in {"42P01", "PGRST205"}:
            raise
        records = None
        st.error(
            "The workout table is not set up yet. Run "
            "supabase_migration_v4.sql in your Supabase SQL Editor, then refresh."
        )

    if records:
        df = pd.DataFrame(records).rename(
            columns={
                "id": "ID",
                "workout_date": "Date",
                "day_type": "Workout",
                "exercise": "Exercise",
                "set_number": "Set",
                "weight": "Weight",
                "weight_unit": "Unit",
                "reps": "Reps",
                "rpe": "RPE",
                "volume": "Volume",
                "est_1rm": "Estimated 1RM",
            }
        )
        df["Date"] = pd.to_datetime(df["Date"])
        df = df.sort_values(["Date", "Workout", "Exercise", "Set"])

        metric_columns = st.columns(4)
        metric_columns[0].metric("Logged sets", f"{len(df):,}")
        metric_columns[1].metric(
            "Exercises tracked", f"{df['Exercise'].nunique():,}"
        )
        for column, unit in zip(metric_columns[2:], ["lb", "kg"]):
            unit_volume = df.loc[df["Unit"] == unit, "Volume"].sum()
            column.metric(f"Volume ({unit} × reps)", f"{unit_volume:,.1f}")

        st.subheader("Estimated 1RM progress")
        exercise_options = sorted(df["Exercise"].unique())
        selected_exercise = st.selectbox(
            "Exercise to chart", exercise_options
        )
        exercise_logs = df[df["Exercise"] == selected_exercise]
        units_for_exercise = sorted(exercise_logs["Unit"].unique())
        selected_unit = st.selectbox("Weight unit", units_for_exercise)
        progress = (
            exercise_logs[exercise_logs["Unit"] == selected_unit]
            .groupby("Date", as_index=False)["Estimated 1RM"]
            .max()
        )
        if len(progress) == 1:
            st.metric(
                f"Best estimated 1RM — {selected_exercise}",
                f"{progress['Estimated 1RM'].max():g} {selected_unit}",
            )
        else:
            fig = px.line(progress, x="Date", y="Estimated 1RM", markers=True)
            fig.update_layout(
                height=320,
                margin=dict(l=10, r=10, t=20, b=20),
                yaxis_title=f"Estimated 1RM ({selected_unit})",
            )
            st.plotly_chart(fig, use_container_width=True)

        personal_records = (
            df.groupby(["Exercise", "Unit"], as_index=False)["Estimated 1RM"]
            .max()
            .rename(columns={"Estimated 1RM": "Best Estimated 1RM"})
            .sort_values("Best Estimated 1RM", ascending=False)
        )
        st.subheader("Personal records")
        st.dataframe(
            personal_records,
            use_container_width=True,
            hide_index=True,
        )

        st.download_button(
            "Download workout backup CSV",
            data=df.to_csv(index=False),
            file_name="workout_logs_backup.csv",
            mime="text/csv",
        )
        st.subheader("Recent sets")
        st.dataframe(
            df.sort_values(
                ["Date", "Set"], ascending=[False, False]
            ).drop(columns=["ID"]).head(50),
            use_container_width=True,
            hide_index=True,
        )

        with st.expander("Edit or Delete Workout Sets"):
            records_by_id = {record["id"]: record for record in records}
            selected_id = st.selectbox(
                "Choose a workout set",
                list(records_by_id),
                format_func=lambda record_id: (
                    f"{records_by_id[record_id]['workout_date']} · "
                    f"{records_by_id[record_id]['exercise']} · "
                    f"Set {records_by_id[record_id]['set_number']}"
                ),
                key="gym_edit_selection",
            )
            record = records_by_id[selected_id]
            with st.form(f"gym_edit_form_{selected_id}"):
                edit_date = st.date_input(
                    "Workout date",
                    datetime.date.fromisoformat(str(record["workout_date"])[:10]),
                    key=f"gym_edit_date_{selected_id}",
                )
                day_options = list(SPLIT)
                if record["day_type"] not in day_options:
                    day_options.append(record["day_type"])
                edit_day = st.selectbox(
                    "Workout",
                    day_options,
                    index=day_options.index(record["day_type"]),
                    key=f"gym_edit_day_{selected_id}",
                )
                edit_exercise = st.text_input(
                    "Exercise",
                    record["exercise"],
                    key=f"gym_edit_exercise_{selected_id}",
                ).strip()
                left, middle, right = st.columns(3)
                edit_set = left.number_input(
                    "Set number",
                    1,
                    100,
                    int(record["set_number"]),
                    key=f"gym_edit_set_{selected_id}",
                )
                edit_weight = middle.number_input(
                    f"Weight ({record['weight_unit']})",
                    0.1,
                    1000.0,
                    float(record["weight"]),
                    0.5,
                    key=f"gym_edit_weight_{selected_id}",
                )
                edit_reps = right.number_input(
                    "Reps",
                    1,
                    100,
                    int(record["reps"]),
                    1,
                    key=f"gym_edit_reps_{selected_id}",
                )
                edit_rpe = st.number_input(
                    "RPE",
                    1.0,
                    10.0,
                    float(record["rpe"]),
                    0.5,
                    key=f"gym_edit_rpe_{selected_id}",
                )
                save_workout_changes = st.form_submit_button("Save changes")

            if save_workout_changes:
                if not edit_exercise:
                    st.error("Exercise name cannot be empty.")
                else:
                    volume, est_1rm = calculate_set_metrics(
                        float(edit_weight), int(edit_reps)
                    )
                    supabase.table("gym_logs").update({
                        "workout_date": str(edit_date),
                        "day_type": edit_day,
                        "exercise": edit_exercise,
                        "set_number": int(edit_set),
                        "weight": round(float(edit_weight), 2),
                        "reps": int(edit_reps),
                        "rpe": float(edit_rpe),
                        "volume": volume,
                        "est_1rm": est_1rm,
                    }).eq("id", selected_id).execute()
                    st.success("Workout set updated.")
                    st.rerun()

            if st.checkbox(
                "Confirm workout set deletion",
                key=f"gym_delete_{selected_id}",
            ):
                if st.button(
                    "Delete workout set",
                    key=f"gym_delete_button_{selected_id}",
                ):
                    supabase.table("gym_logs").delete().eq(
                        "id", selected_id
                    ).execute()
                    st.success("Workout set deleted.")
                    st.rerun()
    elif records is not None:
        st.info(
            "No workout sets logged yet. Use the Log Workout tab to record "
            "your first session."
        )
