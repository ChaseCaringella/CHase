import datetime
import hmac

import pandas as pd
import streamlit as st
from postgrest.exceptions import APIError
from streamlit.errors import StreamlitSecretNotFoundError
from supabase import create_client

from gamification import render_daily_score


ROUTINE_PERIODS = ["Morning", "Evening"]
PRODUCT_TYPES = [
    "Cleanser",
    "Toner",
    "Treatment",
    "Moisturizer",
    "Sunscreen",
    "Other",
]
MISSING_TABLE_CODES = {"42P01", "PGRST205"}

st.set_page_config(page_title="Skincare", page_icon="🧴", layout="wide")
st.title("🧴 Skincare Routine")
st.caption(
    "Build morning and evening product checklists, track daily use, and review "
    "your routine history. This is a personal tracker, not medical advice."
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
    with st.form("skincare_login_form"):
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
    products = (
        supabase.table("skincare_products")
        .select("id, routine_period, product_name, product_type, display_order")
        .eq("active", True)
        .order("routine_period")
        .order("display_order")
        .order("id")
        .execute()
        .data
    )
    history = (
        supabase.table("skincare_logs")
        .select("routine_date, routine_period, product_name, completed")
        .order("routine_date", desc=True)
        .limit(500)
        .execute()
        .data
    )
except APIError as exc:
    if exc.code not in MISSING_TABLE_CODES:
        raise
    st.error(
        "Skincare tables are not set up yet. Run "
        "`supabase_migration_v5.sql` in your Supabase SQL Editor, then refresh."
    )
    st.stop()

routine_tab, history_tab, manage_tab = st.tabs(
    ["Today's Routine", "History", "Manage Products"]
)

with routine_tab:
    routine_date = st.date_input("Routine date", datetime.date.today())
    date_key = str(routine_date)

    try:
        saved_checklist = (
            supabase.table("skincare_logs")
            .select("product_id, completed")
            .eq("routine_date", date_key)
            .execute()
            .data
        )
    except APIError as exc:
        if exc.code not in MISSING_TABLE_CODES:
            raise
        st.error(
            "Skincare tables are not set up yet. Run "
            "`supabase_migration_v5.sql` in your Supabase SQL Editor, then refresh."
        )
        st.stop()

    completed_by_product = {
        row["product_id"]: row["completed"]
        for row in saved_checklist
        if row["product_id"] is not None
    }
    checked_products = {}

    if not products:
        st.info("Add products in Manage Products to create your checklists.")
    else:
        for period in ROUTINE_PERIODS:
            period_products = [
                product
                for product in products
                if product["routine_period"] == period
            ]
            with st.expander(f"{period} routine", expanded=True):
                if not period_products:
                    st.caption(f"No {period.lower()} products added yet.")
                    continue
                for product in period_products:
                    product_id = product["id"]
                    checked_products[product_id] = st.checkbox(
                        f"{product['product_name']} · {product['product_type']}",
                        value=completed_by_product.get(product_id, False),
                        key=f"skincare_{date_key}_{product_id}",
                    )

        if st.button("Save routine", type="primary", use_container_width=True):
            checklist_entries = [
                {
                    "routine_date": date_key,
                    "routine_period": product["routine_period"],
                    "product_id": product["id"],
                    "product_name": product["product_name"],
                    "completed": checked_products[product["id"]],
                }
                for product in products
            ]
            if checklist_entries:
                supabase.table("skincare_logs").upsert(
                    checklist_entries,
                    on_conflict="routine_date,product_id",
                ).execute()
                st.success("Routine saved.")
                st.rerun()

with history_tab:
    if history:
        history_df = pd.DataFrame(history)
        history_df["routine_date"] = pd.to_datetime(
            history_df["routine_date"]
        ).dt.date
        history_df = history_df.rename(
            columns={
                "routine_date": "Date",
                "routine_period": "Routine",
                "product_name": "Product",
                "completed": "Completed",
            }
        )
        daily_progress = (
            history_df.groupby(["Date", "Routine"], as_index=False)
            .agg(Completed=("Completed", "sum"), Products=("Product", "count"))
        )
        daily_progress["Completion"] = (
            daily_progress["Completed"] / daily_progress["Products"] * 100
        ).round().astype(int).astype(str) + "%"
        st.subheader("Recent routine completion")
        st.dataframe(
            daily_progress.sort_values(["Date", "Routine"], ascending=False),
            use_container_width=True,
            hide_index=True,
        )
        st.subheader("Product history")
        st.dataframe(
            history_df.sort_values(
                ["Date", "Routine", "Product"], ascending=[False, True, True]
            ),
            use_container_width=True,
            hide_index=True,
        )
        st.download_button(
            "Download skincare history CSV",
            data=history_df.to_csv(index=False),
            file_name="skincare_routine_history.csv",
            mime="text/csv",
        )
    else:
        st.info("No skincare routines saved yet.")

with manage_tab:
    st.subheader("Add a product")
    with st.form("add_skincare_product_form"):
        product_period = st.selectbox("Routine", ROUTINE_PERIODS)
        product_name = st.text_input("Product name").strip()
        product_type = st.selectbox("Product type", PRODUCT_TYPES)
        product_submitted = st.form_submit_button("Add product")
    if product_submitted:
        if not product_name:
            st.error("Enter a product name.")
        else:
            order = sum(
                product["routine_period"] == product_period for product in products
            )
            supabase.table("skincare_products").insert(
                {
                    "routine_period": product_period,
                    "product_name": product_name,
                    "product_type": product_type,
                    "display_order": order,
                }
            ).execute()
            st.success(f"Added {product_name} to your {product_period.lower()} routine.")
            st.rerun()

    st.subheader("Current products")
    if products:
        for period in ROUTINE_PERIODS:
            period_products = [
                product
                for product in products
                if product["routine_period"] == period
            ]
            if period_products:
                st.markdown(f"**{period}**")
                st.dataframe(
                    pd.DataFrame(
                        [
                            {
                                "Product": product["product_name"],
                                "Type": product["product_type"],
                            }
                            for product in period_products
                        ]
                    ),
                    use_container_width=True,
                    hide_index=True,
                )

        product_ids = [product["id"] for product in products]
        selected_product_id = st.selectbox(
            "Product to archive",
            product_ids,
            format_func=lambda product_id: next(
                product["product_name"]
                for product in products
                if product["id"] == product_id
            ),
        )
        if st.button("Archive selected product"):
            supabase.table("skincare_products").update({"active": False}).eq(
                "id", selected_product_id
            ).execute()
            st.success("Product archived. Its history is preserved.")
            st.rerun()
    else:
        st.info("Your product list is empty. Add your first product above.")
