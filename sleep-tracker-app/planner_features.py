import datetime


WORKOUT_OPTIONS = (
    "Rest",
    "Push A",
    "Pull A",
    "Leg A",
    "Push B",
    "Pull B",
    "Leg B",
)

DEFAULT_WEEKLY_SCHEDULE = {
    0: "Push A",
    1: "Pull A",
    2: "Leg A",
    3: "Push B",
    4: "Pull B",
    5: "Leg B",
    6: "Rest",
}

ORAL_HEALTH_ACTIONS = {
    "morning_brush": "Morning brush",
    "evening_brush": "Evening brush",
    "interdental_cleaning": "Clean between teeth",
}


def get_week_dates(date):
    """Return Monday through Sunday for the week containing date."""
    monday = date - datetime.timedelta(days=date.weekday())
    return [monday + datetime.timedelta(days=offset) for offset in range(7)]


def get_date_rows(rows, date_field, date):
    """Filter rows to one ISO calendar date."""
    return [
        row
        for row in rows or []
        if str(row[date_field])[:10] == date.isoformat()
    ]
