"""Aggregation layer: signal-aware KPIs (each metric uses the correct denominator)."""
import pandas as pd


def _pct(series: pd.Series) -> pd.Series:
    return (series * 100).round(2)


def vehicle_kpis(df: pd.DataFrame) -> pd.DataFrame:
    """One row per vehicle. Voltage/speed KPIs use all rows; fuel/AC/cabin use the rich subset only."""
    base = df.groupby("vin").agg(
        records=("speed_kmh", "size"),
        avg_speed_kmh=("speed_kmh", "mean"),
        median_speed_kmh=("speed_kmh", "median"),
        max_speed_kmh=("speed_kmh", "max"),
        stationary_pct=("is_stationary", "mean"),
        moving_pct=("is_moving", "mean"),
        high_speed_records=("is_high_speed", "sum"),
        extreme_speed_records=("is_extreme_speed", "sum"),
        avg_battery_v=("battery_v", "mean"),
        low_voltage_records=("is_low_voltage", "sum"),
        low_voltage_pct=("is_low_voltage", "mean"),
        heading_missing=("heading_deg", lambda s: int(s.isna().sum())),
        sessions=("session_id", "nunique"),
    )
    rich = df[df["is_rich"]].groupby("vin").agg(
        rich_records=("fuel_pct", "size"),
        avg_fuel_pct=("fuel_pct", "mean"),
        min_fuel_pct=("fuel_pct", "min"),
        low_fuel_pct=("is_low_fuel", "mean"),
        ac_on_pct=("ac_on", "mean"),
        avg_cabin_temp_c=("cabin_temp_c", "mean"),
    )
    out = base.join(rich)
    for col in ["stationary_pct", "moving_pct", "low_voltage_pct", "low_fuel_pct", "ac_on_pct"]:
        out[col] = _pct(out[col])
    return out.round(2).reset_index()


def fleet_kpis(df: pd.DataFrame) -> pd.DataFrame:
    rich = df[df["is_rich"]]
    row = {
        "total_records": len(df),
        "vehicles": df["vin"].nunique(),
        "avg_speed_kmh": df["speed_kmh"].mean(),
        "median_speed_kmh": df["speed_kmh"].median(),
        "stationary_pct": df["is_stationary"].mean() * 100,
        "high_speed_records": int(df["is_high_speed"].sum()),
        "extreme_speed_records": int(df["is_extreme_speed"].sum()),
        "avg_battery_v": df["battery_v"].mean(),
        "low_voltage_pct": df["is_low_voltage"].mean() * 100,
        "rich_records": len(rich),
        "rich_coverage_pct": len(rich) / len(df) * 100 if len(df) else 0,
        "avg_fuel_pct": rich["fuel_pct"].mean(),
        "low_fuel_pct": rich["is_low_fuel"].mean() * 100 if len(rich) else float("nan"),
        "ac_on_pct": rich["ac_on"].mean() * 100 if len(rich) else float("nan"),
    }
    return pd.DataFrame([row]).round(2)


def daily_kpis(df: pd.DataFrame) -> pd.DataFrame:
    out = df.groupby(["event_date", "vin"]).agg(
        records=("speed_kmh", "size"),
        avg_speed_kmh=("speed_kmh", "mean"),
        max_speed_kmh=("speed_kmh", "max"),
        low_voltage_records=("is_low_voltage", "sum"),
    )
    fuel = df[df["is_rich"]].groupby(["event_date", "vin"])["fuel_pct"].mean().rename("avg_fuel_pct")
    return out.join(fuel).round(2).reset_index()


def hourly_kpis(df: pd.DataFrame) -> pd.DataFrame:
    return (df.groupby("hour").agg(records=("speed_kmh", "size"), avg_speed_kmh=("speed_kmh", "mean"))
              .round(2).reset_index())


def session_summary(df: pd.DataFrame) -> pd.DataFrame:
    """One row per continuous reporting session per vehicle."""
    out = df.groupby(["vin", "session_id"]).agg(
        start_ts=("event_ts", "min"),
        end_ts=("event_ts", "max"),
        records=("speed_kmh", "size"),
        avg_speed_kmh=("speed_kmh", "mean"),
        max_speed_kmh=("speed_kmh", "max"),
    ).reset_index()
    out["duration_min"] = ((out["end_ts"] - out["start_ts"]).dt.total_seconds() / 60).round(1)
    out["avg_speed_kmh"] = out["avg_speed_kmh"].round(2)
    return out
