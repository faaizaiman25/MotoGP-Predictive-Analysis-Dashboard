CREATE EXTERNAL TABLE IF NOT EXISTS motogp_dw.motogp_live_timing_staging (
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
ROW FORMAT SERDE 'org.apache.hadoop.hive.serde2.OpenCSVSerde'
WITH SERDEPROPERTIES (
    'separatorChar'=',',
    'quoteChar'='"'
)
STORED AS TEXTFILE
LOCATION 'hdfs://namenode:8020/motogp/raw/live_timing/'
TBLPROPERTIES ('skip.header.line.count'='1');

