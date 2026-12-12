import datetime


def calculate_streak(active_dates, today=None):
    """Return consecutive active calendar dates ending today or yesterday."""
    if today is None:
        today = datetime.date.today()

    dates = set()
    for value in active_dates:
        if isinstance(value, datetime.datetime):
            value = value.date()
        elif isinstance(value, str):
            value = datetime.date.fromisoformat(value[:10])
        elif not isinstance(value, datetime.date):
            continue
        dates.add(value)

    if not dates:
        return 0

    cursor = today if today in dates else today - datetime.timedelta(days=1)
    streak = 0
    while cursor in dates:
        streak += 1
        cursor -= datetime.timedelta(days=1)
    return streak


def calculate_longest_streak(active_dates):
    """Return the longest run of consecutive active calendar dates."""
    dates = set()
    for value in active_dates:
        if isinstance(value, datetime.datetime):
            value = value.date()
        elif isinstance(value, str):
            value = datetime.date.fromisoformat(value[:10])
        elif not isinstance(value, datetime.date):
            continue
        dates.add(value)

    longest = current = 0
    previous = None
    for value in sorted(dates):
        if previous and value == previous + datetime.timedelta(days=1):
            current += 1
        else:
            current = 1
        longest = max(longest, current)
        previous = value
    return longest


def build_weekly_review(
    sleep_rows,
    gym_rows,
    step_rows,
    nutrition_rows,
    skincare_rows,
    today,
    step_goal,
    skincare_goal,
):
    """Summarize logged activity for the seven calendar days ending today."""
    week_start = today - datetime.timedelta(days=6)

    def dates_for(rows, column):
        dates = set()
        for row in rows or []:
            value = row.get(column)
            if value:
                date = datetime.date.fromisoformat(str(value)[:10])
                if week_start <= date <= today:
                    dates.add(date)
        return dates

    sleep_dates = dates_for(sleep_rows, "log_date")
    sleep_scores = [
        float(row["sleep_score"])
        for row in sleep_rows or []
        if row.get("sleep_score") is not None
        and datetime.date.fromisoformat(str(row["log_date"])[:10])
        in sleep_dates
    ]

    step_dates = dates_for(step_rows, "log_date")
    steps_goal_dates = {
        datetime.date.fromisoformat(str(row["log_date"])[:10])
        for row in step_rows or []
        if step_goal > 0
        and int(row["step_count"]) >= step_goal
        and datetime.date.fromisoformat(str(row["log_date"])[:10])
        in step_dates
    }

    skincare_counts = {}
    for row in skincare_rows or []:
        date = datetime.date.fromisoformat(str(row["routine_date"])[:10])
        if week_start <= date <= today and row["completed"]:
            skincare_counts[date] = skincare_counts.get(date, 0) + 1

    return {
        "start_date": week_start,
        "sleep_days": len(sleep_dates),
        "average_sleep_score": (
            round(sum(sleep_scores) / len(sleep_scores), 1)
            if sleep_scores
            else None
        ),
        "gym_days": (
            len(dates_for(gym_rows, "workout_date"))
            if gym_rows is not None
            else None
        ),
        "step_goal_days": (
            len(steps_goal_dates)
            if step_rows is not None and step_goal > 0
            else None
        ),
        "nutrition_days": (
            len(dates_for(nutrition_rows, "log_date"))
            if nutrition_rows is not None
            else None
        ),
        "skincare_goal_days": (
            sum(count >= skincare_goal for count in skincare_counts.values())
            if skincare_rows is not None and skincare_goal > 0
            else None
        ),
    }


def screen_time_sleep_insight(rows):
    """Describe a simple split by screen time; no causal claim."""
    low = []
    high = []
    for row in rows:
        if row.get("screen_time_mins") is None or row.get("sleep_score") is None:
            continue
        screen_mins = float(row["screen_time_mins"])
        sleep_score = float(row["sleep_score"])
        (low if screen_mins < 60 else high).append(sleep_score)

    if len(low) < 3 or len(high) < 3:
        return None

    low_avg = sum(low) / len(low)
    high_avg = sum(high) / len(high)
    difference = round(low_avg - high_avg, 1)
    if abs(difference) < 2:
        return None

    direction = "higher" if difference > 0 else "lower"
    return {
        "difference": difference,
        "text": (
            f"Nights with under 60 minutes of screen time had an average sleep "
            f"score {abs(difference):.1f} points {direction} than nights with "
            f"60+ minutes. This is an association, not proof of causation."
        ),
    }
