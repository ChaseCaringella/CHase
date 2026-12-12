import unittest

from gamification import (
    DAILY_PROMPTS,
    calculate_daily_points,
    calculate_daily_score,
    get_tier,
)


class GamificationTests(unittest.TestCase):
    def test_score_averages_category_completion_equally(self):
        score, category_count = calculate_daily_score(
            {
                "Steps": (1, 1),
                "Supplements": (1, 2),
            }
        )
        self.assertEqual(score, 75)
        self.assertEqual(category_count, 2)

    def test_score_is_unavailable_without_configured_categories(self):
        self.assertEqual(calculate_daily_score({}), (None, 0))

    def test_daily_dive_has_seven_checkpoints_and_700_point_maximum(self):
        self.assertEqual(len(DAILY_PROMPTS), 7)
        self.assertEqual(
            calculate_daily_points({prompt: (1, 1) for prompt in DAILY_PROMPTS}),
            700,
        )

    def test_partial_checkpoint_awards_proportional_points(self):
        self.assertEqual(calculate_daily_points({"Supplements": (1, 2)}), 50)

    def test_krillion_tier_thresholds(self):
        cases = [
            (100, "One in a Krillion"),
            (99, "Deep Cut"),
            (85, "Deep Cut"),
            (84, "Rare"),
            (60, "Rare"),
            (59, "Schooler"),
            (30, "Schooler"),
            (29, "Too Clever"),
            (15, "Too Clever"),
            (14, "Plankton"),
            (10, "Plankton"),
            (9, "Getting started"),
            (None, "Not ranked"),
        ]
        for score, expected_tier in cases:
            with self.subTest(score=score):
                self.assertEqual(get_tier(score), expected_tier)


if __name__ == "__main__":
    unittest.main()
