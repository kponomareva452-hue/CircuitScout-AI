import unittest

import pandas as pd

from prices import inventory_breakdown, shopping_csv, shopping_list
from project_plan import project_plan


class InventorySavingsTests(unittest.TestCase):
    def setUp(self):
        self.parts = pd.DataFrame({
            "name": ["Servo", "LED", "Cable"],
            "price_gbp": [1.50, 0.10, 2.00],
            "quantity": [3, 2, 1],
            "owned": [1, 9, 0],
        })

    def test_rounding_and_surplus(self):
        before = self.parts.copy()
        lines, total, saved = inventory_breakdown(self.parts, 1.15)
        self.assertEqual(lines.used.tolist(), [1, 2, 0])
        self.assertEqual(lines.saved.tolist(), [1.73, 0.24, 0])
        self.assertEqual((total, saved), (5.76, 1.97))
        pd.testing.assert_frame_equal(before, self.parts)

    def test_csv_only_lists_missing_units(self):
        basket, _, _ = shopping_list(self.parts, 1.15)
        csv = shopping_csv(basket, "EUR").decode("utf-8-sig")
        self.assertNotIn("LED", csv)
        self.assertIn("Servo,2,1.73,3.46", csv)

    def test_plan_includes_fully_covered_parts(self):
        html = project_plan("Robot", self.parts, 6, "EUR", 1.15, []).decode()
        for value in ("LED", "€0.24", "€1.97", "€5.76", "3 units to buy"):
            self.assertIn(value, html)

    def test_all_owned(self):
        basket, total, saved = shopping_list(self.parts.assign(owned=10), 1)
        self.assertTrue(basket.empty)
        self.assertEqual((total, saved), (0, 6.70))

    def test_no_stock(self):
        _, total, saved = shopping_list(self.parts.assign(owned=0), 1)
        self.assertEqual((total, saved), (6.70, 0))
