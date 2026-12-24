"""Data-quality checks run on the RAW data, before any cleaning happens."""
from dataclasses import dataclass

import pandas as pd

from .config import COLUMN_MAP, REQUIRED_RAW_COLUMNS, THRESHOLDS, Thresholds

PASS, WARN, FAIL, INFO = "PASS", "WARN", "FAIL", "INFO"


@dataclass
class CheckResult:
    name: str
    status: str
    value: float | int | str
    detail: str


def _status(count: int, bad: str = WARN) -> str:
    return PASS if count == 0 else bad


def validate_raw(raw: pd.DataFrame, th: Thresholds = THRESHOLDS) -> list[CheckResult]:
    """Return a list of check results. FAIL means the pipeline should not continue."""
    results: list[CheckResult] = []

    missing = [c for c in REQUIRED_RAW_COLUMNS if c not in raw.columns]
    results.append(CheckResult("schema_contract", _status(len(missing), FAIL), len(missing),
                               f"Missing columns: {missing}" if missing else "All 11 expected columns present"))
    results.append(CheckResult("non_empty", PASS if len(raw) else FAIL, len(raw), "Row count"))
    if missing or raw.empty:
        return results  # cannot continue safely

    df = raw.rename(columns=COLUMN_MAP)
    ts = pd.to_datetime(df["event_ts"], errors="coerce")

    null_keys = int(df["vin"].isna().sum() + ts.isna().sum())
    results.append(CheckResult("null_keys", _status(null_keys), null_keys,
                               "Null vin or unparseable timestamp (rows are dropped in transform)"))

    exact_dupes = int(raw.duplicated().sum())
    results.append(CheckResult("exact_duplicate_rows", _status(exact_dupes), exact_dupes, "Fully identical rows"))

    key_dupes = int(pd.DataFrame({"vin": df["vin"], "ts": ts}).duplicated().sum())
    results.append(CheckResult("duplicate_vin_timestamp", _status(key_dupes), key_dupes,
                               "Same vehicle reporting twice at one timestamp"))

    sentinel = int((df["heading_deg"] == th.heading_sentinel).sum())
    results.append(CheckResult("heading_sentinel", _status(sentinel), sentinel,
                               f"Heading equal to {int(th.heading_sentinel)} (invalid, set to NULL)"))

    neg_speed = int((df["speed_kmh"] < 0).sum())
    results.append(CheckResult("negative_speed", _status(neg_speed, FAIL), neg_speed, "Speed below 0 km/h"))

    too_fast = int((df["speed_kmh"] > th.max_plausible_speed_kmh).sum())
    results.append(CheckResult("implausible_speed", _status(too_fast), too_fast,
                               f"Speed above {int(th.max_plausible_speed_kmh)} km/h"))

    bad_volt = int(((df["battery_v"] < 0) | (df["battery_v"] > 20)).sum())
    results.append(CheckResult("battery_voltage_range", _status(bad_volt), bad_volt, "Voltage outside 0-20 V"))

    rich_pct = round(float(df["fuel_pct"].notna().mean() * 100), 2)
    results.append(CheckResult("rich_signal_coverage_pct", INFO, rich_pct,
                               "Share of rows carrying fuel/AC/cabin/odometer (multi-rate telemetry)"))

    neg_alt = int((df["altitude_m"] < 0).sum())
    results.append(CheckResult("negative_altitude", INFO, neg_alt, "Not automatically invalid (below sea level)"))

    tmp = pd.DataFrame({"vin": df["vin"], "ts": ts}).dropna().sort_values(["vin", "ts"])
    gaps = tmp.groupby("vin")["ts"].diff().dt.total_seconds()
    big_gaps = int((gaps > th.session_gap_sec).sum())
    results.append(CheckResult("gaps_over_5_min", INFO, big_gaps, "Per-vehicle reporting gaps above 5 minutes"))
    return results


def to_frame(results: list[CheckResult]) -> pd.DataFrame:
    return pd.DataFrame([r.__dict__ for r in results])


def has_failures(results: list[CheckResult]) -> bool:
    return any(r.status == FAIL for r in results)
