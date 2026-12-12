import datetime
import unittest

from planner_features import (
    DEFAULT_WEEKLY_SCHEDULE,
    WORKOUT_OPTIONS,
    get_date_rows,
    get_week_dates,
)


class PlannerFeatureTests(unittest.TestCase):
    def test_default_schedule_is_six_day_push_pull_legs_with_rest_sunday(self):
        self.assertEqual(
            list(DEFAULT_WEEKLY_SCHEDULE.values()),
            ["Push A", "Pull A", "Leg A", "Push B", "Pull B", "Leg B", "Rest"],
        )
        self.assertEqual(set(DEFAULT_WEEKLY_SCHEDULE.values()), set(WORKOUT_OPTIONS))

    def test_week_dates_start_monday_and_end_sunday(self):
        dates = get_week_dates(datetime.date(2026, 12, 12))
        self.assertEqual(dates[0], datetime.date(2026, 12, 7))
        self.assertEqual(dates[-1], datetime.date(2026, 12, 13))

    def test_date_rows_match_iso_date_for_date_or_datetime_values(self):
        rows = [
            {"log_date": "2026-12-12"},
            {"log_date": "2026-12-11T23:00:00"},
        ]
        self.assertEqual(
            get_date_rows(rows, "log_date", datetime.date(2026, 12, 12)),
            [rows[0]],
        )


if __name__ == "__main__":
    unittest.main()
