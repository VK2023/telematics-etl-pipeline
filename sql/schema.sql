-- Logical data model (documentation). The pipeline creates these tables with pandas.to_sql.
--
--  fact_telemetry  (1 row per vehicle per timestamp)
--    vin, event_ts, event_date, hour, altitude_m, speed_kmh, ac_on, cabin_temp_c,
--    fuel_pct, odometer_km, battery_v, heading_deg, gap_sec, session_id,
--    is_stationary, is_moving, is_high_speed, is_extreme_speed, is_low_voltage,
--    is_rich, is_low_fuel, speed_bucket
--
--  agg_vehicle_kpis  (grain: vehicle)           agg_daily_kpis   (grain: date x vehicle)
--  agg_hourly_kpis   (grain: hour of day)       agg_sessions     (grain: vehicle x session)
--  agg_fleet_kpis    (grain: fleet, 1 row)      dq_report        (grain: data-quality check)
--
-- Natural key of the fact table: (vin, event_ts)
CREATE INDEX IF NOT EXISTS ix_fact_vin_ts  ON fact_telemetry (vin, event_ts);
CREATE INDEX IF NOT EXISTS ix_fact_date    ON fact_telemetry (event_date);
CREATE INDEX IF NOT EXISTS ix_fact_session ON fact_telemetry (vin, session_id);
