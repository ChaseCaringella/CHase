import unittest

from gamification import (
    DAILY_PROMPTS,
    calculate_daily_points,
    calculate_daily_score,
    get_depth_colors,
    get_or_unlock_streak_treasure,
    get_streak_treasure,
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

    def test_ocean_colors_darken_with_dive_score_and_clamp(self):
        surface = get_depth_colors(0)
        deeper = get_depth_colors(100)
        self.assertEqual(surface, ("#0b2a40", "#061522"))
        self.assertEqual(deeper, ("#020914", "#010610"))
        self.assertEqual(get_depth_colors(150), deeper)
        self.assertEqual(get_depth_colors(-10), surface)

    def test_rare_treasure_requires_a_seven_day_tracker_streak(self):
        self.assertIsNone(get_streak_treasure({"Sleep logging": 6}))
        self.assertEqual(
            get_streak_treasure({"Sleep logging": 6, "Skincare goal": 7}),
            "Skincare goal",
        )

    def test_rare_treasure_is_saved_and_returned_in_later_sessions(self):
        class FakeQuery:
            def __init__(self, rows):
                self.rows = rows
                self.filters = {}
                self.pending = None

            def upsert(self, row, **kwargs):
                self.pending = row
                return self

            def select(self, columns):
                return self

            def eq(self, column, value):
                self.filters[column] = value
                return self

            def limit(self, count):
                return self

            def execute(self):
                if self.pending and not self.rows:
                    self.rows.append(self.pending)
                self.data = [
                    row
                    for row in self.rows
                    if all(row.get(key) == value for key, value in self.filters.items())
                ]
                return self

        class FakeSupabase:
            def __init__(self):
                self.rows = []

            def table(self, name):
                return FakeQuery(self.rows)

        supabase = FakeSupabase()
        unlocked, configured = get_or_unlock_streak_treasure(
            supabase,
            {"Sleep logging": 7},
        )
        self.assertTrue(configured)
        self.assertEqual(unlocked["source_tracker"], "Sleep logging")

        saved, configured = get_or_unlock_streak_treasure(supabase, {})
        self.assertTrue(configured)
        self.assertEqual(saved, unlocked)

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
