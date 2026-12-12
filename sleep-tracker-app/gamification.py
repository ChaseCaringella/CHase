import datetime
from zoneinfo import ZoneInfo


DISPLAY_TIMEZONE = ZoneInfo("America/Los_Angeles")
MISSING_TABLE_CODES = {"42P01", "PGRST205"}
DAILY_SCORE_CACHE_KEY = "daily_dive_score_cache"
TIER_THRESHOLDS = (
    (100, "One in a Krillion"),
    (85, "Deep Cut"),
    (60, "Rare"),
    (30, "Schooler"),
    (15, "Too Clever"),
    (10, "Plankton"),
)
TIER_ICONS = {
    "One in a Krillion": "🌟",
    "Deep Cut": "🏮",
    "Rare": "🦑",
    "Schooler": "🐟",
    "Too Clever": "🤡",
    "Plankton": "🫧",
    "Getting started": "🌊",
}
DAILY_PROMPTS = (
    "Sleep",
    "Workout / Rest",
    "Steps",
    "Nutrition",
    "Supplements",
    "Skincare",
    "Dental Health",
)


def calculate_daily_score(categories):
    """Return equal-weight completion percent and checkpoint count."""
    valid_categories = [
        (int(done), int(total))
        for done, total in categories.values()
        if int(total) > 0
    ]
    if not valid_categories:
        return None, 0
    completion = sum(done / total for done, total in valid_categories)
    return round(completion / len(valid_categories) * 100), len(valid_categories)


def calculate_daily_points(categories):
    """Award up to 100 points for each of the seven daily checkpoints."""
    return round(
        sum(
            100 * int(done) / int(total)
            for done, total in categories.values()
            if int(total) > 0
        )
    )


def get_tier(score):
    """Map a 0-100 daily consistency score to the user-provided tier names."""
    if score is None:
        return "Not ranked"
    for threshold, tier in TIER_THRESHOLDS:
        if score >= threshold:
            return tier
    return "Getting started"


def get_depth_colors(score):
    """Interpolate the ocean background from surface to deep-sea blue."""
    progress = max(0, min(100, int(score or 0))) / 100
    surface = ((11, 42, 64), (6, 21, 34))
    deep = ((2, 9, 20), (1, 6, 16))
    return tuple(
        "#" + "".join(
            f"{round(start + (end - start) * progress):02x}"
            for start, end in zip(surface_color, deep_color)
        )
        for surface_color, deep_color in zip(surface, deep)
    )


def get_streak_treasure(streaks):
    """Return the strongest tracker with a seven-day streak."""
    if not streaks:
        return None
    tracker, days = max(streaks.items(), key=lambda item: item[1])
    return tracker if days >= 7 else None


def get_or_unlock_streak_treasure(supabase, streaks):
    """Persist the seven-day badge once and return it across future sessions."""
    from postgrest.exceptions import APIError

    tracker = get_streak_treasure(streaks)
    if tracker:
        try:
            supabase.table("streak_achievements").upsert(
                {
                    "achievement_key": "rare_treasure_7_day_streak",
                    "source_tracker": tracker,
                    "streak_days": int(streaks[tracker]),
                },
                on_conflict="achievement_key",
                ignore_duplicates=True,
            ).execute()
        except APIError as exc:
            if exc.code in MISSING_TABLE_CODES:
                return None, False
            raise

    rows = _read(
        supabase,
        "streak_achievements",
        "achievement_key, source_tracker, streak_days, unlocked_at",
        filters=(("achievement_key", "rare_treasure_7_day_streak"),),
    )
    return (rows[0] if rows else None), rows is not None


def _read(supabase, table, columns, date_column=None, date=None, filters=()):
    from postgrest.exceptions import APIError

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
    if date is None:
        date = datetime.datetime.now(DISPLAY_TIMEZONE).date()
    categories = {
        prompt: ((0, 3) if prompt == "Dental Health" else (0, 1))
        for prompt in DAILY_PROMPTS
    }

    reads = {
        "goals": ("app_goals", "goal_key, goal_value"),
        "sleep": (
            "sleep_logs",
            "bedtime, wake_time, latency_mins, wake_after_sleep_mins",
            "log_date",
            date,
        ),
        "schedule": (
            "weekly_workout_schedule",
            "day_of_week, workout_day",
            None,
            None,
            (("day_of_week", date.weekday()),),
        ),
        "workout": ("gym_logs", "day_type", "workout_date", date),
        "steps": ("step_logs", "step_count", "log_date", date),
        "nutrition": ("nutrition_logs", "log_date", "log_date", date),
        "supplements": (
            "supplements",
            "id",
            None,
            None,
            (("active", True),),
        ),
        "supplement_logs": (
            "supplement_logs",
            "supplement_id, taken",
            "log_date",
            date,
        ),
        "products": (
            "skincare_products",
            "id",
            None,
            None,
            (("active", True),),
        ),
        "skincare_logs": (
            "skincare_logs",
            "product_id, completed",
            "routine_date",
            date,
        ),
        "dental": (
            "oral_health_logs",
            "action",
            "routine_date",
            date,
        ),
    }
    results = {
        name: _read(supabase, *query_args)
        for name, query_args in reads.items()
    }

    saved_goals = results["goals"]
    goals = {
        row["goal_key"]: float(row["goal_value"])
        for row in (saved_goals or [])
    }

    sleep = results["sleep"]
    if sleep:
        categories["Sleep"] = (
            int(_sleep_met_goal(sleep[0], goals.get("sleep_hours", 8))),
            1,
        )

    schedule = results["schedule"]
    workout = results["workout"]
    if schedule and schedule[0]["workout_day"] == "Rest":
        categories["Workout / Rest"] = (1, 1)
    elif schedule and schedule[0]["workout_day"] != "Rest":
        categories["Workout / Rest"] = (
            int(any(
                row["day_type"] == schedule[0]["workout_day"]
                for row in workout or []
            )),
            1,
        )
    else:
        from planner_features import DEFAULT_WEEKLY_SCHEDULE

        planned_workout = DEFAULT_WEEKLY_SCHEDULE[date.weekday()]
        categories["Workout / Rest"] = (
            int(
                planned_workout == "Rest"
                or any(
                    row["day_type"] == planned_workout
                    for row in workout or []
                )
            ),
            1,
        )

    steps = results["steps"]
    step_goal = goals.get("steps_per_day", 10000)
    categories["Steps"] = (
        int(bool(steps) and int(steps[0]["step_count"]) >= step_goal),
        1,
    )

    nutrition = results["nutrition"]
    categories["Nutrition"] = (int(bool(nutrition)), 1)

    supplements = results["supplements"]
    supplement_logs = results["supplement_logs"]
    if supplements is not None and not supplements:
        categories["Supplements"] = (1, 1)
    elif supplements:
        taken_ids = {
            row["supplement_id"]
            for row in supplement_logs or []
            if row["taken"]
        }
        categories["Supplements"] = (
            sum(row["id"] in taken_ids for row in supplements),
            len(supplements),
        )

    products = results["products"]
    skincare_logs = results["skincare_logs"]
    if products is not None and not products:
        categories["Skincare"] = (1, 1)
    elif products:
        completed_ids = {
            row["product_id"]
            for row in skincare_logs or []
            if row["product_id"] is not None and row["completed"]
        }
        categories["Skincare"] = (
            sum(row["id"] in completed_ids for row in products),
            len(products),
        )

    dental = results["dental"]
    if dental is not None:
        categories["Dental Health"] = (
            len({row["action"] for row in dental}),
            3,
        )

    return categories


def render_daily_score(supabase, date=None):
    """Show the app-wide score and tier above the page content."""
    import streamlit as st
    from postgrest.exceptions import APIError

    if date is None:
        date = datetime.datetime.now(DISPLAY_TIMEZONE).date()
    with st.container(border=True):
        st.subheader("🌊 Daily Dive")
        refresh_score = st.button(
            "🌊 Start / refresh dive",
            key="refresh_dive_score",
            width="stretch",
        )
        cached_score = st.session_state.get(DAILY_SCORE_CACHE_KEY)
        if (
            cached_score
            and set(cached_score.get("categories", {})) != set(DAILY_PROMPTS)
        ):
            cached_score = None
            st.session_state.pop(DAILY_SCORE_CACHE_KEY, None)
        if refresh_score:
            try:
                with st.spinner("Checking today's tracker entries..."):
                    categories = build_daily_categories(supabase, date)
            except APIError as exc:
                st.error(f"Could not refresh the dive score: {exc}")
                cached_score = None
            else:
                cached_score = {
                    "date": date.isoformat(),
                    "categories": categories,
                }
                st.session_state[DAILY_SCORE_CACHE_KEY] = cached_score

        score = 0
        if cached_score and cached_score["date"] == date.isoformat():
            score = round(calculate_daily_points(cached_score["categories"]) / 7)
        top_color, bottom_color = get_depth_colors(score)
        st.markdown(
            f"""
            <style>
            .stApp {{
                background:
                    radial-gradient(ellipse at 82% 4%, rgba(19, 108, 139, .18), transparent 34%),
                    linear-gradient(180deg, {top_color} 0%, {bottom_color} 100%) !important;
                transition: background 1s ease;
            }}
            </style>
            """,
            unsafe_allow_html=True,
        )

        if not cached_score or cached_score["date"] != date.isoformat():
            st.caption(
                "Refresh after logging to calculate today's points. "
                "Your trackers work independently of this score."
            )
        else:
            categories = cached_score["categories"]
            points = calculate_daily_points(categories)
            score = round(points / len(DAILY_PROMPTS))
            points_col, depth_col, tier_col = st.columns(3)
            points_col.metric("Dive points", f"{points}/700")
            depth_col.metric("Depth", f"{points * 10:,} / 7,000 m")
            tier = get_tier(score)
            tier_col.metric("Tier", f"{TIER_ICONS[tier]} {tier}", f"{score}%")
            st.progress(points / 700)
            with st.expander("Today's seven checkpoints"):
                for prompt, (done, total) in categories.items():
                    completion = round(done / total * 100) if total else 0
                    mark = "✅" if completion == 100 else "⬜"
                    st.markdown(f"- {mark} {prompt} · {completion}%")
            st.caption(
                "Seven daily habit check-ins · 10 m per point. "
                "This is consistency, not a health or potential rating. "
                "Refresh after logging to update."
            )
