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
CREATE TABLE motogp_live_timing_clean
STORED AS ORC
AS
SELECT *
FROM motogp_live_timing
WHERE rider_id RLIKE '^[0-9]+$'
""")

cur.execute("SELECT COUNT(*) FROM motogp_live_timing_clean")
print("CLEAN ORC RECORDS:", cur.fetchone()[0])

conn.close()
