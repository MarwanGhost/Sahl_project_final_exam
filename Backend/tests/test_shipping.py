"""Tests for delivery estimates, the 27 governorates and the station list. No database needed."""
import ast
import os
import re
import sys
import unittest
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import shipping  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
NAMES = [g[0] for g in shipping.GOVERNORATES]


def _stations_from_init_db():
    """Read the STATIONS list from init_db.py without importing it (it needs a database driver)."""
    with open(os.path.join(ROOT, "Backend", "scripts", "init_db.py"), encoding="utf-8") as f:
        tree = ast.parse(f.read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and node.targets[0].id == "STATIONS":
            return ast.literal_eval(node.value)
    raise AssertionError("STATIONS not found")


class GovernorateTests(unittest.TestCase):
    def test_there_are_27_unique_governorates(self):
        self.assertEqual(len(NAMES), 27)
        self.assertEqual(len(set(NAMES)), 27)

    def test_every_governorate_has_exactly_the_stations_it_needs(self):
        stations = _stations_from_init_db()
        self.assertEqual(len({s[0] for s in stations}), len(stations), "station ids must be unique")
        self.assertEqual({s[2] for s in stations}, set(NAMES), "each governorate needs a station")

    def test_frontend_list_matches_backend_list(self):
        with open(os.path.join(ROOT, "Frontend", "js", "app.js"), encoding="utf-8") as f:
            js = f.read()
        block = js[js.index("const GOVERNORATES = ["):js.index("const GOVERNORATE_NAMES")]
        self.assertEqual(set(re.findall(r"\['([A-Za-z ]+)', '", block)), set(NAMES))


class EstimateTests(unittest.TestCase):
    def test_same_governorate_is_fastest_and_cheapest(self):
        est = shipping.route_estimate("Cairo", "Cairo")
        self.assertEqual((est["transit_days"], est["shipping_fee"]), (1, 50))

    def test_cairo_to_alexandria(self):
        est = shipping.route_estimate("Cairo", "Alexandria")
        self.assertEqual((est["transit_days"], est["shipping_fee"]), (2, 100))

    def test_farther_is_never_faster_or_cheaper(self):
        order = ["Giza", "Alexandria", "Luxor", "Aswan"]
        results = [shipping.route_estimate("Cairo", g) for g in order]
        days = [r["transit_days"] for r in results]
        fees = [r["shipping_fee"] for r in results]
        self.assertEqual(days, sorted(days))
        self.assertEqual(fees, sorted(fees))

    def test_route_is_the_same_in_both_directions(self):
        self.assertEqual(shipping.route_estimate("Luxor", "Alexandria"), shipping.route_estimate("Alexandria", "Luxor"))

    def test_unknown_governorate_gets_the_slowest_band_not_a_crash(self):
        est = shipping.route_estimate("Cairo", "Nowhere")
        self.assertEqual(est["transit_days"], 5)

    def test_plan_dates(self):
        plan = shipping.delivery_plan("Cairo", "Alexandria", date(2026, 12, 20))
        self.assertEqual(plan["dropoff_by"], date(2026, 12, 21))
        self.assertEqual(plan["eta_date"], date(2026, 12, 23))  # 1 day to drop off + 2 days travel
        self.assertEqual(plan["total_days"], 3)
        self.assertEqual(plan["eta_text"], "Wed 23 Dec")

    def test_nearest_governorate(self):
        self.assertEqual(shipping.nearest_governorate("Aswan", ["Cairo", "Luxor"]), "Luxor")
        self.assertEqual(shipping.nearest_governorate("Cairo", ["Cairo", "Luxor"]), "Cairo")
        self.assertIsNone(shipping.nearest_governorate("Cairo", []))


class TimelineTests(unittest.TestCase):
    def parcel(self, status):
        return {"status": status, "origin_name": "A Station", "destination_name": "B Station",
                "ordered_at": date(2026, 12, 20), "dropoff_by": date(2026, 12, 21),
                "eta_date": date(2026, 12, 23), "transit_days": 2}

    def states(self, status):
        return [t["state"] for t in shipping.build_timeline(self.parcel(status))]

    def test_new_order_waits_for_the_seller(self):
        self.assertEqual(self.states("Awaiting Drop-off"), ["done", "current", "upcoming", "upcoming", "upcoming"])

    def test_in_transit(self):
        self.assertEqual(self.states("In Transit"), ["done", "done", "current", "upcoming", "upcoming"])

    def test_ready_for_pickup(self):
        self.assertEqual(self.states("Ready for Pickup"), ["done", "done", "done", "current", "upcoming"])

    def test_completed_is_all_done(self):
        self.assertEqual(self.states("Completed"), ["done"] * 5)

    def test_cancelled_has_no_timeline(self):
        self.assertEqual(shipping.build_timeline(self.parcel("Cancelled")), [])

    def test_missing_dates_give_no_timeline(self):
        self.assertEqual(shipping.build_timeline({"status": "In Transit"}), [])

    def test_every_admin_order_status_maps_to_a_parcel_status(self):
        for status in ("Pending", "Confirmed", "Processing", "Shipped", "Delivered", "Cancelled"):
            self.assertIn(status, shipping.ORDER_TO_PARCEL_STATUS)


if __name__ == "__main__":
    unittest.main()
