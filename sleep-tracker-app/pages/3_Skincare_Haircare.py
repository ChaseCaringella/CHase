import datetime
import hmac

import pandas as pd
import plotly.express as px
import streamlit as st
from postgrest.exceptions import APIError
from streamlit.errors import StreamlitSecretNotFoundError
from supabase import create_client


SKIN_STEPS = [
    "Cleanser",
    "Moisturizer",
    "Sunscreen",
    "Serum or treatment",
    "Exfoliant",
]
HAIR_STEPS = [
    "Shampoo",
    "Conditioner",
    "Leave-in product",
    "Styling product",
    "Scalp care",
    "Detangling or protective style",
]
HYGIENE_STEPS = [
    "Showered",
    "Brushed teeth",
    "Flossed",
    "Changed pillowcase",
]
LOG_COLUMNS = [
    "routine_date",
    "routine_type",
    "skin_steps",
    "hair_steps",
    "hygiene_steps",
    "skin_products",
    "hair_products",
    "skin_rating",
    "hair_rating",
    "skin_notes",
    "hair_notes",
]

st.set_page_config(
    page_title="Skincare & Haircare", page_icon="🧴", layout="wide"
)
st.title("🧴 Skincare & Haircare")
st.caption(
    "Track your AM and PM routines, products, hygiene habits, and how your "
    "skin and hair feel over time."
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
    with st.form("personal_care_login_form"):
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
log_tab, dashboard_tab = st.tabs(["Log routine", "Trends & history"])

with log_tab:
    st.subheader("Record a routine")
    with st.form("personal_care_log_form", clear_on_submit=True):
        routine_date = st.date_input("Date", datetime.date.today())
        routine_type = st.selectbox("Routine", ["AM", "PM"])
        skin_steps = st.multiselect(
            "Skincare steps completed",
            SKIN_STEPS,
            help="Select the steps you actually did; leave the rest unchecked.",
        )
        custom_skin_steps = st.text_input(
            "Other skincare steps (comma-separated)"
        )
        hair_steps = st.multiselect(
            "Haircare steps completed",
            HAIR_STEPS,
            help="Select the steps you actually did; leave the rest unchecked.",
        )
        custom_hair_steps = st.text_input(
            "Other haircare steps (comma-separated)"
        )
        hygiene_steps = st.multiselect(
            "Other hygiene habits completed",
            HYGIENE_STEPS,
        )

        skin_products = st.text_input(
            "Skincare products used",
            placeholder="Product names, separated by commas",
        )
        hair_products = st.text_input(
            "Haircare products used",
            placeholder="Product names, separated by commas",
        )
        skin_rating = st.slider(
            "How does your skin feel? (1 = not great, 5 = great)",
            min_value=1,
            max_value=5,
            value=3,
        )
        hair_rating = st.slider(
            "How does your hair feel? (1 = not great, 5 = great)",
            min_value=1,
            max_value=5,
            value=3,
        )
        skin_notes = st.text_area(
            "Skin observations", placeholder="Optional notes"
        )
        hair_notes = st.text_area(
            "Hair or scalp observations", placeholder="Optional notes"
        )
        submitted = st.form_submit_button(
            "Save routine", type="primary", use_container_width=True
        )

    st.caption(
        "Use your own routine and product choices. Ratings are subjective "
        "check-ins, not medical assessments or product recommendations."
    )

    if submitted:
        custom_skin = [
            step.strip() for step in custom_skin_steps.split(",") if step.strip()
        ]
        custom_hair = [
            step.strip() for step in custom_hair_steps.split(",") if step.strip()
        ]
        new_row = {
            "routine_date": str(routine_date),
            "routine_type": routine_type,
            "skin_steps": [*skin_steps, *custom_skin],
            "hair_steps": [*hair_steps, *custom_hair],
            "hygiene_steps": hygiene_steps,
            "skin_products": skin_products.strip(),
            "hair_products": hair_products.strip(),
            "skin_rating": skin_rating,
            "hair_rating": hair_rating,
            "skin_notes": skin_notes.strip(),
            "hair_notes": hair_notes.strip(),
        }
        try:
            supabase.table("personal_care_logs").insert(new_row).execute()
            st.success(f"Saved your {routine_type} routine for {routine_date}.")
            st.rerun()
        except APIError as exc:
            if exc.code in {"42P01", "PGRST205"}:
                st.error(
                    "The personal care table is not set up yet. Run "
                    "supabase_migration_v5.sql in your Supabase SQL Editor, "
                    "then refresh this page."
                )
            else:
                raise

with dashboard_tab:
    try:
        records = (
            supabase.table("personal_care_logs")
            .select(", ".join(LOG_COLUMNS))
            .order("routine_date")
            .execute()
            .data
        )
    except APIError as exc:
        if exc.code not in {"42P01", "PGRST205"}:
            raise
        records = None
        st.error(
            "The personal care table is not set up yet. Run "
            "supabase_migration_v5.sql in your Supabase SQL Editor, then refresh."
        )

    if records:
        df = pd.DataFrame(records)
        df["Date"] = pd.to_datetime(df["routine_date"])
        date_range = st.selectbox(
            "Show history",
            ["Last 7 days", "Last 30 days", "Last 90 days", "All time"],
            index=1,
        )
        range_days = {
            "Last 7 days": 7,
            "Last 30 days": 30,
            "Last 90 days": 90,
        }
        if date_range != "All time":
            first_day = pd.Timestamp.today().normalize() - pd.Timedelta(
                days=range_days[date_range] - 1
            )
            df = df[df["Date"] >= first_day]

        if df.empty:
            st.info("No routines in this date range yet.")
        else:
            last_week = df[
                df["Date"]
                >= pd.Timestamp.today().normalize() - pd.Timedelta(days=6)
            ]
            metric_columns = st.columns(4)
            metric_columns[0].metric(
                "Routine logs (7 days)", f"{len(last_week):,}"
            )
            metric_columns[1].metric(
                "AM logs (7 days)",
                f"{(last_week['routine_type'] == 'AM').sum():,}",
            )
            metric_columns[2].metric(
                "PM logs (7 days)",
                f"{(last_week['routine_type'] == 'PM').sum():,}",
            )
            metric_columns[3].metric(
                "Days logged",
                f"{df['Date'].dt.date.nunique():,}",
            )

            st.subheader("Skin and hair ratings")
            st.caption(
                "Compare your own check-ins over time. Changes can have many "
                "causes; the chart does not identify what caused them."
            )
            ratings = (
                df.groupby("Date", as_index=False)[
                    ["skin_rating", "hair_rating"]
                ]
                .mean()
                .rename(
                    columns={
                        "skin_rating": "Skin",
                        "hair_rating": "Hair",
                    }
                )
                .melt(
                    id_vars="Date",
                    var_name="Check-in",
                    value_name="Rating (1-5)",
                )
            )
            fig = px.line(
                ratings,
                x="Date",
                y="Rating (1-5)",
                color="Check-in",
                markers=True,
                range_y=[1, 5],
            )
            fig.update_layout(
                height=320,
                margin=dict(l=10, r=10, t=20, b=20),
                legend_title_text="",
            )
            st.plotly_chart(fig, use_container_width=True)

            product_rows = []
            for _, row in df.sort_values("Date", ascending=False).iterrows():
                for category, column in (
                    ("Skincare", "skin_products"),
                    ("Haircare", "hair_products"),
                ):
                    if row[column]:
                        product_rows.append(
                            {
                                "Date": row["Date"].date(),
                                "Routine": row["routine_type"],
                                "Category": category,
                                "Products": row[column],
                            }
                        )
            if product_rows:
                st.subheader("Products used")
                st.dataframe(
                    pd.DataFrame(product_rows).head(30),
                    use_container_width=True,
                    hide_index=True,
                )

            history = df.sort_values(
                ["Date", "routine_type"], ascending=[False, True]
            ).copy()
            history["Skin steps"] = history["skin_steps"].apply(
                lambda steps: ", ".join(steps or [])
            )
            history["Hair steps"] = history["hair_steps"].apply(
                lambda steps: ", ".join(steps or [])
            )
            history["Hygiene habits"] = history["hygiene_steps"].apply(
                lambda steps: ", ".join(steps or [])
            )
            history = history.rename(
                columns={
                    "routine_type": "Routine",
                    "skin_rating": "Skin rating",
                    "hair_rating": "Hair rating",
                    "skin_notes": "Skin observations",
                    "hair_notes": "Hair observations",
                }
            )
            st.subheader("Routine history")
            st.dataframe(
                history[
                    [
                        "Date",
                        "Routine",
                        "Skin steps",
                        "Hair steps",
                        "Hygiene habits",
                        "skin_products",
                        "hair_products",
                        "Skin rating",
                        "Hair rating",
                        "Skin observations",
                        "Hair observations",
                    ]
                ]
                .head(50)
                .rename(
                    columns={
                        "skin_products": "Skincare products",
                        "hair_products": "Haircare products",
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )

            export_df = history.rename(
                columns={
                    "skin_products": "Skincare products",
                    "hair_products": "Haircare products",
                }
            )
            st.download_button(
                "Download personal care backup CSV",
                data=export_df.to_csv(index=False),
                file_name="personal_care_logs_backup.csv",
                mime="text/csv",
            )
    elif records is not None:
        st.info(
            "No routines logged yet. Record your first AM or PM routine to "
            "start building your personal history."
        )
