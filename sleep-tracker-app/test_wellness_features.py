import datetime
import unittest

from wellness_analytics import calculate_streak, screen_time_sleep_insight


class WellnessFeatureTests(unittest.TestCase):
    def test_streak_ends_today_or_yesterday(self):
        today = datetime.date(2026, 12, 10)
        dates = ["2026-12-08", "2026-12-09", "2026-12-10"]
        self.assertEqual(calculate_streak(dates, today), 3)

        yesterday = ["2026-12-08", "2026-12-09"]
        self.assertEqual(calculate_streak(yesterday, today), 2)

    def test_streak_returns_zero_without_consecutive_entries(self):
        today = datetime.date(2026, 12, 10)
        self.assertEqual(calculate_streak(["2026-12-01"], today), 0)

    def test_insight_requires_enough_rows_on_both_sides(self):
        rows = [
            {"screen_time_mins": 30, "sleep_score": 80},
            {"screen_time_mins": 40, "sleep_score": 82},
            {"screen_time_mins": 45, "sleep_score": 84},
            {"screen_time_mins": 90, "sleep_score": 60},
            {"screen_time_mins": 100, "sleep_score": 62},
            {"screen_time_mins": 120, "sleep_score": 64},
        ]
        insight = screen_time_sleep_insight(rows)
        self.assertIsNotNone(insight)
        self.assertIn("association", insight["text"])

    def test_zero_screen_time_is_included_in_low_screen_group(self):
        rows = [
            {"screen_time_mins": 0, "sleep_score": 90},
            {"screen_time_mins": 0, "sleep_score": 90},
            {"screen_time_mins": 0, "sleep_score": 90},
            {"screen_time_mins": 60, "sleep_score": 60},
            {"screen_time_mins": 70, "sleep_score": 60},
            {"screen_time_mins": 80, "sleep_score": 60},
        ]
        insight = screen_time_sleep_insight(rows)
        self.assertIsNotNone(insight)
        self.assertEqual(insight["difference"], 30)


if __name__ == "__main__":
    unittest.main()
