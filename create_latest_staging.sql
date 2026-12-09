CREATE EXTERNAL TABLE IF NOT EXISTS motogp_latest_results_staging (
    season_year INT,
    event_id STRING,
    event_name STRING,
    event_short_name STRING,
    country STRING,
    circuit_name STRING,
    session_id STRING,
    session_type STRING,
    session_date STRING,
    session_status STRING,
    position INT,
    rider_name STRING,
    rider_number INT,
    rider_country STRING,
    team_name STRING,
    constructor_name STRING,
    best_lap_number INT,
    best_lap_time STRING,
    total_laps INT,
    top_speed DOUBLE,
    gap_to_first STRING,
    gap_to_previous STRING,
    status STRING
)
ROW FORMAT SERDE 'org.apache.hadoop.hive.serde2.OpenCSVSerde'
WITH SERDEPROPERTIES (
    'separatorChar'=',',
    'quoteChar'='"'
)
STORED AS TEXTFILE
LOCATION 'hdfs://namenode:8020/motogp/raw/'
TBLPROPERTIES ('skip.header.line.count'='1');
