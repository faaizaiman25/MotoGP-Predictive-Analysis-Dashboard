from pyhive import hive

conn = hive.Connection(
    host="localhost",
    port=10000,
    username="hive",
    database="motogp_dw",
    auth="NONE"
)

cur = conn.cursor()

cur.execute("""
INSERT INTO TABLE motogp_live_timing_typed
SELECT
    fetched_at_utc,
    event_name,
    session_name,
    session_status,
    timing_order,
    rider_id,
    rider_number,
    rider_shortname,
    rider_name,
    rider_surname,
    rider_nation,
    position,
    lap_time,
    number_of_laps,
    last_lap_time,
    last_lap,
    status_name,
    status_id,
    gap_first,
    gap_previous,
    on_pit,
    team_name,
    bike_name,
    bike_id
FROM motogp_live_timing_staging
WHERE CAST(rider_id AS STRING) RLIKE '^[0-9]+$'
""")

print("LIVE TIMING DATA INSERTED INTO ORC")

cur.execute("SELECT COUNT(*) FROM motogp_live_timing_typed")
print("ORC RECORDS:", cur.fetchone()[0])

conn.close()
