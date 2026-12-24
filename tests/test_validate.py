import unittest

from telematics_etl.validate import FAIL, PASS, WARN, has_failures, validate_raw
from tests.helpers import BASE, make_raw


def by_name(results):
    return {r.name: r for r in results}


class ValidateTests(unittest.TestCase):
    def test_missing_column_fails_schema_contract(self):
        raw = make_raw(BASE).drop(columns=["BVlt"])
        results = validate_raw(raw)
        self.assertTrue(has_failures(results))
        self.assertEqual(by_name(results)["schema_contract"].status, FAIL)

    def test_empty_dataframe_fails(self):
        self.assertTrue(has_failures(validate_raw(make_raw(BASE).iloc[0:0])))

    def test_sentinel_is_warning_not_failure(self):
        r = by_name(validate_raw(make_raw(BASE)))
        self.assertEqual(r["heading_sentinel"].status, WARN)
        self.assertEqual(r["heading_sentinel"].value, 1)
        self.assertFalse(has_failures(list(r.values())))

    def test_negative_speed_fails(self):
        raw = make_raw(BASE)
        raw.loc[0, "VhclSpd"] = -5
        self.assertEqual(by_name(validate_raw(raw))["negative_speed"].status, FAIL)

    def test_duplicates_detected(self):
        r = by_name(validate_raw(make_raw(BASE + [BASE[0]])))
        self.assertEqual(r["duplicate_vin_timestamp"].value, 1)
        self.assertEqual(r["exact_duplicate_rows"].status, WARN)

    def test_gap_counter(self):
        self.assertEqual(by_name(validate_raw(make_raw(BASE)))["gaps_over_5_min"].value, 1)

    def test_clean_data_passes_core_checks(self):
        r = by_name(validate_raw(make_raw(BASE[:3])))
        self.assertEqual(r["schema_contract"].status, PASS)
        self.assertEqual(r["negative_speed"].status, PASS)


if __name__ == "__main__":
    unittest.main()
