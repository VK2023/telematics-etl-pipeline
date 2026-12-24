import pandas as pd


def make_raw(rows):
    """Build a raw-schema DataFrame from (vin, ts, speed, voltage, heading, fuel) tuples."""
    cols = ["vin", "GPS_TimeStamp_Local", "VhclSpd", "BVlt", "Head", "FuelLvPrcntAvg"]
    df = pd.DataFrame(rows, columns=cols)
    df["GPS_TimeStamp_Local"] = pd.to_datetime(df["GPS_TimeStamp_Local"])
    df["Altitude"] = 50.0
    df["ACSWOnBCM"] = df["FuelLvPrcntAvg"].map(lambda v: 1.0 if pd.notna(v) else None)
    df["InsdAirTemp"] = df["FuelLvPrcntAvg"].map(lambda v: 25.0 if pd.notna(v) else None)
    df["MlgInfo"] = df["FuelLvPrcntAvg"].map(lambda v: 1000.0 if pd.notna(v) else None)
    df["date"] = df["GPS_TimeStamp_Local"].dt.normalize()
    return df


NAN = float("nan")
BASE = [
    ("v1", "2025-07-29 10:00:00", 0.0, 13.8, 90.0, 80.0),
    ("v1", "2025-07-29 10:00:01", 50.0, 13.8, -9999.0, NAN),
    ("v1", "2025-07-29 10:00:02", 100.0, 11.5, 180.0, NAN),
    ("v1", "2025-07-29 10:20:00", 125.0, 13.9, 10.0, 15.0),   # >5 min gap -> new session
    ("v2", "2025-07-29 10:00:00", 30.0, 13.7, 45.0, NAN),
]
