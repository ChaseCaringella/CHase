import datetime
import unittest

from wellness_analytics import (
    build_weekly_review,
    calculate_longest_streak,
    calculate_streak,
    screen_time_sleep_insight,
)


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

    def test_longest_streak_finds_a_past_run(self):
        dates = [
            "2026-12-01",
            "2026-12-02",
            "2026-12-03",
            "2026-12-04",
            "2026-12-05",
            "2026-12-06",
            "2026-12-07",
            "2026-12-10",
        ]
        self.assertEqual(calculate_longest_streak(dates), 7)
        self.assertEqual(calculate_longest_streak(dates + dates), 7)

    def test_weekly_review_counts_unique_days_in_the_last_seven_days(self):
        today = datetime.date(2026, 12, 10)
        review = build_weekly_review(
            sleep_rows=[
                {"log_date": "2026-12-04", "sleep_score": 70},
                {"log_date": "2026-12-05", "sleep_score": 80},
                {"log_date": "2026-12-03", "sleep_score": 100},
            ],
            gym_rows=[
                {"workout_date": "2026-12-04"},
                {"workout_date": "2026-12-04"},
                {"workout_date": "2026-12-03"},
            ],
            step_rows=[
                {"log_date": "2026-12-04", "step_count": 10000},
                {"log_date": "2026-12-05", "step_count": 9999},
                {"log_date": "2026-12-10", "step_count": 12000},
            ],
            nutrition_rows=[
                {"log_date": "2026-12-10"},
                {"log_date": "2026-12-03"},
            ],
            skincare_rows=[
                {"routine_date": "2026-12-05", "completed": True},
                {"routine_date": "2026-12-05", "completed": True},
                {"routine_date": "2026-12-06", "completed": True},
            ],
            today=today,
            step_goal=10000,
            skincare_goal=2,
        )
        self.assertEqual(review["start_date"], datetime.date(2026, 12, 4))
        self.assertEqual(review["sleep_days"], 2)
        self.assertEqual(review["average_sleep_score"], 75)
        self.assertEqual(review["gym_days"], 1)
        self.assertEqual(review["step_goal_days"], 2)
        self.assertEqual(review["nutrition_days"], 1)
        self.assertEqual(review["skincare_goal_days"], 1)

    def test_weekly_review_marks_unconfigured_trackers(self):
        review = build_weekly_review(
            sleep_rows=[],
            gym_rows=None,
            step_rows=None,
            nutrition_rows=None,
            skincare_rows=None,
            today=datetime.date(2026, 12, 10),
            step_goal=10000,
            skincare_goal=2,
        )
        self.assertIsNone(review["gym_days"])
        self.assertIsNone(review["step_goal_days"])
        self.assertIsNone(review["nutrition_days"])
        self.assertIsNone(review["skincare_goal_days"])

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
