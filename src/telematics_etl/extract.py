"""Extract layer: read raw telemetry from Excel or CSV."""
import logging
from pathlib import Path

import pandas as pd

log = logging.getLogger(__name__)


def extract(path: str | Path) -> pd.DataFrame:
    """Read a raw telemetry file into a DataFrame (no cleaning at this stage)."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Input file not found: {path}")

    suffix = path.suffix.lower()
    if suffix in {".xlsx", ".xls"}:
        df = pd.read_excel(path)
    elif suffix == ".csv":
        df = pd.read_csv(path)
    else:
        raise ValueError(f"Unsupported file type '{suffix}'. Use .xlsx, .xls or .csv")

    df.columns = [str(c).strip() for c in df.columns]
    log.info("Extracted %s rows x %s columns from %s", f"{len(df):,}", df.shape[1], path.name)
    return df
