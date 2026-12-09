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
CREATE TABLE motogp_live_timing_typed (
    fetched_at_utc STRING,
    event_name STRING,
    session_name STRING,
    session_status STRING,
    timing_order INT,
    rider_id BIGINT,
    rider_number INT,
    rider_shortname STRING,
    rider_name STRING,
    rider_surname STRING,
    rider_nation STRING,
    position INT,
    lap_time STRING,
    number_of_laps INT,
    last_lap_time STRING,
    last_lap INT,
    status_name STRING,
    status_id INT,
    gap_first DOUBLE,
    gap_previous STRING,
    on_pit BOOLEAN,
    team_name STRING,
    bike_name STRING,
    bike_id INT
)
STORED AS ORC
""")

print("TYPED ORC TABLE CREATED")

conn.close()
