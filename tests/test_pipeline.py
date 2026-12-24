import sqlite3
import tempfile
import unittest
from pathlib import Path

from telematics_etl.pipeline import run

SAMPLE = Path(__file__).resolve().parents[1] / "data" / "sample" / "telematics_sample.csv"


class EndToEndTests(unittest.TestCase):
    def test_pipeline_builds_warehouse_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            first = run(SAMPLE, out)
            run(SAMPLE, out)  # second run must not duplicate rows
            with sqlite3.connect(out / "telematics.db") as conn:
                n = conn.execute("SELECT COUNT(*) FROM fact_telemetry").fetchone()[0]
                tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            self.assertEqual(n, first["rows_out"])
            self.assertEqual(n, 6000)
            self.assertTrue({"fact_telemetry", "agg_vehicle_kpis", "dq_report"} <= tables)
            self.assertTrue((out / "agg_vehicle_kpis.csv").exists())


if __name__ == "__main__":
    unittest.main()
