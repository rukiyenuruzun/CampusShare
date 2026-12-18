import unittest

from campusshare.price_governance import CATEGORY_RULES, evaluate_price


COMPARABLES = ["550", "600", "620", "650", "700"]


class PriceGovernanceTests(unittest.TestCase):
    def test_approved_with_comparables(self):
        result = evaluate_price("Elektronik", "700", COMPARABLES)
        self.assertEqual(result["decision"], "APPROVED")
        self.assertEqual(result["reference_price"], 620.0)
        self.assertEqual(result["price_ceiling"], 713.0)

    def test_pilot_approval_without_comparables(self):
        result = evaluate_price(
            "Elektronik", "700", [], allow_without_comparables=True
        )
        self.assertEqual(result["decision"], "PILOT_APPROVED")
        self.assertEqual(result["listing_status"], "Aktif")

    def test_without_comparables_is_review_by_default(self):
        result = evaluate_price("Elektronik", "700", [])
        self.assertEqual(result["decision"], "MANUAL_REVIEW")
        self.assertEqual(result["listing_status"], "İncelemede")

    def test_invalid_prices_are_blocked(self):
        for value in ("0", "-5", "abc", None, True, "1e999", "NaN", "inf"):
            with self.subTest(value=value):
                result = evaluate_price("Elektronik", value, COMPARABLES)
                self.assertTrue(result["blocked"])

    def test_every_category_blocks_above_its_hard_limit(self):
        for category, rule in CATEGORY_RULES.items():
            with self.subTest(category=category):
                result = evaluate_price(
                    category, float(rule["maximum"]) + 1,
                    allow_without_comparables=True,
                )
                self.assertEqual(result["reason_code"], "PRICE_ABSURD_HIGH")
                self.assertTrue(result["blocked"])

    def test_outliers_do_not_change_reference(self):
        result = evaluate_price(
            "Elektronik", "700", COMPARABLES + ["1", "99999"]
        )
        self.assertEqual(result["reference_price"], 620.0)


if __name__ == "__main__":
    unittest.main()
