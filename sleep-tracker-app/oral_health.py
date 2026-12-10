import datetime


ORAL_HEALTH_ACTIONS = {
    "morning_brush": "Morning brush",
    "evening_brush": "Evening brush",
    "interdental_cleaning": "Clean between teeth",
}

REMINDER_KEYS = {
    "morning_brush": "morning_reminder_time",
    "evening_brush": "evening_reminder_time",
    "interdental_cleaning": "interdental_reminder_time",
}


def calculate_oral_health_progress(records, today, window_days):
    """Count completed daily habits in a calendar-day window."""
    first_day = today - datetime.timedelta(days=window_days - 1)
    completed_by_date = {}

    for record in records:
        value = record.get("routine_date")
        if isinstance(value, datetime.datetime):
            routine_date = value.date()
        elif isinstance(value, datetime.date):
            routine_date = value
        elif isinstance(value, str):
            routine_date = datetime.date.fromisoformat(value[:10])
        else:
            continue

        action = record.get("action")
        if first_day <= routine_date <= today and action in ORAL_HEALTH_ACTIONS:
            completed_by_date.setdefault(routine_date, set()).add(action)

    daily = []
    action_counts = {action: 0 for action in ORAL_HEALTH_ACTIONS}
    for offset in range(window_days):
        date = first_day + datetime.timedelta(days=offset)
        actions = completed_by_date.get(date, set())
        for action in actions:
            action_counts[action] += 1
        daily.append({"date": date, "completed": len(actions)})

    return {"daily": daily, "action_counts": action_counts}


def get_due_actions(preferences, completed_actions, now):
    """Return reminder actions whose local time has passed and are not logged."""
    current_time = now.timetz().replace(tzinfo=None)
    due = []
    for action, preference_key in REMINDER_KEYS.items():
        if (
            action in completed_actions
            or not preferences.get(f"{action}_reminder_enabled", True)
        ):
            continue
        reminder_time = preferences.get(preference_key)
        if isinstance(reminder_time, str):
            reminder_time = datetime.time.fromisoformat(reminder_time)
        if isinstance(reminder_time, datetime.time) and current_time >= reminder_time:
            due.append(action)
    return due
