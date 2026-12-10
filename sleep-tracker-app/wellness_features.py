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
