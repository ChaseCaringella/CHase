import datetime
from zoneinfo import ZoneInfo


DISPLAY_TIMEZONE = ZoneInfo("America/Los_Angeles")
MISSING_TABLE_CODES = {"42P01", "PGRST205"}
TIER_THRESHOLDS = (
    (100, "One in a Krillion"),
    (85, "Deep Cut"),
    (60, "Rare"),
    (30, "Schooler"),
    (15, "Too Clever"),
    (10, "Plankton"),
)


def calculate_daily_score(categories):
    """Return equal-weight completion percent and total configured tasks."""
    valid_categories = [
        (int(done), int(total))
        for done, total in categories.values()
        if int(total) > 0
    ]
    if not valid_categories:
        return None, 0
    completion = sum(done / total for done, total in valid_categories)
    return round(completion / len(valid_categories) * 100), len(valid_categories)


def get_tier(score):
    """Map a 0-100 daily consistency score to the user-provided tier names."""
    if score is None:
        return "Not ranked"
    for threshold, tier in TIER_THRESHOLDS:
        if score >= threshold:
            return tier
    return "Getting started"


def _read(supabase, table, columns, date_column=None, date=None, filters=()):
    query = supabase.table(table).select(columns)
    if date_column and date:
        query = query.eq(date_column, str(date))
    for column, value in filters:
        query = query.eq(column, value)
    try:
        return query.limit(500).execute().data
    except APIError as exc:
        if exc.code in MISSING_TABLE_CODES:
            return None
        raise


def _sleep_met_goal(row, goal_hours):
    bedtime = datetime.datetime.strptime(row["bedtime"], "%H:%M")
    wake_time = datetime.datetime.strptime(row["wake_time"], "%H:%M")
    if wake_time < bedtime:
        wake_time += datetime.timedelta(days=1)
    time_in_bed = (wake_time - bedtime).total_seconds() / 60
    sleep_hours = max(
        0.0,
        (
            time_in_bed
            - float(row["latency_mins"])
            - float(row["wake_after_sleep_mins"])
        )
        / 60,
    )
    return sleep_hours >= goal_hours


def build_daily_categories(supabase, date=None):
    """Build completion ratios only for trackers configured in Supabase."""
    from postgrest.exceptions import APIError

    if date is None:
        date = datetime.datetime.now(DISPLAY_TIMEZONE).date()
    categories = {}

    saved_goals = _read(
        supabase,
        "app_goals",
        "goal_key, goal_value",
    )
    goals = {
        row["goal_key"]: float(row["goal_value"])
        for row in (saved_goals or [])
    }

    sleep = _read(
        supabase,
        "sleep_logs",
        "bedtime, wake_time, latency_mins, wake_after_sleep_mins",
        "log_date",
        date,
    )
    if sleep is not None:
        categories["Sleep"] = (
            int(bool(sleep) and _sleep_met_goal(sleep[0], goals.get("sleep_hours", 8))),
            1,
        )

    schedule = _read(
        supabase,
        "weekly_workout_schedule",
        "workout_day",
        filters=(("day_of_week", date.weekday()),),
    )
    workout = _read(
        supabase,
        "gym_logs",
        "id",
        "workout_date",
        date,
    )
    if schedule and schedule[0]["workout_day"] != "Rest":
        categories["Workout"] = (int(bool(workout)), 1)

    steps = _read(
        supabase,
        "step_logs",
        "step_count",
        "log_date",
        date,
    )
    if steps is not None:
        step_goal = goals.get("steps_per_day", 10000)
        categories["Steps"] = (
            int(bool(steps) and int(steps[0]["step_count"]) >= step_goal),
            1,
        )

    nutrition = _read(
        supabase,
        "nutrition_logs",
        "log_date",
        "log_date",
        date,
    )
    if nutrition is not None:
        categories["Nutrition"] = (int(bool(nutrition)), 1)

    supplements = _read(
        supabase,
        "supplements",
        "id",
        filters=(("active", True),),
    )
    supplement_logs = _read(
        supabase,
        "supplement_logs",
        "supplement_id, taken",
        "log_date",
        date,
    )
    if supplements:
        taken_ids = {
            row["supplement_id"]
            for row in supplement_logs or []
            if row["taken"]
        }
        categories["Supplements"] = (
            sum(row["id"] in taken_ids for row in supplements),
            len(supplements),
        )

    products = _read(
        supabase,
        "skincare_products",
        "id",
        filters=(("active", True),),
    )
    skincare_logs = _read(
        supabase,
        "skincare_logs",
        "product_id, completed",
        "routine_date",
        date,
    )
    if products:
        completed_ids = {
            row["product_id"]
            for row in skincare_logs or []
            if row["product_id"] is not None and row["completed"]
        }
        categories["Skincare"] = (
            sum(row["id"] in completed_ids for row in products),
            len(products),
        )

    dental = _read(
        supabase,
        "oral_health_logs",
        "action",
        "routine_date",
        date,
    )
    if dental is not None:
        categories["Dental Health"] = (
            len({row["action"] for row in dental}),
            3,
        )

    energy_rows = None
    try:
        start = datetime.datetime.combine(
            date, datetime.time.min, DISPLAY_TIMEZONE
        ).astimezone(datetime.timezone.utc)
        end = datetime.datetime.combine(
            date + datetime.timedelta(days=1),
            datetime.time.min,
            DISPLAY_TIMEZONE,
        ).astimezone(datetime.timezone.utc)
        energy_rows = (
            supabase.table("energy_checkins")
            .select("id")
            .gte("recorded_at", start.isoformat())
            .lt("recorded_at", end.isoformat())
            .limit(500)
            .execute()
            .data
        )
    except APIError as exc:
        if exc.code not in MISSING_TABLE_CODES:
            raise
    if energy_rows is not None:
        categories["Energy check-in"] = (int(bool(energy_rows)), 1)

    personal_goals = _read(
        supabase,
        "personal_goals",
        "target_date, completed_at",
    )
    if personal_goals is not None:
        due_goals = []
        for goal in personal_goals:
            if (
                not goal["target_date"]
                or str(goal["target_date"])[:10] != str(date)
            ):
                continue
            completed_at = goal["completed_at"]
            if completed_at:
                completed_date = (
                    datetime.datetime.fromisoformat(
                        completed_at.replace("Z", "+00:00")
                    )
                    .astimezone(DISPLAY_TIMEZONE)
                    .date()
                )
                if completed_date <= date:
                    due_goals.append(True)
                    continue
            due_goals.append(False)
        if due_goals:
            categories["Goals"] = (sum(due_goals), len(due_goals))

    return categories


def render_daily_score(supabase, date=None):
    """Show the app-wide score and tier in Streamlit's sidebar."""
    import streamlit as st

    categories = build_daily_categories(supabase, date)
    score, category_count = calculate_daily_score(categories)
    with st.sidebar:
        st.divider()
        st.subheader("🎮 Daily game")
        if score is None:
            st.caption("Log tracker activity to start your daily score.")
            return
        st.metric("Habit completion", f"{score}%")
        st.progress(score / 100)
        st.markdown(f"**Tier: {get_tier(score)}**")
        st.caption(
            f"Based on {category_count} configured tracker categories. "
            "This is habit consistency, not a health or potential rating."
        )
