"""Customer workflows with local catalogue data and simulated map listings."""
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


class CustomerFlowTest(unittest.TestCase):
    def setUp(self):
        self.app = AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=15).run()

    def page(self, name):
        self.app.radio(key="navigation").set_value(name).run()
        self.assertFalse(self.app.exception)

    def test_inventory_updates_project(self):
        a = self.app
        self.page("⚡ Project Builder")
        a.text_area(key="builder_description").set_value("two SG90 servos without an MG996R")
        a.text_input(key="builder_city").set_value("Paris, France")
        a.selectbox(key="builder_currency").select("EUR").run()
        next(b for b in a.button if "Analyse" in b.label).click().run()
        part_id, = a.session_state["builder_quantities"]
        for owned, remaining in [(1, "€46.55"), (0, "€43.10")]:
            self.page("🧰 My Inventory")
            self.assertLessEqual(len(a.number_input), 10)
            a.text_input[0].set_value("SG90").run()
            self.assertEqual(len(a.number_input), 1)
            a.number_input[0].set_value(owned).run()
            self.assertEqual(a.session_state["stock"][part_id], owned)
            self.assertEqual(a.metric[1].value, str(owned))
            a.toggle[0].set_value(True).run()
            self.assertEqual(len(a.number_input), owned)
            self.page("⚡ Project Builder")
            self.assertTrue(any(remaining in s.value for s in a.success))

    def test_supplier_views(self):
        a = self.app
        self.page("📍 Supplier Map")
        shops = [dict(name=f"General {i}", address="Paris", lat=48.8566, lon=2.3522,
                      kind="Electronics", source="https://www.openstreetmap.org/", website="")
                 for i in range(96)]
        a.session_state["osm_result"] = (shops, False)
        a.run()
        self.assertEqual(a.subheader[0].value, "3 shops within 5 km")
        a.checkbox(key="likely_only").uncheck().run()
        self.assertEqual(a.subheader[0].value, "99 shops within 5 km")
        with patch("supplier_map.build_map", side_effect=AssertionError("Inactive map rendered")):
            a.session_state["supplier_view"] = "Shop list"
            a.run()
            self.assertFalse(a.exception)
            self.assertEqual(len([b for b in a.link_button if "directions" in b.label]), 10)
            pages = next(box for box in a.selectbox if box.label == "Shop cards")
            pages.select(90).run()
            self.assertEqual(len([b for b in a.link_button if "directions" in b.label]), 9)
            a.session_state["supplier_view"] = "Distances"
            a.run()
            self.assertFalse(a.exception)
            self.assertFalse(a.link_button)
            a.text_input(key="shop_filter").set_value("General").run()
            self.assertEqual(a.subheader[0].value, "96 shops within 5 km")
            self.assertFalse(a.checkbox)
            self.page("🧰 My Inventory")


if __name__ == "__main__":
    unittest.main()
