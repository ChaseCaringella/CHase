import datetime
import unittest

from oral_health import calculate_oral_health_progress, get_due_actions


class OralHealthProgressTests(unittest.TestCase):
    def test_counts_only_unique_supported_actions_in_the_window(self):
        today = datetime.date(2026, 12, 10)
        records = [
            {"routine_date": "2026-12-10", "action": "morning_brush"},
            {"routine_date": "2026-12-10", "action": "morning_brush"},
            {"routine_date": "2026-12-09", "action": "interdental_cleaning"},
            {"routine_date": "2026-12-01", "action": "evening_brush"},
            {"routine_date": "2026-12-10", "action": "unknown"},
        ]

        progress = calculate_oral_health_progress(records, today, 7)

        self.assertEqual(len(progress["daily"]), 7)
        self.assertEqual(progress["action_counts"]["morning_brush"], 1)
        self.assertEqual(progress["action_counts"]["interdental_cleaning"], 1)
        self.assertEqual(progress["action_counts"]["evening_brush"], 0)

    def test_due_actions_respect_local_time_and_completed_actions(self):
        preferences = {
            "morning_reminder_time": "08:00:00",
            "evening_reminder_time": "21:00:00",
            "interdental_reminder_time": "20:30:00",
        }
        now = datetime.datetime(2026, 12, 10, 20, 45)

        self.assertEqual(
            get_due_actions(preferences, {"morning_brush"}, now),
            ["interdental_cleaning"],
        )

    def test_returns_no_reminders_when_times_have_not_arrived(self):
        preferences = {
            "morning_reminder_time": "08:00",
            "evening_reminder_time": "21:00",
            "interdental_reminder_time": "20:30",
        }
        now = datetime.datetime(2026, 12, 10, 7, 30)

        self.assertEqual(get_due_actions(preferences, set(), now), [])

    def test_disabled_reminders_are_not_due(self):
        preferences = {
            "morning_reminder_time": "08:00",
            "morning_brush_reminder_enabled": False,
            "evening_reminder_time": "21:00",
            "interdental_reminder_time": "20:30",
            "interdental_cleaning_reminder_enabled": False,
        }
        now = datetime.datetime(2026, 12, 10, 22, 0)

        self.assertEqual(
            get_due_actions(preferences, set(), now),
            ["evening_brush"],
        )


if __name__ == "__main__":
    unittest.main()
