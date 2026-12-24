"""Create portfolio-ready charts from the KPI tables."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

PALETTE = {"v1567": "#2F6FED", "v367": "#8E5CF7", "v51": "#F2994A"}
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": 0.25, "figure.dpi": 130})


def _colors(vins):
    return [PALETTE.get(v, "#888888") for v in vins]


def make_charts(vehicle, daily, hourly, out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []

    fig, ax = plt.subplots(figsize=(7, 4))
    x = range(len(vehicle))
    ax.bar([i - 0.2 for i in x], vehicle["avg_speed_kmh"], 0.4, label="Average", color="#2F6FED")
    ax.bar([i + 0.2 for i in x], vehicle["median_speed_kmh"], 0.4, label="Median", color="#9DB8F5")
    ax.set_xticks(list(x), vehicle["vin"])
    ax.set_ylabel("km/h")
    ax.set_title("Speed profile by vehicle (average vs median)")
    ax.legend()
    paths.append(out_dir / "speed_profile.png")
    fig.tight_layout(); fig.savefig(paths[-1]); plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4))
    for vin, grp in daily.groupby("vin"):
        ax.plot(grp["event_date"], grp["avg_speed_kmh"], marker="o", label=vin, color=PALETTE.get(vin))
    ax.set_ylabel("Average speed (km/h)")
    ax.set_title("Daily average speed by vehicle")
    ax.legend()
    fig.autofmt_xdate()
    paths.append(out_dir / "daily_speed_trend.png")
    fig.tight_layout(); fig.savefig(paths[-1]); plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(9, 4))
    axes[0].bar(vehicle["vin"], vehicle["low_voltage_pct"], color=_colors(vehicle["vin"]))
    axes[0].set_title("Battery below 12 V (% of all records)")
    axes[1].bar(vehicle["vin"], vehicle["low_fuel_pct"].fillna(0), color=_colors(vehicle["vin"]))
    axes[1].set_title("Fuel at or below 20% (% of sampled readings)")
    paths.append(out_dir / "risk_signals.png")
    fig.tight_layout(); fig.savefig(paths[-1]); plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(hourly["hour"], hourly["avg_speed_kmh"], color="#2F6FED", marker="o", ms=3)
    ax.fill_between(hourly["hour"], hourly["avg_speed_kmh"], alpha=0.12, color="#2F6FED")
    ax.set_xlabel("Hour of day"); ax.set_ylabel("Average speed (km/h)")
    ax.set_title("Fleet activity by hour")
    paths.append(out_dir / "hourly_activity.png")
    fig.tight_layout(); fig.savefig(paths[-1]); plt.close(fig)
    return paths
