"""Load layer: write the warehouse (SQLite) and CSV extracts."""
import logging
import sqlite3
from pathlib import Path

import pandas as pd

log = logging.getLogger(__name__)

INDEXES = [
    "CREATE INDEX IF NOT EXISTS ix_fact_vin_ts ON fact_telemetry (vin, event_ts)",
    "CREATE INDEX IF NOT EXISTS ix_fact_date ON fact_telemetry (event_date)",
    "CREATE INDEX IF NOT EXISTS ix_fact_session ON fact_telemetry (vin, session_id)",
]


def load_sqlite(tables: dict[str, pd.DataFrame], db_path: Path) -> None:
    """Idempotent load: every table is replaced, so re-running the pipeline is safe."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        for name, frame in tables.items():
            frame.to_sql(name, conn, if_exists="replace", index=False, chunksize=50_000)
            log.info("Loaded table %-18s %10s rows", name, f"{len(frame):,}")
        for stmt in INDEXES:
            conn.execute(stmt)


def write_csvs(tables: dict[str, pd.DataFrame], out_dir: Path, skip: tuple[str, ...] = ("fact_telemetry",)) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, frame in tables.items():
        if name in skip:
            continue
        frame.to_csv(out_dir / f"{name}.csv", index=False)


def write_parquet_if_available(df: pd.DataFrame, out_dir: Path) -> bool:
    """Optional columnar export (needs pyarrow). Returns True when written."""
    try:
        df.to_parquet(out_dir / "fact_telemetry.parquet", index=False)
        log.info("Wrote fact_telemetry.parquet")
        return True
    except ImportError:
        log.info("pyarrow not installed - skipping Parquet export")
        return False
