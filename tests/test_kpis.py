import unittest

from telematics_etl import kpis
from telematics_etl.transform import transform
from tests.helpers import BASE, make_raw


class KpiTests(unittest.TestCase):
    def setUp(self):
        self.df = transform(make_raw(BASE))

    def test_vehicle_level_counts(self):
        v = kpis.vehicle_kpis(self.df).set_index("vin")
        self.assertEqual(v.loc["v1", "records"], 4)
        self.assertEqual(v.loc["v1", "sessions"], 2)
        self.assertEqual(v.loc["v1", "extreme_speed_records"], 1)

    def test_percentages_use_correct_denominators(self):
        v = kpis.vehicle_kpis(self.df).set_index("vin")
        self.assertEqual(v.loc["v1", "stationary_pct"], 25.0)      # 1 of 4 rows
        self.assertEqual(v.loc["v1", "low_voltage_pct"], 25.0)     # 1 of 4 rows
        self.assertEqual(v.loc["v1", "low_fuel_pct"], 50.0)        # 1 of 2 rich rows, not of 4
        self.assertEqual(v.loc["v1", "avg_fuel_pct"], 47.5)

    def test_vehicle_without_rich_signals_gets_null_fuel(self):
        v = kpis.vehicle_kpis(self.df).set_index("vin")
        self.assertTrue(v.loc["v2"].isna()["avg_fuel_pct"])

    def test_fleet_kpis(self):
        f = kpis.fleet_kpis(self.df).iloc[0]
        self.assertEqual(f["total_records"], 5)
        self.assertEqual(f["rich_records"], 2)
        self.assertEqual(f["rich_coverage_pct"], 40.0)

    def test_session_summary(self):
        s = kpis.session_summary(self.df)
        self.assertEqual(len(s), 3)
        self.assertEqual(float(s[(s.vin == "v1") & (s.session_id == 1)]["duration_min"].iloc[0]), 0.0)


if __name__ == "__main__":
    unittest.main()
