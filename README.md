# 🚗 Vehicle Telematics ETL Pipeline

![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![pandas](https://img.shields.io/badge/pandas-2.x-150458)
![SQLite](https://img.shields.io/badge/warehouse-SQLite-003B57)
![tests](https://img.shields.io/badge/tests-22%20passing-brightgreen)
![license](https://img.shields.io/badge/license-MIT-lightgrey)

An end-to-end data engineering project that turns **234,383 raw telematics records** (3 vehicles, 3 days, 1-second cadence)
into a validated, query-ready warehouse with signal-aware KPIs, data-quality reporting and analytical SQL.

> **Why this project?** Real telemetry is messy: multi-rate signals, sentinel values, unsorted feeds and reporting gaps.
> The pipeline treats these as first-class engineering problems rather than cleaning them ad hoc in a notebook.

## Architecture

```mermaid
flowchart LR
    A[Raw feed<br/>.xlsx / .csv] --> B[Extract]
    B --> C{Validate<br/>12 DQ checks}
    C -- FAIL --> X[Abort + log]
    C -- PASS / WARN --> D[Clean]
    D --> E[Enrich<br/>flags, sessions, buckets]
    E --> F[Aggregate<br/>signal-aware KPIs]
    F --> G[(SQLite warehouse)]
    F --> H[CSV extracts]
    F --> I[PNG charts]
    G --> J[Analytical SQL]
    H --> K[Power BI dashboard]
```

## What it does

| Stage | Module | Highlights |
|---|---|---|
| Extract | `extract.py` | Excel/CSV reader with clear errors for missing or unsupported files |
| Validate | `validate.py` | Schema contract, duplicates, sentinels, range checks, gap detection. Severity levels **PASS / WARN / FAIL / INFO**, and a `--strict` mode |
| Transform | `transform.py` | Snake_case renaming, dedupe on `(vin, event_ts)`, sentinel → `NULL`, sort, **sessionisation** (new session after a 5-minute gap), behaviour flags, speed buckets |
| Aggregate | `kpis.py` | Vehicle / daily / hourly / session / fleet KPIs, each metric using the **correct denominator** |
| Load | `load.py` | Idempotent SQLite load (re-runs never duplicate), indexes, CSV exports, optional Parquet |
| Report | `charts.py` | Portfolio-ready PNG charts |

## Quick start

```bash
git clone https://github.com/<your-username>/telematics-etl-pipeline.git
cd telematics-etl-pipeline
pip install -r requirements.txt

make run                      # runs on the bundled 6,000-row sample (~1 second)
make test                     # 22 unit + end-to-end tests
make sql                      # run the analytical queries against the warehouse

# Full dataset (place your file in data/raw/)
PYTHONPATH=src python -m telematics_etl --input data/raw/dataset.xlsx --charts docs/images
```

No `make`? Use: `PYTHONPATH=src python -m telematics_etl`.

## Results on the full dataset

Pipeline output: **234,383 rows in → 234,383 rows out → 7 warehouse tables** (`fact_telemetry`, 5 aggregates, `dq_report`).

| Vehicle | Records | Avg speed | Stationary | Battery < 12 V | Fuel ≤ 20% | Sessions |
|---|---:|---:|---:|---:|---:|---:|
| v1567 | 90,144 | 35.3 km/h | 17.1% | 0.10% | 0.0% | 36 |
| v367 | 62,454 | 29.6 km/h | 29.1% | **3.15%** | 0.0% | 55 |
| v51 | 81,785 | 9.4 km/h | **65.1%** | 0.15% | **21.6%** | 45 |

![Risk signals](docs/images/risk_signals.png)

### Data-quality findings

| Check | Result | Handling |
|---|---|---|
| Heading sentinel `-9999` | 5,258 records | Converted to `NULL` |
| Rich-signal coverage (fuel / AC / cabin / odometer) | 1.63% of rows | KPIs computed on the 3,811-row subset only |
| Reporting gaps > 5 min | 133 | Used to split 136 sessions |
| Duplicate `(vin, timestamp)` | 0 | Dedupe step kept as a safeguard |
| Negative altitude | 786 | Kept (below sea level is plausible) |

### Insights from the SQL layer

* **v367 battery risk is time-concentrated.** 1,824 of its 1,967 sub-12 V readings (about 93%) fall in hour 0. This is consistent with engine-off or ignition state rather than a general charging fault, so ignition data is needed to confirm.
* **v51 low fuel with AC on.** 21.6% of its sampled fuel readings are at or below 20%, while AC is ON in 99.9% of its sampled readings.
* **v1567 is the only vehicle with extreme-speed records** (7 at ≥ 120 km/h). Road-speed context is needed before drawing any safety conclusion.

| | |
|---|---|
| ![Speed profile](docs/images/speed_profile.png) | ![Daily trend](docs/images/daily_speed_trend.png) |

## Design decisions

1. **Multi-rate telemetry → signal-aware KPIs.** Speed and voltage arrive every second, but fuel, AC, cabin temperature and odometer only about once a minute. Dividing a fuel metric by all rows would understate it by roughly 60×. Each KPI uses its own denominator, and a unit test locks this behaviour in.
2. **Validate raw, not cleaned, data.** Checks run before transformation so the report shows what the source actually looked like.
3. **Idempotent loads.** Tables are replaced on each run, and an end-to-end test runs the pipeline twice and asserts the row count does not change.
4. **Sentinels become NULL, never zero.** A heading of `-9999` would wreck any mean (the raw mean is −47°).
5. **Sessionisation in the pipeline.** Reporting gaps above 5 minutes start a new session, enabling trip-level analysis.

## Project structure

```
telematics-etl-pipeline/
├── src/telematics_etl/
│   ├── config.py        # schema contract, thresholds
│   ├── extract.py       # read raw files
│   ├── validate.py      # data-quality checks
│   ├── transform.py     # clean + enrich
│   ├── kpis.py          # aggregations
│   ├── load.py          # SQLite / CSV / Parquet
│   ├── charts.py        # PNG charts
│   └── pipeline.py      # orchestration + CLI
├── sql/                 # analytical queries (window functions) + data model
├── tests/               # 22 tests (unit + end-to-end)
├── data/sample/         # 6,000-row sample so the repo runs out of the box
├── docs/images/         # charts used in this README
├── .github/workflows/   # CI: tests on Python 3.10 / 3.11 / 3.12
├── Makefile
└── pyproject.toml
```

## Mapping to a cloud stack (Azure)

| This project | Azure equivalent |
|---|---|
| `extract.py` reading files | ADF Copy activity landing data in ADLS Gen2 |
| `transform.py` (pandas) | Azure Databricks / PySpark notebook (same logic, distributed) |
| `validate.py` | Data-quality gate between Bronze and Silver layers |
| SQLite warehouse | Azure SQL / Synapse; `agg_*` tables feed Power BI |
| `make run` | ADF pipeline trigger or Databricks workflow |

## Limitations and next steps

* Only 3 vehicles over 3 days, so findings are directional.
* Thresholds (100 / 120 km/h, 12 V, 20% fuel) are screening thresholds, not OEM or legal limits.
* "Moving" is defined as `speed > 0`, and "stationary" as `speed = 0`, so the two always sum to 100%.
* Next: orchestrate with Airflow or ADF, add Parquet partitioning by date, add `great_expectations`-style checks, and stream ingestion.

## License

MIT, see [LICENSE](LICENSE).
