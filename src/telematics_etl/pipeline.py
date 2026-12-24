"""Pipeline orchestration + command line interface.

    python -m telematics_etl --input data/raw/dataset.xlsx --output data/processed
"""
import argparse
import logging
import sys
import time
from pathlib import Path

import pandas as pd

from . import kpis
from .charts import make_charts
from .extract import extract
from .load import load_sqlite, write_csvs, write_parquet_if_available
from .transform import transform
from .validate import has_failures, to_frame, validate_raw

log = logging.getLogger("telematics_etl")


def run(input_path: Path, output_dir: Path, strict: bool = False, charts_dir: Path | None = None) -> dict:
    started = time.perf_counter()

    raw = extract(input_path)

    checks = validate_raw(raw)
    dq = to_frame(checks)
    for r in checks:
        log.info("DQ %-4s %-26s %s", r.status, r.name, r.value)
    if has_failures(checks):
        raise SystemExit("Data-quality FAIL - aborting. See log above.")
    if strict and (dq["status"] == "WARN").any():
        raise SystemExit("Strict mode: warnings present - aborting.")

    fact = transform(raw)
    vehicle, daily = kpis.vehicle_kpis(fact), kpis.daily_kpis(fact)
    hourly, sessions = kpis.hourly_kpis(fact), kpis.session_summary(fact)
    fleet = kpis.fleet_kpis(fact)

    tables = {
        "fact_telemetry": fact,
        "agg_vehicle_kpis": vehicle,
        "agg_daily_kpis": daily,
        "agg_hourly_kpis": hourly,
        "agg_sessions": sessions,
        "agg_fleet_kpis": fleet,
        "dq_report": dq,
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    load_sqlite(tables, output_dir / "telematics.db")
    write_csvs(tables, output_dir)
    write_parquet_if_available(fact, output_dir)

    if charts_dir:
        make_charts(vehicle, daily, hourly, charts_dir)
        log.info("Charts written to %s", charts_dir)

    elapsed = round(time.perf_counter() - started, 1)
    log.info("Pipeline finished in %ss", elapsed)
    return {"rows_in": len(raw), "rows_out": len(fact), "seconds": elapsed,
            "vehicle_kpis": vehicle, "fleet_kpis": fleet, "dq": dq}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="telematics-etl", description="Vehicle telematics ETL pipeline")
    p.add_argument("--input", default="data/sample/telematics_sample.csv", type=Path)
    p.add_argument("--output", default="data/processed", type=Path)
    p.add_argument("--charts", type=Path, default=None, help="Folder for PNG charts (optional)")
    p.add_argument("--strict", action="store_true", help="Abort on data-quality warnings")
    p.add_argument("--log-level", default="INFO")
    args = p.parse_args(argv)

    logging.basicConfig(level=args.log_level.upper(), format="%(asctime)s | %(levelname)-7s | %(message)s",
                        datefmt="%H:%M:%S")
    result = run(args.input, args.output, args.strict, args.charts)
    pd.set_option("display.width", 200, "display.max_columns", 30)
    print("\n=== Vehicle KPIs ===")
    print(result["vehicle_kpis"].to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
