import json
import unittest

from wellness_chat import MAX_CONTEXT_ROWS, build_wellness_context


class BuildWellnessContextTests(unittest.TestCase):
    def test_limits_each_tracker_to_recent_context_rows(self):
        records = [{"day": day} for day in range(MAX_CONTEXT_ROWS + 3)]

        context = json.loads(build_wellness_context({"sleep": records}))

        self.assertEqual(len(context["sleep"]), MAX_CONTEXT_ROWS)
        self.assertEqual(context["sleep"][0], {"day": 0})

    def test_serializes_dates_and_keeps_tracker_names(self):
        context = json.loads(
            build_wellness_context(
                {"energy": [{"recorded_at": "2026-12-10T12:00:00+00:00"}]}
            )
        )

        self.assertEqual(
            context,
            {"energy": [{"recorded_at": "2026-12-10T12:00:00+00:00"}]},
        )


if __name__ == "__main__":
    unittest.main()
