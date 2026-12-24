-- Analytical queries on the warehouse built by the pipeline (SQLite dialect).
-- Run:  sqlite3 data/processed/telematics.db < sql/analysis_queries.sql

-- 1. Vehicle risk scorecard: which vehicles need attention and why?
SELECT vin,
       low_voltage_pct,
       COALESCE(low_fuel_pct, 0) AS low_fuel_pct,
       stationary_pct,
       extreme_speed_records,
       CASE
         WHEN low_voltage_pct > 2 THEN 'Battery / electrical'
         WHEN COALESCE(low_fuel_pct, 0) > 10 THEN 'Low fuel'
         WHEN extreme_speed_records > 0 THEN 'Speed review'
         ELSE 'OK'
       END AS primary_flag
FROM agg_vehicle_kpis
ORDER BY low_voltage_pct DESC;

-- 2. Longest continuous reporting sessions per vehicle (window function: RANK)
SELECT vin, session_id, start_ts, duration_min, avg_speed_kmh
FROM (
    SELECT s.*,
           RANK() OVER (PARTITION BY vin ORDER BY duration_min DESC) AS rnk
    FROM agg_sessions s
)
WHERE rnk <= 3
ORDER BY vin, rnk;

-- 3. Harsh-acceleration proxy: speed jumps of 20+ km/h within one second (LAG)
WITH deltas AS (
    SELECT vin, event_ts, speed_kmh,
           speed_kmh - LAG(speed_kmh) OVER (PARTITION BY vin, session_id ORDER BY event_ts) AS delta_kmh
    FROM fact_telemetry
)
SELECT vin, COUNT(*) AS harsh_events
FROM deltas
WHERE ABS(delta_kmh) >= 20
GROUP BY vin
ORDER BY harsh_events DESC;

-- 4. Hours with the most low-voltage readings (battery diagnostics)
SELECT vin, hour, COUNT(*) AS low_voltage_records
FROM fact_telemetry
WHERE is_low_voltage = 1
GROUP BY vin, hour
HAVING COUNT(*) >= 10
ORDER BY low_voltage_records DESC
LIMIT 10;

-- 5. Fuel burn per vehicle per day on the sampled layer (rich rows only)
SELECT vin, event_date,
       ROUND(MAX(fuel_pct), 1) AS start_fuel_pct,
       ROUND(MIN(fuel_pct), 1) AS min_fuel_pct,
       ROUND(AVG(fuel_pct), 1) AS avg_fuel_pct,
       COUNT(*)                AS samples
FROM fact_telemetry
WHERE is_rich = 1
GROUP BY vin, event_date
ORDER BY vin, event_date;

-- 6. Share of time idling with AC on (fuel-waste indicator, rich rows only)
SELECT vin,
       ROUND(100.0 * SUM(CASE WHEN is_stationary = 1 AND ac_on = 1 THEN 1 ELSE 0 END) / COUNT(*), 1)
           AS idle_ac_on_pct
FROM fact_telemetry
WHERE is_rich = 1
GROUP BY vin;
