import unittest

from nutrition_tracker import parse_mfp_summary


class ParseMfpSummaryTests(unittest.TestCase):
    def test_parses_comma_separated_calories_and_macro_labels(self):
        totals = parse_mfp_summary(
            "Calories: 2,105 kcal\n"
            "Carbohydrates 245 g\n"
            "Fat: 68g\n"
            "Protein 132 g"
        )
        self.assertEqual(
            totals,
            {
                "calories": 2105.0,
                "protein_g": 132.0,
                "carbs_g": 245.0,
                "fat_g": 68.0,
            },
        )

    def test_accepts_short_carbohydrate_label(self):
        totals = parse_mfp_summary(
            "Calories 1900\nProtein 120g\nCarbs 210g\nFat 65g"
        )
        self.assertEqual(totals["carbs_g"], 210.0)

    def test_uses_total_fat_instead_of_saturated_fat(self):
        totals = parse_mfp_summary(
            "Calories 1900\nProtein 120g\nCarbs 210g\n"
            "Saturated Fat 12g\nTotal Fat 65g"
        )
        self.assertEqual(totals["fat_g"], 65.0)

    def test_reports_missing_fields(self):
        with self.assertRaisesRegex(ValueError, "Protein, Carbs, Fat"):
            parse_mfp_summary("Calories 1900")

    def test_rejects_empty_summary(self):
        with self.assertRaisesRegex(ValueError, "Paste"):
            parse_mfp_summary("  ")


if __name__ == "__main__":
    unittest.main()
