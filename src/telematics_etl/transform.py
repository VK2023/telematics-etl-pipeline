"""Transform layer: clean raw telemetry and engineer analytical features."""
import logging

import numpy as np
import pandas as pd

from .config import (COLUMN_MAP, RICH_SIGNALS, SPEED_BUCKET_BINS, SPEED_BUCKET_LABELS,
                     THRESHOLDS, Thresholds)

log = logging.getLogger(__name__)


def clean(raw: pd.DataFrame, th: Thresholds = THRESHOLDS) -> pd.DataFrame:
    """Standardise names/types, drop invalid keys and duplicates, null out sentinels, sort."""
    df = raw.rename(columns=COLUMN_MAP)[list(COLUMN_MAP.values())].copy()
    n0 = len(df)

    df["event_ts"] = pd.to_datetime(df["event_ts"], errors="coerce")
    df = df.dropna(subset=["vin", "event_ts"])
    df["vin"] = df["vin"].astype(str).str.strip()

    df = df.drop_duplicates(subset=["vin", "event_ts"], keep="first")
    df["heading_deg"] = df["heading_deg"].where(df["heading_deg"] != th.heading_sentinel)
    df["event_date"] = df["event_ts"].dt.normalize()  # derived, not trusted from source

    df = df.sort_values(["vin", "event_ts"]).reset_index(drop=True)
    log.info("Clean: %s -> %s rows (%s removed)", f"{n0:,}", f"{len(df):,}", f"{n0 - len(df):,}")
    return df


def enrich(df: pd.DataFrame, th: Thresholds = THRESHOLDS) -> pd.DataFrame:
    """Add time features, flags, speed buckets and per-vehicle sessions."""
    out = df.copy()
    out["hour"] = out["event_ts"].dt.hour

    # Reporting gap per vehicle and session detection (new session after a long gap)
    out["gap_sec"] = out.groupby("vin")["event_ts"].diff().dt.total_seconds()
    new_session = out["gap_sec"].isna() | (out["gap_sec"] > th.session_gap_sec)
    out["session_id"] = new_session.groupby(out["vin"]).cumsum().astype(int)

    out["is_stationary"] = out["speed_kmh"] == 0
    out["is_moving"] = out["speed_kmh"] > 0
    out["is_high_speed"] = out["speed_kmh"] >= th.high_speed_kmh
    out["is_extreme_speed"] = out["speed_kmh"] >= th.extreme_speed_kmh
    out["is_low_voltage"] = out["battery_v"] < th.low_voltage_v
    out["is_rich"] = out[RICH_SIGNALS].notna().any(axis=1)
    out["is_low_fuel"] = out["fuel_pct"] <= th.low_fuel_pct

    bucket = pd.cut(out["speed_kmh"], bins=SPEED_BUCKET_BINS, labels=SPEED_BUCKET_LABELS)
    out["speed_bucket"] = bucket.astype("object")
    return out


def transform(raw: pd.DataFrame, th: Thresholds = THRESHOLDS) -> pd.DataFrame:
    return enrich(clean(raw, th), th)
