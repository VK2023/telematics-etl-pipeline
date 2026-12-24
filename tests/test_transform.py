import unittest

import pandas as pd

from telematics_etl.transform import clean, enrich, transform
from tests.helpers import BASE, make_raw


class TransformTests(unittest.TestCase):
    def test_columns_are_renamed_to_snake_case(self):
        df = clean(make_raw(BASE))
        self.assertIn("speed_kmh", df.columns)
        self.assertNotIn("VhclSpd", df.columns)

    def test_heading_sentinel_becomes_null(self):
        df = clean(make_raw(BASE))
        self.assertEqual(int((df["heading_deg"] == -9999).sum()), 0)
        self.assertEqual(int(df["heading_deg"].isna().sum()), 1)

    def test_duplicate_vin_timestamp_removed(self):
        raw = make_raw(BASE + [BASE[0]])
        self.assertEqual(len(clean(raw)), len(BASE))

    def test_output_sorted_by_vin_and_time(self):
        raw = make_raw(BASE).sample(frac=1, random_state=1)
        df = clean(raw)
        self.assertTrue(df.equals(df.sort_values(["vin", "event_ts"]).reset_index(drop=True)))

    def test_rows_with_null_key_are_dropped(self):
        raw = make_raw(BASE)
        raw.loc[0, "vin"] = None
        self.assertEqual(len(clean(raw)), len(BASE) - 1)

    def test_flags(self):
        df = transform(make_raw(BASE))
        v1 = df[df["vin"] == "v1"].reset_index(drop=True)
        self.assertTrue(v1.loc[0, "is_stationary"])
        self.assertTrue(v1.loc[2, "is_high_speed"])
        self.assertFalse(v1.loc[2, "is_extreme_speed"])
        self.assertTrue(v1.loc[3, "is_extreme_speed"])
        self.assertTrue(v1.loc[2, "is_low_voltage"])
        self.assertTrue(v1.loc[3, "is_low_fuel"])

    def test_session_split_on_long_gap(self):
        df = enrich(clean(make_raw(BASE)))
        v1 = df[df["vin"] == "v1"]
        self.assertEqual(v1["session_id"].tolist(), [1, 1, 1, 2])
        self.assertEqual(df[df["vin"] == "v2"]["session_id"].tolist(), [1])

    def test_speed_buckets(self):
        df = transform(make_raw(BASE))
        buckets = dict(zip(df["speed_kmh"], df["speed_bucket"]))
        self.assertEqual(buckets[0.0], "0")
        self.assertEqual(buckets[50.0], "41-50")
        self.assertEqual(buckets[100.0], "81-100")
        self.assertEqual(buckets[125.0], ">100")

    def test_rich_flag_only_where_signals_present(self):
        df = transform(make_raw(BASE))
        self.assertEqual(int(df["is_rich"].sum()), 2)


if __name__ == "__main__":
    unittest.main()
