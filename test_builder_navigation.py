"""Regression tests for the Project Builder round trip."""
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


class BuilderNavigationTest(unittest.TestCase):
    def setUp(self):
        self.app = AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=15)
        self.app.run()
        self.page("⚡ Project Builder")
        a = self.app
        a.text_area(key="builder_description").set_value("two SG90 servos without an MG996R")
        a.text_input(key="builder_city").set_value("Paris, France")
        a.number_input(key="builder_budget").set_value(75)
        a.selectbox(key="builder_currency").select("EUR").run()
        a.number_input(key="rate_EUR").set_value(1.2).run()

    def page(self, name):
        self.app.radio(key="navigation").set_value(name).run()
        self.assertFalse(self.app.exception)

    def click(self, label):
        next(b for b in self.app.button if b.label == label).click().run()
        self.assertFalse(self.app.exception)

    def test_return_through_orders_and_inventory(self):
        a = self.app
        self.click("⚡ Analyse my project")
        state = a.session_state
        part_id, = state["builder_quantities"]
        self.assertEqual(state["builder_quantities"][part_id], 2)
        # Simulate the editor payload and a later change in the inventory.
        state["project_parts"] = {"edited_rows": {0: {"quantity": 3}}, "added_rows": [], "deleted_rows": []}
        a.run()
        self.assertEqual(state["builder_quantities"][part_id], 3)
        self.click("Plan online orders")
        self.assertEqual(state["online_project"][1:], ("Paris, France", 75, "EUR"))
        self.page("🧰 My Inventory")
        state["stock"] = {part_id: 1}
        self.page("⚡ Project Builder")
        self.assertEqual(a.text_area(key="builder_description").value, "two SG90 servos without an MG996R")
        self.assertEqual(a.text_input(key="builder_city").value, "Paris, France")
        self.assertEqual(a.number_input(key="builder_budget").value, 75)
        self.assertEqual(a.selectbox(key="builder_currency").value, "EUR")
        self.assertEqual(a.number_input(key="rate_EUR").value, 1.2)
        self.assertEqual(state["builder_quantities"][part_id], 3)
        self.assertTrue(any("€67.80" in m.value for m in a.success))
        a.text_area(key="builder_description").set_value("four SG90 servos").run()
        self.assertNotIn("last_request", state)
        self.click("⚡ Analyse my project")
        self.assertEqual(state["builder_quantities"][part_id], 4)

    def test_unanalysed_draft(self):
        a = self.app
        engine = "Rule-based — Keyword Matching"
        a.selectbox(key="builder_engine").select(engine).run()
        self.page("🏠 Dashboard")
        self.page("⚡ Project Builder")
        self.assertEqual(a.selectbox(key="builder_engine").value, engine)
        self.assertEqual(a.text_input(key="builder_city").value, "Paris, France")
        self.assertNotIn("last_request", a.session_state)


if __name__ == "__main__":
    unittest.main()
