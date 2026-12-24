"""Central configuration: schema contract, column mapping and business thresholds."""
from dataclasses import dataclass

# Raw (source) column -> clean (warehouse) column
COLUMN_MAP = {
    "vin": "vin",
    "GPS_TimeStamp_Local": "event_ts",
    "Altitude": "altitude_m",
    "VhclSpd": "speed_kmh",
    "ACSWOnBCM": "ac_on",
    "InsdAirTemp": "cabin_temp_c",
    "FuelLvPrcntAvg": "fuel_pct",
    "MlgInfo": "odometer_km",
    "BVlt": "battery_v",
    "Head": "heading_deg",
    "date": "event_date",
}

REQUIRED_RAW_COLUMNS = list(COLUMN_MAP)

# Low-frequency ("rich") signals are sampled roughly once a minute,
# while speed/voltage/GPS arrive every second (multi-rate telemetry).
RICH_SIGNALS = ["ac_on", "cabin_temp_c", "fuel_pct", "odometer_km"]


@dataclass(frozen=True)
class Thresholds:
    """Analytical screening thresholds (not OEM or legal limits)."""

    high_speed_kmh: float = 100.0
    extreme_speed_kmh: float = 120.0
    max_plausible_speed_kmh: float = 250.0
    low_voltage_v: float = 12.0
    low_fuel_pct: float = 20.0
    session_gap_sec: int = 300  # a gap above 5 minutes starts a new session
    heading_sentinel: float = -9999.0


THRESHOLDS = Thresholds()
SPEED_BUCKET_BINS = [-1, 0, 10, 20, 30, 40, 50, 60, 70, 80, 100, float("inf")]
SPEED_BUCKET_LABELS = ["0", "1-10", "11-20", "21-30", "31-40", "41-50",
                       "51-60", "61-70", "71-80", "81-100", ">100"]
